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
            summary="Enterprise customer support resolution backend.",
            description=(
                "Production-oriented FastAPI backend for authentication, health checks, "
                "conversation messaging, and knowledge-base article management. AI, RAG, "
                "ticket workflows, and dashboard behavior are intentionally separate modules."
            ),
            routes=app.routes,
            tags=[
                {
                    "name": "health",
                    "description": "Service health, readiness, and liveness probes.",
                },
                {
                    "name": "auth",
                    "description": "JWT authentication and authorization foundation.",
                },
                {
                    "name": "ai",
                    "description": "AI orchestration workflow endpoints powered by LangGraph.",
                },
                {
                    "name": "analytics",
                    "description": "Read-only operational analytics and reporting endpoints.",
                },
                {
                    "name": "customers",
                    "description": "Customer record management endpoints.",
                },
                {
                    "name": "conversations",
                    "description": "Conversation and message management endpoints.",
                },
                {
                    "name": "knowledge-base",
                    "description": (
                        "Knowledge article management prepared for future semantic retrieval."
                    ),
                },
                {
                    "name": "attachments",
                    "description": (
                        "Local file attachment upload, metadata, and download endpoints."
                    ),
                },
                {
                    "name": "search",
                    "description": "Unified keyword search across support resources.",
                },
                {
                    "name": "notifications",
                    "description": "Notification creation, read state, listing, and counts.",
                },
            ],
        )
        openapi_schema["info"]["x-service-name"] = "support-resolution-backend"
        components = openapi_schema.setdefault("components", {})
        security_schemes = components.setdefault("securitySchemes", {})
        security_schemes["JWT Bearer"] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT access token authentication.",
        }
        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[method-assign]
