"""LangGraph construction for the AI orchestrator."""

from typing import Any

from langgraph.graph import StateGraph

from app.ai.orchestrator.edges import (
    ANALYZE_REQUEST_NODE,
    DETERMINE_INTENT_NODE,
    DETERMINE_TOOLS_NODE,
    GENERATE_RESPONSE_NODE,
    LOAD_CONTEXT_NODE,
    add_orchestrator_edges,
)
from app.ai.orchestrator.nodes import (
    analyze_request,
    determine_intent,
    determine_required_tools,
    generate_placeholder_response,
    load_conversation_context,
)
from app.ai.orchestrator.state import WorkflowState


def build_orchestrator_graph() -> Any:
    """Build and compile the initial AI orchestration graph."""
    graph = StateGraph(WorkflowState)
    graph.add_node(LOAD_CONTEXT_NODE, load_conversation_context)
    graph.add_node(ANALYZE_REQUEST_NODE, analyze_request)
    graph.add_node(DETERMINE_INTENT_NODE, determine_intent)
    graph.add_node(DETERMINE_TOOLS_NODE, determine_required_tools)
    graph.add_node(GENERATE_RESPONSE_NODE, generate_placeholder_response)
    add_orchestrator_edges(graph)
    return graph.compile()
