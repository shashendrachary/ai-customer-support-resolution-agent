"""AI orchestrator unit tests."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.ai.orchestrator.graph import build_orchestrator_graph
from app.ai.orchestrator.schemas import AIProcessRequest
from app.ai.orchestrator.service import AIOrchestratorService
from app.ai.orchestrator.state import create_initial_state
from app.main import create_app
from tests.unit.support import make_sqlite_settings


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
    assert state["retrieved_documents"] == []
    assert state["selected_tools"] == []
    assert state["tool_outputs"] == {}
    assert state["ai_response"] is None
    assert state["confidence_score"] == 0.0
    assert state["escalation_required"] is False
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

    assert result["metadata"]["context_loaded"] is True
    assert result["metadata"]["intent"] == "billing_support"
    assert result["selected_tools"] == []
    assert result["ai_response"] is not None
    assert result["confidence_score"] == 0.92
    assert result["escalation_required"] is False


@pytest.mark.asyncio()
async def test_service_process_request() -> None:
    """Service should return the public AI process response shape."""
    service = AIOrchestratorService()
    payload = AIProcessRequest(
        conversation_id=uuid4(),
        ticket_id=uuid4(),
        customer_id=uuid4(),
        message="Please escalate this to a human agent.",
    )

    response = await service.process_request(payload)

    assert response.intent == "escalation_request"
    assert response.tools_used == []
    assert response.escalation_required is True
    assert response.confidence == 0.72
    assert "orchestration workflow" in response.response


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
    assert final_state["metadata"]["intent"] == "technical_support"
    assert final_state["ai_response"] is not None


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
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "billing_support"
    assert payload["tools_used"] == []
    assert payload["confidence"] == 0.92
    assert payload["escalation_required"] is False
