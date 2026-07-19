"""AI orchestration API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.ai.dependencies import get_ai_orchestrator_service
from app.ai.orchestrator.schemas import AIProcessRequest, AIProcessResponse
from app.ai.orchestrator.service import AIOrchestratorService

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post(
    "/process",
    response_model=AIProcessResponse,
    summary="Process AI support request",
    description=(
        "Run the AI orchestration workflow for a support request. This endpoint currently "
        "uses deterministic placeholder logic and does not call an LLM, RAG, memory, or tools."
    ),
)
async def process_ai_request(
    payload: AIProcessRequest,
    service: Annotated[AIOrchestratorService, Depends(get_ai_orchestrator_service)],
) -> AIProcessResponse:
    """Process an AI support request through the orchestration graph."""
    return await service.process_request(payload)
