from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlmodel import Field


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


class UUIDPrimaryKeyMixin:
    """Mixin that provides a UUID primary key."""

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)


class CreatedAtMixin:
    """Mixin that records when a row was created."""

    created_at: datetime = Field(default_factory=utc_now, nullable=False)


class UpdatedAtMixin:
    """Mixin that records when a row was last updated."""

    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class SoftDeleteMixin:
    """Mixin that supports soft deletion."""

    deleted_at: datetime | None = Field(default=None, nullable=True, index=True)

    @property
    def is_deleted(self) -> bool:
        """Return whether the row has been soft deleted."""
        return self.deleted_at is not None
