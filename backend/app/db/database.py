from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

from app.core.config import Settings, get_settings
from app.db import registry  # noqa: F401


def create_database_engine(settings: Settings | None = None) -> AsyncEngine:
    """Create the async SQLAlchemy engine.

    Args:
        settings: Optional settings object. The cached app settings are used
            when no explicit settings are supplied.

    Returns:
        Configured async SQLAlchemy engine.
    """
    app_settings = settings or get_settings()
    engine_kwargs: dict[str, object] = {
        "echo": app_settings.database_echo,
        "pool_pre_ping": True,
    }

    if app_settings.database_url.startswith("postgresql"):
        engine_kwargs["pool_size"] = app_settings.database_pool_size
    if app_settings.database_url == "sqlite+aiosqlite:///:memory:":
        engine_kwargs["connect_args"] = {"check_same_thread": False}
        engine_kwargs["poolclass"] = StaticPool

    return create_async_engine(app_settings.database_url, **engine_kwargs)


engine = create_database_engine()


async def init_database(database_engine: AsyncEngine = engine) -> None:
    """Initialize database metadata.

    Alembic is the production schema-management path. This helper exists for
    test and local bootstrap scenarios where metadata creation is appropriate.
    """
    async with database_engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)


async def dispose_database(database_engine: AsyncEngine = engine) -> None:
    """Dispose the database engine connection pool."""
    await database_engine.dispose()


async def check_database_health(database_engine: AsyncEngine = engine) -> bool:
    """Check whether the database accepts a trivial query.

    Args:
        database_engine: Async database engine to check.

    Returns:
        True when the database responds successfully, otherwise False.
    """
    try:
        async with database_engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def lifespan_database(database_engine: AsyncEngine = engine) -> AsyncIterator[None]:
    """Yield with a database engine available, then dispose it."""
    try:
        yield
    finally:
        await dispose_database(database_engine)
