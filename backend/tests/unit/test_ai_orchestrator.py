"""AI orchestrator unit tests."""

from typing import cast
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.orchestrator.graph import build_orchestrator_graph
from app.ai.orchestrator.nodes import (
    classify_intent,
    determine_required_resources,
    generate_placeholder_response,
    load_context,
    prepare_ai_context,
)
from app.ai.orchestrator.schemas import AIProcessRequest
from app.ai.orchestrator.service import AIOrchestratorService
from app.ai.orchestrator.state import WorkflowState, create_initial_state
from app.conversations.service import ConversationService
from app.customers.models import Customer, CustomerStatus
from app.db.session import create_session_factory
from app.domain.models import SupportTicket
from app.knowledge_base.models import ArticleStatus
from app.knowledge_base.schemas import ArticleCreate
from app.knowledge_base.service import KnowledgeArticleService
from app.main import create_app
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


class FailingGraph:
    """Test graph that simulates a workflow failure."""

    async def ainvoke(self, state: WorkflowState) -> WorkflowState:
        """Raise a deterministic workflow error."""
        raise RuntimeError("graph failed")


async def _create_customer_and_ticket(session: AsyncSession) -> tuple[Customer, SupportTicket]:
    """Create persisted customer and ticket fixtures for orchestrator tests."""
    customer = Customer(
        customer_number="CUS-TEST-001",
        first_name="Ada",
        last_name="Lovelace",
        email="ada@example.com",
        phone="1234567890",
        company="Example Co",
        status=CustomerStatus.ACTIVE,
    )
    session.add(customer)
    await session.flush()

    ticket = SupportTicket(
        ticket_number="TKT-TEST-001",
        title="Billing issue",
        description="Customer reports billing problem.",
        customer_id=customer.id,
    )
    session.add(ticket)
    await session.flush()
    await session.commit()
    await session.refresh(customer)
    await session.refresh(ticket)
    return customer, ticket


def test_state_creation() -> None:
    """Initial workflow state should contain required typed fields."""
    conversation_id = uuid4()
    ticket_id = uuid4()
    customer_id = uuid4()

    state = create_initial_state(
        conversation_id=conversation_id,
        ticket_id=ticket_id,
        customer_id=customer_id,
        user_message="  I need billing help.  ",
    )

    assert isinstance(state["request_id"], UUID)
    assert state["conversation_id"] == conversation_id
    assert state["ticket_id"] == ticket_id
    assert state["customer_id"] == customer_id
    assert state["user_message"] == "I need billing help."
    assert state["conversation_history"] == []
    assert state["customer_context"] is None
    assert state["ticket_context"] is None
    assert state["knowledge_context"] is None
    assert state["retrieved_documents"] == []
    assert state["selected_tools"] == []
    assert state["tool_results"] == {}
    assert state["intent"] is None
    assert state["ai_response"] is None
    assert state["confidence_score"] == 0.0
    assert state["requires_human"] is False
    assert state["workflow_path"] == []
    assert "created_at" in state["timestamps"]


@pytest.mark.asyncio()
async def test_graph_initialization_and_execution() -> None:
    """Compiled LangGraph should execute the initial workflow path."""
    graph = build_orchestrator_graph()
    state = create_initial_state(
        conversation_id=uuid4(),
        ticket_id=uuid4(),
        customer_id=uuid4(),
        user_message="My invoice has a billing issue.",
    )

    result = await graph.ainvoke(state)

    assert result["customer_context"] is not None
    assert result["ticket_context"] is not None
    assert result["knowledge_context"] is not None
    assert result["metadata"]["context_loaded"] is True
    assert result["intent"] == "billing_support"
    assert result["selected_tools"] == []
    assert result["ai_response"] is not None
    assert result["confidence_score"] == 0.92
    assert result["requires_human"] is False
    assert result["workflow_path"] == [
        "load_context",
        "classify_intent",
        "determine_required_resources",
        "retrieve_knowledge",
        "prepare_ai_context",
        "generate_placeholder_response",
    ]


@pytest.mark.asyncio()
async def test_node_execution() -> None:
    """Individual nodes should mutate only their part of the workflow state."""
    state = create_initial_state(
        conversation_id=uuid4(),
        ticket_id=uuid4(),
        customer_id=uuid4(),
        user_message="The product is broken.",
    )

    state = await load_context(state)
    state = await classify_intent(state)
    state = await determine_required_resources(state)
    state = await prepare_ai_context(state)
    state = await generate_placeholder_response(state)

    assert state["intent"] == "technical_support"
    assert state["metadata"]["required_resources"] == [
        "conversation_context",
        "ticket_context",
        "knowledge_context",
    ]
    assert state["metadata"]["ai_context"]["selected_tool_count"] == 0
    assert state["ai_response"] is not None


@pytest.mark.asyncio()
async def test_retrieve_knowledge_injects_matching_articles_into_state() -> None:
    """The orchestrator should populate retrieved documents from the knowledge base."""
    engine = await create_initialized_sqlite_engine()
    session_factory = create_session_factory(engine)

    async with session_factory() as database_session:
        knowledge_service = KnowledgeArticleService(database_session)
        await knowledge_service.create_article(
            ArticleCreate(
                title="Refund policy",
                content="Customers can request refunds within 30 days of purchase.",
                summary="Refunds are available within 30 days.",
                category="billing",
                tags=["refund", "billing"],
                status=ArticleStatus.PUBLISHED,
            )
        )
        service = AIOrchestratorService(session=database_session)
        state = create_initial_state(
            conversation_id=uuid4(),
            ticket_id=uuid4(),
            customer_id=uuid4(),
            user_message="I need help with my refund.",
        )

        final_state = await service.execute(state)

        assert final_state["retrieved_documents"]
        assert final_state["retrieved_documents"][0]["title"] == "Refund policy"
        assert final_state["metadata"]["retrieved_count"] == 1

    await engine.dispose()


