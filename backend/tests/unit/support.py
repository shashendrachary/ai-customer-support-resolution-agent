"""Shared unit-test helpers."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

from app.auth import models as auth_models  # noqa: F401
from app.core.config import Settings
from app.db.database import create_database_engine, init_database
from app.domain import models as domain_models  # noqa: F401
from app.notifications import models as notification_models  # noqa: F401


def make_sqlite_settings(**overrides: Any) -> Settings:
    """Create settings for an isolated in-memory SQLite test database."""
    values: dict[str, Any] = {
        "environment": "test",
        "database_url": "sqlite+aiosqlite:///:memory:",
        "database_echo": False,
        "database_pool_size": 1,
    }
    values.update(overrides)
    return Settings(**values)


async def create_initialized_sqlite_engine(settings: Settings | None = None) -> AsyncEngine:
    """Create and initialize an in-memory SQLite async engine."""
    engine = create_database_engine(settings or make_sqlite_settings())
    await init_database(engine)
    return engine
