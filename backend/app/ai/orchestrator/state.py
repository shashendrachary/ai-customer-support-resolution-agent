"""Typed state for the AI orchestration workflow."""

from datetime import UTC, datetime
from typing import Any, NotRequired, TypedDict
from uuid import UUID, uuid4


class ConversationHistoryItem(TypedDict):
    """Conversation history item used by future memory and context loaders."""

    sender: str
    content: str
    created_at: datetime | None


class RetrievedDocument(TypedDict):
    """Retrieved document payload for lightweight keyword-based RAG."""

    document_id: str
    title: str
    content: str
    score: float
    metadata: dict[str, Any]


class ContextPayload(TypedDict):
    """Generic context payload reserved for future data loaders."""

    source: str
    data: dict[str, Any]
    loaded_at: datetime


class WorkflowState(TypedDict):
    """LangGraph state shared across AI orchestration nodes."""

    request_id: UUID
    conversation_id: UUID
    ticket_id: UUID
    customer_id: UUID
    user_message: str
    conversation_history: list[ConversationHistoryItem]
    customer_context: ContextPayload | None
    ticket_context: ContextPayload | None
    knowledge_context: ContextPayload | None
    retrieved_documents: list[RetrievedDocument]
    selected_tools: list[str]
    tool_results: dict[str, Any]
    intent: str | None
    confidence_score: float
    ai_response: str | None
    requires_human: bool
    metadata: dict[str, Any]
    timestamps: dict[str, datetime]
    workflow_path: list[str]
    error: NotRequired[str | None]


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


def create_initial_state(
    *,
    conversation_id: UUID,
    ticket_id: UUID,
    customer_id: UUID,
    user_message: str,
    metadata: dict[str, Any] | None = None,
) -> WorkflowState:
    """Create the initial workflow state for a support request."""
    return WorkflowState(
        request_id=uuid4(),
        conversation_id=conversation_id,
        ticket_id=ticket_id,
        customer_id=customer_id,
        user_message=user_message.strip(),
        conversation_history=[],
        customer_context=None,
        ticket_context=None,
        knowledge_context=None,
        retrieved_documents=[],
        selected_tools=[],
        tool_results={},
        intent=None,
        confidence_score=0.0,
        ai_response=None,
        requires_human=False,
        metadata=metadata or {},
        timestamps={"created_at": utc_now()},
        workflow_path=[],
        error=None,
    )
