"""Dependency injection helpers."""

from app.services.health_service import HealthService


async def get_health_service() -> HealthService:
    """Provide a health service instance."""
    return HealthService()
