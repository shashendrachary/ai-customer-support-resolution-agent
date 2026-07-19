"""AI orchestrator service layer."""

from typing import Any, cast

from app.ai.orchestrator.graph import build_orchestrator_graph
from app.ai.orchestrator.schemas import AIProcessRequest, AIProcessResponse
from app.ai.orchestrator.state import WorkflowState, create_initial_state


class AIOrchestratorService:
    """Service facade for AI workflow orchestration."""

    def __init__(self, graph: Any | None = None) -> None:
        """Initialize the orchestrator service."""
        self._graph = graph or build_orchestrator_graph()

    async def process_request(self, payload: AIProcessRequest) -> AIProcessResponse:
        """Process an AI request through the orchestration graph."""
        initial_state = create_initial_state(
            conversation_id=payload.conversation_id,
            ticket_id=payload.ticket_id,
            customer_id=payload.customer_id,
            user_message=payload.message,
        )
        final_state = await self.execute_graph(initial_state)
        return AIProcessResponse(
            response=final_state["ai_response"] or "",
            confidence=final_state["confidence_score"],
            intent=str(final_state["metadata"].get("intent", "general_support")),
            tools_used=final_state["selected_tools"],
            escalation_required=final_state["escalation_required"],
        )

    async def execute_graph(self, state: WorkflowState) -> WorkflowState:
        """Execute the compiled LangGraph workflow."""
        result = await self._graph.ainvoke(state)
        return cast(WorkflowState, result)

    def get_graph(self) -> Any:
        """Return the compiled LangGraph instance."""
        return self._graph
