from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.core.config import Settings


def configure_openapi(app: FastAPI, settings: Settings) -> None:
    """Configure custom OpenAPI metadata."""

    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema

        openapi_schema = get_openapi(
            title=settings.app_name,
            version="0.1.0",
            summary="Backend API foundation for the support resolution platform.",
            description=(
                "Enterprise backend foundation. Business APIs, authentication, "
                "database models, and AI behavior are intentionally not implemented."
            ),
            routes=app.routes,
        )
        openapi_schema["info"]["x-service-name"] = "support-resolution-backend"
        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[method-assign]
