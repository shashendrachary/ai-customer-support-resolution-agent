"""LangGraph construction for the AI orchestrator."""

from typing import Any

from langgraph.graph import StateGraph

from app.ai.orchestrator.edges import (
    CLASSIFY_INTENT_NODE,
    DETERMINE_RESOURCES_NODE,
    GENERATE_RESPONSE_NODE,
    LOAD_CONTEXT_NODE,
    PREPARE_AI_CONTEXT_NODE,
    add_orchestrator_edges,
)
from app.ai.orchestrator.nodes import (
    classify_intent,
    determine_required_resources,
    generate_placeholder_response,
    load_context,
    prepare_ai_context,
)
from app.ai.orchestrator.nodes import retrieve_knowledge
from app.ai.orchestrator.state import WorkflowState


def build_orchestrator_graph() -> Any:
    """Build and compile the initial AI orchestration graph."""
    graph = StateGraph(WorkflowState)
    graph.add_node(LOAD_CONTEXT_NODE, load_context)
    graph.add_node(CLASSIFY_INTENT_NODE, classify_intent)
    graph.add_node(DETERMINE_RESOURCES_NODE, determine_required_resources)
    graph.add_node("retrieve_knowledge", retrieve_knowledge)
    graph.add_node(PREPARE_AI_CONTEXT_NODE, prepare_ai_context)
    graph.add_node(GENERATE_RESPONSE_NODE, generate_placeholder_response)
    add_orchestrator_edges(graph)
    return graph.compile()
