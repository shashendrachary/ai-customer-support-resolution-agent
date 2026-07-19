"""Typed state for the AI orchestration workflow."""

from datetime import UTC, datetime
from typing import Any, TypedDict
from uuid import UUID, uuid4


class ConversationHistoryItem(TypedDict):
    """Conversation history item used by future memory and context loaders."""

    sender: str
    content: str
    created_at: datetime | None


class RetrievedDocument(TypedDict):
    """Retrieved document placeholder for future RAG integration."""

    document_id: str
    title: str
    content: str
    score: float
    metadata: dict[str, Any]


class WorkflowState(TypedDict):
    """LangGraph state shared across AI orchestration nodes."""

    request_id: UUID
    conversation_id: UUID
    ticket_id: UUID
    customer_id: UUID
    user_message: str
    conversation_history: list[ConversationHistoryItem]
    retrieved_documents: list[RetrievedDocument]
    selected_tools: list[str]
    tool_outputs: dict[str, Any]
    ai_response: str | None
    confidence_score: float
    escalation_required: bool
    metadata: dict[str, Any]
    timestamps: dict[str, datetime]


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


def create_initial_state(
    *,
    conversation_id: UUID,
    ticket_id: UUID,
    customer_id: UUID,
    user_message: str,
) -> WorkflowState:
    """Create the initial workflow state for a support request."""
    return WorkflowState(
        request_id=uuid4(),
        conversation_id=conversation_id,
        ticket_id=ticket_id,
        customer_id=customer_id,
        user_message=user_message.strip(),
        conversation_history=[],
        retrieved_documents=[],
        selected_tools=[],
        tool_outputs={},
        ai_response=None,
        confidence_score=0.0,
        escalation_required=False,
        metadata={},
        timestamps={"created_at": utc_now()},
    )
