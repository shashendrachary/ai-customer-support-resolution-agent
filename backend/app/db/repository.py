from collections.abc import Sequence
from typing import Any

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import SQLModel, select


class Repository[ModelT: SQLModel]:
    """Generic async repository for SQLModel entities."""

    def __init__(self, model: type[ModelT], session: AsyncSession) -> None:
        """Initialize repository.

        Args:
            model: SQLModel entity class.
            session: Async database session.
        """
        self.model = model
        self.session = session

    async def create(self, instance: ModelT) -> ModelT:
        """Persist a model instance."""
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def get(self, entity_id: Any) -> ModelT | None:
        """Return an entity by primary key."""
        return await self.session.get(self.model, entity_id)

    async def get_by_id(self, entity_id: Any) -> ModelT | None:
        """Return an entity by primary key."""
        return await self.get(entity_id)

    async def list(self, *, offset: int = 0, limit: int = 100) -> Sequence[ModelT]:
        """Return a paginated list of entities."""
        statement = select(self.model).offset(offset).limit(limit)
        result = await self.session.execute(statement)
        return result.scalars().all()

    async def count(self) -> int:
        """Return total row count for the entity."""
        statement = select(func.count()).select_from(self.model)
        result = await self.session.execute(statement)
        return int(result.scalar_one())

    async def paginate(self, *, page: int = 1, page_size: int = 50) -> tuple[Sequence[ModelT], int]:
        """Return entities and total count for a page.

        Args:
            page: One-based page number.
            page_size: Number of entities per page.

        Returns:
            Tuple containing page items and total entity count.
        """
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 500), 1)
        offset = (safe_page - 1) * safe_page_size

        items = await self.list(offset=offset, limit=safe_page_size)
        total = await self.count()
        return items, total

    async def update(self, instance: ModelT, values: dict[str, Any]) -> ModelT:
        """Update a model instance with provided values."""
        for field_name, value in values.items():
            if hasattr(instance, field_name):
                setattr(instance, field_name, value)

        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def delete(self, instance: ModelT) -> None:
        """Delete a model instance."""
        await self.session.delete(instance)
        await self.session.flush()
