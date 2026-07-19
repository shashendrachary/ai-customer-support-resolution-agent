"""AI orchestration dependencies."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.orchestrator.service import AIOrchestratorService
from app.db.session import get_session


def get_ai_orchestrator_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AIOrchestratorService:
    """Provide the AI orchestrator service."""
    return AIOrchestratorService(session=session)
