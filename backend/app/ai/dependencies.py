"""AI orchestration dependencies."""

from app.ai.orchestrator.service import AIOrchestratorService


def get_ai_orchestrator_service() -> AIOrchestratorService:
    """Provide the AI orchestrator service."""
    return AIOrchestratorService()
