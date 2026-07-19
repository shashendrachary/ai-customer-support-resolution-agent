"""Shared pytest fixtures."""

from collections.abc import AsyncIterator

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import dispose_database
from app.db.session import create_session_factory
from tests.unit.support import create_initialized_sqlite_engine


@pytest_asyncio.fixture()
async def session() -> AsyncIterator[AsyncSession]:
    """Create an isolated async database session for repository/service tests."""
    engine = await create_initialized_sqlite_engine()
    session_factory = create_session_factory(engine)

    try:
        async with session_factory() as database_session:
            yield database_session
    finally:
        await dispose_database(engine)
