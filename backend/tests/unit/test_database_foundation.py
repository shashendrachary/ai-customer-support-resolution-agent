from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from sqlmodel import Field

from app.core.config import Settings
from app.db.base import BaseSQLModel
from app.db.database import (
    check_database_health,
    create_database_engine,
    dispose_database,
    init_database,
)
from app.db.mixins import CreatedAtMixin, SoftDeleteMixin, UpdatedAtMixin, UUIDPrimaryKeyMixin
from app.db.repository import Repository
from app.db.session import create_session_factory


class RepositoryTestEntity(
    UUIDPrimaryKeyMixin,
    CreatedAtMixin,
    UpdatedAtMixin,
    SoftDeleteMixin,
    BaseSQLModel,
    table=True,
):
    """Test-only SQLModel entity for repository coverage."""

    __tablename__ = "repository_test_entities"

    name: str = Field(index=True)


@pytest.fixture()
async def test_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated async database engine for unit tests."""
    settings = Settings(
        environment="test",
        database_url="sqlite+aiosqlite:///:memory:",
        database_echo=False,
        database_pool_size=1,
    )
    engine = create_database_engine(settings)
    await init_database(engine)

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest.mark.asyncio()
async def test_database_initialization(test_engine: AsyncEngine) -> None:
    """Database initialization should create SQLModel metadata."""
    assert await check_database_health(test_engine) is True


@pytest.mark.asyncio()
async def test_session_creation(test_engine: AsyncEngine) -> None:
    """Session factory should create async sessions."""
    session_factory = create_session_factory(test_engine)

    async with session_factory() as session:
        assert isinstance(session, AsyncSession)


@pytest.mark.asyncio()
async def test_repository_crud_and_pagination(test_engine: AsyncEngine) -> None:
    """Repository should support create, read, update, delete, and pagination."""
    session_factory = create_session_factory(test_engine)

    async with session_factory() as session:
        repository = Repository(RepositoryTestEntity, session)

        created = await repository.create(RepositoryTestEntity(name="initial"))
        await session.commit()

        assert isinstance(created.id, UUID)

        fetched = await repository.get_by_id(created.id)
        assert fetched is not None
        assert fetched.name == "initial"

        updated = await repository.update(fetched, {"name": "updated"})
        await session.commit()

        assert updated.name == "updated"

        items, total = await repository.paginate(page=1, page_size=10)
        assert total == 1
        assert [item.name for item in items] == ["updated"]

        await repository.delete(updated)
        await session.commit()

        assert await repository.get_by_id(created.id) is None


@pytest.mark.asyncio()
async def test_database_health_check(test_engine: AsyncEngine) -> None:
    """Database health check should return true for a responsive database."""
    assert await check_database_health(test_engine) is True
