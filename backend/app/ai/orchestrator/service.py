"""AI orchestrator service layer."""

from time import perf_counter
from typing import Any, cast

from app.ai.orchestrator.config import DEFAULT_AI_ORCHESTRATOR_CONFIG
from app.ai.orchestrator.graph import build_orchestrator_graph
from app.ai.orchestrator.schemas import AIProcessRequest, AIProcessResponse
from app.ai.orchestrator.state import WorkflowState, create_initial_state
from app.core.logging import get_logger

logger = get_logger(__name__)


class AIOrchestratorService:
    """Service facade for AI workflow orchestration."""

    def __init__(self, graph: Any | None = None) -> None:
        """Initialize the orchestrator service."""
        self._graph = graph or self.initialize_graph()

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
            final_state = await self.execute(initial_state)
            processing_time = round(perf_counter() - started_at, 6)
            logger.info(
                "ai_orchestrator_request_processed",
                request_id=str(final_state["request_id"]),
                intent=final_state["intent"],
                processing_time=processing_time,
            )
            return self._to_response(final_state, processing_time=processing_time)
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
            error=error,
        )
