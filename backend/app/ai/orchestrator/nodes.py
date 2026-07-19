"""Reusable async LangGraph nodes for AI orchestration."""

from app.ai.orchestrator.config import DEFAULT_AI_ORCHESTRATOR_CONFIG
from app.ai.orchestrator.state import WorkflowState, utc_now
from app.core.logging import get_logger

logger = get_logger(__name__)


def _record_transition(state: WorkflowState, node_name: str) -> None:
    """Record and log a workflow node transition."""
    state["workflow_path"].append(node_name)
    logger.info(
        "ai_orchestrator_node_transition",
        request_id=str(state["request_id"]),
        node=node_name,
    )


async def load_context(state: WorkflowState) -> WorkflowState:
    """Load placeholder request context.

    Future memory, CRM, ticket, and knowledge loaders can replace this node
    without changing the graph topology.
    """
    _record_transition(state, "load_context")
    now = utc_now()
    state["customer_context"] = {
        "source": "placeholder_customer_context",
        "data": {"customer_id": str(state["customer_id"])},
        "loaded_at": now,
    }
    state["ticket_context"] = {
        "source": "placeholder_ticket_context",
        "data": {"ticket_id": str(state["ticket_id"])},
        "loaded_at": now,
    }
    state["knowledge_context"] = {
        "source": "placeholder_knowledge_context",
        "data": {"documents_available": 0},
        "loaded_at": now,
    }
    state["metadata"]["context_loaded"] = True
    state["timestamps"]["context_loaded_at"] = utc_now()
    return state


async def classify_intent(state: WorkflowState) -> WorkflowState:
    """Classify request intent with deterministic placeholder logic."""
    _record_transition(state, "classify_intent")
    normalized_message = " ".join(state["user_message"].split())
    state["user_message"] = normalized_message
    message = state["user_message"].lower()
    if any(keyword in message for keyword in ("refund", "billing", "invoice", "payment")):
        intent = "billing_support"
    elif any(keyword in message for keyword in ("broken", "error", "bug", "not working")):
        intent = "technical_support"
    elif any(keyword in message for keyword in ("human", "agent", "manager", "escalate")):
        intent = "escalation_request"
    else:
        intent = "general_support"

    state["intent"] = intent
    state["metadata"]["message_length"] = len(normalized_message)
    state["metadata"]["contains_question"] = "?" in normalized_message
    state["timestamps"]["intent_classified_at"] = utc_now()
    return state


async def determine_required_resources(state: WorkflowState) -> WorkflowState:
    """Determine future data/tool resources required by the request."""
    _record_transition(state, "determine_required_resources")
    intent = state["intent"] or DEFAULT_AI_ORCHESTRATOR_CONFIG.default_intent
    state["selected_tools"] = []
    state["retrieved_documents"] = state.get("retrieved_documents", [])
    state["metadata"]["required_resources"] = ["conversation_context", "ticket_context"]
    if intent in {"billing_support", "technical_support"}:
        state["metadata"]["required_resources"].append("knowledge_context")
    state["metadata"]["resource_selection_reason"] = (
        f"Placeholder resource selection for intent '{intent}'."
    )
    state["timestamps"]["resources_determined_at"] = utc_now()
    return state


async def prepare_ai_context(state: WorkflowState) -> WorkflowState:
    """Prepare normalized AI context for future prompt/model execution."""
    _record_transition(state, "prepare_ai_context")
    retrieval_context_chunks = []
    for document in state["retrieved_documents"]:
        retrieval_context_chunks.append(
            f"Title: {document['title']}\nContent: {document['content']}"
        )

    state["metadata"]["ai_context"] = {
        "conversation_history_count": len(state["conversation_history"]),
        "retrieved_document_count": len(state["retrieved_documents"]),
        "selected_tool_count": len(state["selected_tools"]),
        "conversation_history": [
            {"sender": item["sender"], "content": item["content"]}
            for item in state["conversation_history"]
        ],
        "retrieved_knowledge": [
            {"title": item["title"], "content": item["content"]}
            for item in state["retrieved_documents"]
        ],
        "retrieval_context": "\n\n".join(retrieval_context_chunks),
    }
    state["timestamps"]["ai_context_prepared_at"] = utc_now()
    return state


async def retrieve_knowledge(state: WorkflowState) -> WorkflowState:
    """Preserve any retrieved knowledge that was prepared before graph execution."""
    _record_transition(state, "retrieve_knowledge")
    if state["retrieved_documents"]:
        state["metadata"]["retrieval_error"] = None
        state["timestamps"]["knowledge_retrieval_at"] = utc_now()
        return state

    state["retrieved_documents"] = []
    query = state["user_message"].strip()
    if not query:
        state["metadata"]["retrieval_error"] = "empty_query"
        state["timestamps"]["knowledge_retrieval_at"] = utc_now()
        return state

    state["metadata"]["retrieval_error"] = None
    state["timestamps"]["knowledge_retrieval_at"] = utc_now()
    return state


async def generate_placeholder_response(state: WorkflowState) -> WorkflowState:
    """Generate a deterministic placeholder response for the current workflow."""
    _record_transition(state, "generate_placeholder_response")
    config = DEFAULT_AI_ORCHESTRATOR_CONFIG
    intent = state["intent"] or config.default_intent
    requires_human = intent == "escalation_request"
    state["ai_response"] = config.placeholder_response
    state["confidence_score"] = (
        config.human_required_confidence if requires_human else config.default_confidence
    )
    state["requires_human"] = requires_human
    state["timestamps"]["response_generated_at"] = utc_now()
    return state


# Backwards-compatible aliases for the earlier foundation names.
load_conversation_context = load_context
determine_intent = classify_intent
determine_required_tools = determine_required_resources
