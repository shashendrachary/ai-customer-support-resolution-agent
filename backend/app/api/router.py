from fastapi import APIRouter

from app.api.v1.router import api_router as v1_router
from app.core.config import Settings


def create_api_router(settings: Settings) -> APIRouter:
    """Create the top-level API router."""
    router = APIRouter()
    router.include_router(v1_router, prefix=settings.api_v1_prefix)
    return router
