from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.db.database import engine


def create_session_factory(
    database_engine: AsyncEngine = engine,
) -> async_sessionmaker[AsyncSession]:
    """Create an async session factory.

    Args:
        database_engine: Async SQLAlchemy engine.

    Returns:
        Async session factory bound to the provided engine.
    """
    return async_sessionmaker(
        bind=database_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )


async_session_factory = create_session_factory()


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide an async database session dependency."""
    async with async_session_factory() as session:
        yield session
