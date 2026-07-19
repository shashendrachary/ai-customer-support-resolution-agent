"""LangGraph edge registration for the AI orchestrator."""

from typing import Any

from langgraph.graph import END, START

LOAD_CONTEXT_NODE = "load_context"
CLASSIFY_INTENT_NODE = "classify_intent"
DETERMINE_RESOURCES_NODE = "determine_required_resources"
RETRIEVE_KNOWLEDGE_NODE = "retrieve_knowledge"
PREPARE_AI_CONTEXT_NODE = "prepare_ai_context"
GENERATE_RESPONSE_NODE = "generate_placeholder_response"

# Backwards-compatible aliases for the earlier foundation names.
ANALYZE_REQUEST_NODE = CLASSIFY_INTENT_NODE
DETERMINE_INTENT_NODE = CLASSIFY_INTENT_NODE
DETERMINE_TOOLS_NODE = DETERMINE_RESOURCES_NODE


def add_orchestrator_edges(graph: Any) -> None:
    """Register the initial deterministic orchestration flow."""
    graph.add_edge(START, LOAD_CONTEXT_NODE)
    graph.add_edge(LOAD_CONTEXT_NODE, CLASSIFY_INTENT_NODE)
    graph.add_edge(CLASSIFY_INTENT_NODE, DETERMINE_RESOURCES_NODE)
    graph.add_edge(DETERMINE_RESOURCES_NODE, RETRIEVE_KNOWLEDGE_NODE)
    graph.add_edge(RETRIEVE_KNOWLEDGE_NODE, PREPARE_AI_CONTEXT_NODE)
    graph.add_edge(PREPARE_AI_CONTEXT_NODE, GENERATE_RESPONSE_NODE)
    graph.add_edge(GENERATE_RESPONSE_NODE, END)