@pytest.mark.asyncio()
async def test_conversation_service_loads_recent_messages() -> None:
    """Conversation service should load recent history in chronological order."""
    engine = await create_initialized_sqlite_engine()
    session_factory = create_session_factory(engine)

    async with session_factory() as database_session:
        customer, ticket = await _create_customer_and_ticket(database_session)
        conversation_service = ConversationService(database_session)
        conversation = await conversation_service.create_conversation(
            payload=type(
                "ConversationCreate",
                (),
                {"ticket_id": ticket.id, "customer_id": customer.id},
            )()
        )

        await conversation_service.add_message(
            conversation.id,
            type(
                "MessageCreate",
                (),
                {
                    "sender_type": "customer",
                    "message_type": "text",
                    "content": "first",
                    "attachments": [],
                },
            )(),
        )
        await conversation_service.add_message(
            conversation.id,
            type(
                "MessageCreate",
                (),
                {
                    "sender_type": "ai",
                    "message_type": "text",
                    "content": "second",
                    "attachments": [],
                },
            )(),
        )
        await conversation_service.add_message(
            conversation.id,
            type(
                "MessageCreate",
                (),
                {
                    "sender_type": "customer",
                    "message_type": "text",
                    "content": "third",
                    "attachments": [],
                },
            )(),
        )

        history = await conversation_service.get_recent_messages(conversation.id, limit=10)

        assert [message.content for message in history] == ["first", "second", "third"]

    await engine.dispose()


@pytest.mark.asyncio()
async def test_service_process_request_creates_conversation_and_persists_messages() -> None:
    """Service should create a conversation and persist user/assistant turns."""
    engine = await create_initialized_sqlite_engine()
    session_factory = create_session_factory(engine)

    async with session_factory() as database_session:
        customer, ticket = await _create_customer_and_ticket(database_session)
        service = AIOrchestratorService(session=database_session)
        payload = AIProcessRequest(
            conversation_id=uuid4(),
            ticket_id=ticket.id,
            customer_id=customer.id,
            message="Please escalate this to a human agent.",
        )

        response = await service.process_request(payload)
        conversation_service = ConversationService(database_session)
        history = await conversation_service.get_recent_messages(payload.conversation_id, limit=10)

        assert response.intent == "escalation_request"
        assert response.tools_used == []
        assert response.requires_human is True
        assert response.confidence == 0.72
        assert response.processing_time >= 0.0
        assert response.workflow_path[-1] == "generate_placeholder_response"
        assert response.conversation_id == payload.conversation_id
        assert [message.content for message in history] == [payload.message, response.response]

    await engine.dispose()


@pytest.mark.asyncio()
async def test_service_execute_graph_and_get_graph() -> None:
    """Service should expose graph execution and graph access methods."""
    service = AIOrchestratorService()
    state = create_initial_state(
        conversation_id=uuid4(),
        ticket_id=uuid4(),
        customer_id=uuid4(),
        user_message="The app is not working.",
    )

    final_state = await service.execute_graph(state)

    assert service.get_graph() is not None
    assert final_state["intent"] == "technical_support"
    assert final_state["ai_response"] is not None


def test_service_validate_state() -> None:
    """State validation should reject malformed workflow input."""
    service = AIOrchestratorService()
    state = create_initial_state(
        conversation_id=uuid4(),
        ticket_id=uuid4(),
        customer_id=uuid4(),
        user_message="Valid message",
    )

    service.validate_state(state)
    invalid_state = cast(WorkflowState, {**state, "user_message": "   "})

    with pytest.raises(ValueError):
        service.validate_state(invalid_state)


@pytest.mark.asyncio()
async def test_service_graceful_failure_response() -> None:
    """Service should return a structured error response on workflow failure."""
    service = AIOrchestratorService(graph=FailingGraph())
    payload = AIProcessRequest(
        conversation_id=uuid4(),
        ticket_id=uuid4(),
        customer_id=uuid4(),
        message="Please help.",
    )

    response = await service.process_request(payload)

    assert response.intent == "workflow_error"
    assert response.requires_human is True
    assert response.confidence == 0.0
    assert response.error == "graph failed"


def test_ai_process_endpoint() -> None:
    """AI process endpoint should run the orchestrator workflow."""
    app = create_app(make_sqlite_settings())

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/ai/process",
            json={
                "conversation_id": str(uuid4()),
                "ticket_id": str(uuid4()),
                "customer_id": str(uuid4()),
                "message": "I need help with a refund.",
                "metadata": {"channel": "unit-test"},
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "workflow_error"
    assert payload["tools_used"] == []
    assert payload["confidence"] == 0.0
    assert payload["requires_human"] is True
    assert payload["processing_time"] >= 0.0
    assert payload["workflow_path"] == []
    assert payload["conversation_id"] is not None
    assert payload["error"] is not None
