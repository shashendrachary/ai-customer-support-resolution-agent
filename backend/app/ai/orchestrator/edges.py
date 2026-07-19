"""LangGraph edge registration for the AI orchestrator."""

from typing import Any

from langgraph.graph import END, START

LOAD_CONTEXT_NODE = "load_conversation_context"
ANALYZE_REQUEST_NODE = "analyze_request"
DETERMINE_INTENT_NODE = "determine_intent"
DETERMINE_TOOLS_NODE = "determine_required_tools"
GENERATE_RESPONSE_NODE = "generate_placeholder_response"


def add_orchestrator_edges(graph: Any) -> None:
    """Register the initial deterministic orchestration flow."""
    graph.add_edge(START, LOAD_CONTEXT_NODE)
    graph.add_edge(LOAD_CONTEXT_NODE, ANALYZE_REQUEST_NODE)
    graph.add_edge(ANALYZE_REQUEST_NODE, DETERMINE_INTENT_NODE)
    graph.add_edge(DETERMINE_INTENT_NODE, DETERMINE_TOOLS_NODE)
    graph.add_edge(DETERMINE_TOOLS_NODE, GENERATE_RESPONSE_NODE)
    graph.add_edge(GENERATE_RESPONSE_NODE, END)
