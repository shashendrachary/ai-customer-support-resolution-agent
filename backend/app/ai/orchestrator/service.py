"""AI orchestrator service layer."""

import re
from time import perf_counter
from typing import Any, cast
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.orchestrator.config import DEFAULT_AI_ORCHESTRATOR_CONFIG
from app.ai.orchestrator.graph import build_orchestrator_graph
from app.ai.orchestrator.schemas import AIProcessRequest, AIProcessResponse
from app.ai.orchestrator.state import WorkflowState, create_initial_state
from app.conversations.models import MessageType, SenderType
from app.conversations.schemas import MessageCreate
from app.conversations.service import ConversationService
from app.core.logging import get_logger
from app.customers.service import CustomerNotFoundError, CustomerService
from app.knowledge_base.models import ArticleStatus
from app.knowledge_base.service import KnowledgeArticleService


logger = get_logger(__name__)


class AIOrchestratorService:
    """Service facade for AI workflow orchestration."""

    def __init__(
        self,
        graph: Any | None = None,
        session: AsyncSession | None = None,
    ) -> None:
        """Initialize the orchestrator service."""
        self._graph = graph or self.initialize_graph()
        self.session = session
        self._conversation_service = ConversationService(session) if session is not None else None
        self._customer_service = CustomerService(session) if session is not None else None
        self._knowledge_service = KnowledgeArticleService(session) if session is not None else None

    def initialize_graph(self) -> Any:
        """Initialize and return the compiled LangGraph workflow."""
        logger.info("ai_orchestrator_graph_initializing")
        graph = build_orchestrator_graph()
        logger.info("ai_orchestrator_graph_initialized")
        return graph

    async def process_request(self, payload: AIProcessRequest) -> AIProcessResponse:
        """Process an AI request and return a structured orchestration result."""
        started_at = perf_counter()
        initial_state = create_initial_state(
            conversation_id=payload.conversation_id,
            ticket_id=payload.ticket_id,
            customer_id=payload.customer_id,
            user_message=payload.message,
            metadata=dict(payload.metadata),
        )

        try:
            if self.session is not None and self._conversation_service is not None:
                await self._prepare_conversation_context(initial_state)

            if self.session is not None and self._knowledge_service is not None:
                await self._retrieve_knowledge(initial_state)

            final_state = await self.execute(initial_state)

            if self.session is not None and self._conversation_service is not None:
                await self._persist_conversation_turns(initial_state, final_state)

            processing_time = round(perf_counter() - started_at, 6)
            logger.info(
                "ai_orchestrator_request_processed",
                request_id=str(final_state["request_id"]),
                intent=final_state["intent"],
                processing_time=processing_time,
            )
            return self._to_response(final_state, processing_time=processing_time)
        except ValueError as exc:
            processing_time = round(perf_counter() - started_at, 6)
            logger.error(
                "ai_orchestrator_request_failed",
                request_id=str(initial_state["request_id"]),
                processing_time=processing_time,
                error=str(exc),
                exc_info=True,
            )
            return self._failure_response(
                state=initial_state,
                processing_time=processing_time,
                error=str(exc),
            )
        except SQLAlchemyError as exc:
            processing_time = round(perf_counter() - started_at, 6)
            logger.error(
                "ai_orchestrator_database_error",
                request_id=str(initial_state["request_id"]),
                processing_time=processing_time,
                error=str(exc),
                exc_info=True,
            )
            return self._failure_response(
                state=initial_state,
                processing_time=processing_time,
                error=f"database_error: {exc}",
            )
        except Exception as exc:
            processing_time = round(perf_counter() - started_at, 6)
            logger.error(
                "ai_orchestrator_request_failed",
                request_id=str(initial_state["request_id"]),
                processing_time=processing_time,
                error=str(exc),
                exc_info=True,
            )
            return self._failure_response(
                state=initial_state,
                processing_time=processing_time,
                error=str(exc),
            )

    async def execute(self, state: WorkflowState) -> WorkflowState:
        """Validate and execute the compiled LangGraph workflow."""
        self.validate_state(state)
        if self.session is not None and self._knowledge_service is not None:
            await self._retrieve_knowledge(state)
        logger.info(
            "ai_orchestrator_execution_started",
            request_id=str(state["request_id"]),
        )
        result = await self._graph.ainvoke(state)
        final_state = cast(WorkflowState, result)
        logger.info(
            "ai_orchestrator_execution_finished",
            request_id=str(final_state["request_id"]),
            workflow_path=final_state["workflow_path"],
        )
        return final_state

    async def execute_graph(self, state: WorkflowState) -> WorkflowState:
        """Execute the graph using the legacy method name."""
        return await self.execute(state)

    def get_graph(self) -> Any:
        """Return the compiled LangGraph instance."""
        return self._graph

    def validate_state(self, state: WorkflowState) -> None:
        """Validate the minimum state contract required for graph execution."""
        required_fields = (
            "request_id",
            "conversation_id",
            "ticket_id",
            "customer_id",
            "user_message",
            "metadata",
            "timestamps",
            "workflow_path",
        )
        missing_fields = [field for field in required_fields if field not in state]
        if missing_fields:
            raise ValueError(f"Workflow state missing required fields: {missing_fields}.")
        if not state["user_message"].strip():
            raise ValueError("Workflow state user_message must not be blank.")

    async def _prepare_conversation_context(self, state: WorkflowState) -> None:
        """Load recent conversation history for the current conversation."""
        if self._conversation_service is None:
            return

        await self._validate_customer_exists(state["customer_id"])
        conversation = await self._conversation_service.get_or_create_conversation(
            conversation_id=state["conversation_id"],
            ticket_id=state["ticket_id"],
            customer_id=state["customer_id"],
        )
        messages = await self._conversation_service.get_recent_messages(conversation.id, limit=10)
        state["conversation_history"] = [
            {
                "sender": self._message_sender(message.sender_type),
                "content": message.content,
                "created_at": message.created_at,
            }
            for message in messages
        ]
        state["metadata"]["conversation_id"] = str(conversation.id)

    async def _retrieve_knowledge(self, state: WorkflowState) -> None:
        """Search published knowledge articles with a simple keyword-based relevance pass."""
        if self._knowledge_service is None:
            state["retrieved_documents"] = []
            return

        query = state["user_message"].strip()
        if not query:
            state["retrieved_documents"] = []
            return

        terms = [term for term in re.findall(r"[a-z0-9]+", query.lower()) if len(term) > 2]
        if not terms:
            terms = [query.lower()]

        scored_articles: dict[str, dict[str, Any]] = {}
        for term in terms:
            try:
                articles, _ = await self._knowledge_service.search_articles(
                    query=term,
                    page=1,
                    page_size=5,
                    status=ArticleStatus.PUBLISHED,
                )
            except Exception:
                continue

            for article in articles:
                article_key = str(article.id)
                payload = scored_articles.setdefault(
                    article_key,
                    {
                        "article": article,
                        "score": 0.0,
                    },
                )
                title = article.title.lower()
                content = (article.summary or article.content).lower()
                tag_text = " ".join(article.tags).lower()
                if term in title:
                    payload["score"] += 1.0
                if term in content:
                    payload["score"] += 1.0
                if term in tag_text:
                    payload["score"] += 0.5

        retrieved_documents = []
        for payload in sorted(
            scored_articles.values(), key=lambda item: item["score"], reverse=True
        ):
            article = payload["article"]
            retrieved_documents.append(
                {
                    "document_id": str(article.id),
                    "title": article.title,
                    "content": article.summary or article.content,
                    "score": round(payload["score"], 3),
                    "metadata": {"category": article.category, "tags": article.tags},
                }
            )

        state["retrieved_documents"] = retrieved_documents[:5]
        state["metadata"]["retrieved_count"] = len(state["retrieved_documents"])

    async def _validate_customer_exists(self, customer_id: UUID) -> None:
        """Ensure the customer referenced by the workflow exists."""
        if self._customer_service is None:
            return
        try:
            await self._customer_service.get_customer(customer_id)
        except CustomerNotFoundError as exc:
            raise ValueError("Customer not found.") from exc

    async def _persist_conversation_turns(
        self,
        initial_state: WorkflowState,
        final_state: WorkflowState,
    ) -> None:
        """Persist the user's message and the assistant response for this workflow."""
        if self._conversation_service is None or self.session is None:
            return

        conversation = await self._conversation_service.get_or_create_conversation(
            conversation_id=initial_state["conversation_id"],
            ticket_id=initial_state["ticket_id"],
            customer_id=initial_state["customer_id"],
        )
        await self._conversation_service.add_message(
            conversation.id,
            MessageCreate(
                sender_type=SenderType.CUSTOMER,
                message_type=MessageType.TEXT,
                content=initial_state["user_message"],
            ),
        )
        await self._conversation_service.add_message(
            conversation.id,
            MessageCreate(
                sender_type=SenderType.AI,
                message_type=MessageType.TEXT,
                content=final_state["ai_response"] or "",
            ),
        )

    def _to_response(
        self,
        state: WorkflowState,
        *,
        processing_time: float,
    ) -> AIProcessResponse:
        """Map final workflow state to the public response schema."""
        return AIProcessResponse(
            response=state["ai_response"] or "",
            intent=state["intent"] or DEFAULT_AI_ORCHESTRATOR_CONFIG.default_intent,
            confidence=state["confidence_score"],
            requires_human=state["requires_human"],
            processing_time=processing_time,
            workflow_path=state["workflow_path"],
            tools_used=state["selected_tools"],
            conversation_id=state["conversation_id"],
            error=state.get("error"),
        )

    def _failure_response(
        self,
        *,
        state: WorkflowState,
        processing_time: float,
        error: str,
    ) -> AIProcessResponse:
        """Build a structured response for graceful workflow failures."""
        config = DEFAULT_AI_ORCHESTRATOR_CONFIG
        return AIProcessResponse(
            response=config.failure_response,
            intent="workflow_error",
            confidence=config.failure_confidence,
            requires_human=True,
            processing_time=processing_time,
            workflow_path=state.get("workflow_path", []),
            tools_used=state.get("selected_tools", []),
            conversation_id=state["conversation_id"],
            error=error,
        )

    def _message_sender(self, sender_type: Any) -> str:
        """Map persisted sender types into the workflow history payload."""
        if sender_type == SenderType.AI:
            return "assistant"
        if sender_type == SenderType.SYSTEM:
            return "system"
        return "user"
