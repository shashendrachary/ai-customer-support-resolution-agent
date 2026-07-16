from app.schemas.common import HealthResponse


class HealthService:
    """Service for application health checks."""

    async def health(self) -> HealthResponse:
        """Return general health status."""
        return HealthResponse(status="ok")

    async def readiness(self) -> HealthResponse:
        """Return readiness status for traffic routing."""
        return HealthResponse(status="ok")

    async def liveness(self) -> HealthResponse:
        """Return liveness status for process supervision."""
        return HealthResponse(status="ok")
