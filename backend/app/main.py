from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api.router import create_api_router
from app.api.v1.health import router as root_health_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.core.openapi import configure_openapi
from app.exceptions.handlers import register_exception_handlers
from app.middleware.request_id import RequestIdMiddleware
from app.db.session import configure_session_factory

logger = get_logger(__name__)


async def on_startup(settings: Settings) -> None:
    """Run startup hooks."""
    logger.info(
        "backend_startup",
        environment=settings.environment,
        api_v1_prefix=settings.api_v1_prefix,
    )


async def on_shutdown() -> None:
    """Run shutdown hooks."""
    logger.info("backend_shutdown")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown lifecycle."""
    await on_startup(app.state.settings)
    yield
    await on_shutdown()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)

    app = FastAPI(
        title=app_settings.app_name,
        version="0.1.0",
        docs_url="/docs" if app_settings.environment != "production" else None,
        redoc_url="/redoc" if app_settings.environment != "production" else None,
        lifespan=lifespan,
    )

    app.state.settings = app_settings
    configure_session_factory(app_settings)

    app.add_middleware(GZipMiddleware, minimum_size=app_settings.gzip_minimum_size)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestIdMiddleware, header_name=app_settings.request_id_header)

    register_exception_handlers(app)
    app.include_router(root_health_router)
    app.include_router(create_api_router(app_settings))
    configure_openapi(app, app_settings)

    return app


app = create_app()
