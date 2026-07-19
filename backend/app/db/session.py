from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.db.database import create_database_engine, engine

_session_factory: async_sessionmaker[AsyncSession] | None = None


def create_session_factory(
    database_engine: AsyncEngine | None = None,
) -> async_sessionmaker[AsyncSession]:
    """Create an async session factory."""
    bind_engine = database_engine or engine
    return async_sessionmaker(
        bind=bind_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )


def configure_session_factory(settings: Settings | None = None) -> async_sessionmaker[AsyncSession]:
    """Configure the shared session factory for the active application settings."""
    global _session_factory
    database_engine = create_database_engine(settings) if settings is not None else engine
    _session_factory = create_session_factory(database_engine)
    return _session_factory


async_session_factory = create_session_factory()


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide an async database session dependency."""
    session_factory = _session_factory or async_session_factory
    async with session_factory() as session:
        yield session
