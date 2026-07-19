"""Reusable async LangGraph nodes for AI orchestration."""

from app.ai.orchestrator.state import WorkflowState, utc_now


async def load_conversation_context(state: WorkflowState) -> WorkflowState:
    """Load conversation context placeholder."""
    state["conversation_history"] = []
    state["metadata"]["context_loaded"] = True
    state["timestamps"]["context_loaded_at"] = utc_now()
    return state


async def analyze_request(state: WorkflowState) -> WorkflowState:
    """Analyze the incoming user request with deterministic placeholder logic."""
    normalized_message = " ".join(state["user_message"].split())
    state["user_message"] = normalized_message
    state["metadata"]["message_length"] = len(normalized_message)
    state["metadata"]["contains_question"] = "?" in normalized_message
    state["timestamps"]["request_analyzed_at"] = utc_now()
    return state


async def determine_intent(state: WorkflowState) -> WorkflowState:
    """Determine request intent with keyword-based placeholder logic."""
    message = state["user_message"].lower()
    if any(keyword in message for keyword in ("refund", "billing", "invoice", "payment")):
        intent = "billing_support"
    elif any(keyword in message for keyword in ("broken", "error", "bug", "not working")):
        intent = "technical_support"
    elif any(keyword in message for keyword in ("human", "agent", "manager", "escalate")):
        intent = "escalation_request"
    else:
        intent = "general_support"

    state["metadata"]["intent"] = intent
    state["timestamps"]["intent_determined_at"] = utc_now()
    return state


async def determine_required_tools(state: WorkflowState) -> WorkflowState:
    """Select required tools placeholder without executing tool calls."""
    intent = state["metadata"].get("intent")
    state["selected_tools"] = []
    state["metadata"]["tool_selection_reason"] = (
        f"No tools selected for placeholder intent '{intent}'."
    )
    state["timestamps"]["tools_determined_at"] = utc_now()
    return state


async def generate_placeholder_response(state: WorkflowState) -> WorkflowState:
    """Generate a deterministic placeholder AI response."""
    intent = str(state["metadata"].get("intent", "general_support"))
    escalation_required = intent == "escalation_request"
    state["ai_response"] = (
        "Your request has been received and routed through the AI orchestration workflow. "
        "A production response generator will be connected in a future module."
    )
    state["confidence_score"] = 0.92 if not escalation_required else 0.72
    state["escalation_required"] = escalation_required
    state["timestamps"]["response_generated_at"] = utc_now()
    return state
