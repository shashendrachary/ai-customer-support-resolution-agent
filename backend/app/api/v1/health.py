from typing import Annotated

from fastapi import APIRouter, Depends

from app.dependencies import get_health_service
from app.schemas.common import HealthResponse
from app.services.health_service import HealthService

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Health check")
async def health(
    health_service: Annotated[HealthService, Depends(get_health_service)],
) -> HealthResponse:
    """Return general application health."""
    return await health_service.health()


@router.get("/ready", response_model=HealthResponse, summary="Readiness check")
async def ready(
    health_service: Annotated[HealthService, Depends(get_health_service)],
) -> HealthResponse:
    """Return application readiness."""
    return await health_service.readiness()


@router.get("/live", response_model=HealthResponse, summary="Liveness check")
async def live(
    health_service: Annotated[HealthService, Depends(get_health_service)],
) -> HealthResponse:
    """Return application liveness."""
    return await health_service.liveness()
