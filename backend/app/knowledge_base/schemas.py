"""Knowledge base request and response schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.knowledge_base.models import ArticleStatus


class ArticleCreate(BaseModel):
    """Article creation payload."""

    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    summary: str | None = None
    category: str = Field(default="general", min_length=1, max_length=120)
    tags: list[str] = Field(default_factory=list)
    status: ArticleStatus = ArticleStatus.DRAFT
    author_id: UUID | None = None

    @field_validator("title", "content", "category")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Strip whitespace and reject blank strings."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Value must not be blank.")
        return stripped

    @field_validator("summary")
    @classmethod
    def strip_optional_summary(cls, value: str | None) -> str | None:
        """Normalize optional summary text."""
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, value: list[str]) -> list[str]:
        """Normalize tags for consistent filtering and later vector metadata."""
        normalized = []
        seen = set()
        for tag in value:
            cleaned = tag.strip().lower()
            if cleaned and cleaned not in seen:
                normalized.append(cleaned)
                seen.add(cleaned)
        return normalized


class ArticleUpdate(BaseModel):
    """Article update payload."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None, min_length=1)
    summary: str | None = None
    category: str | None = Field(default=None, min_length=1, max_length=120)
    tags: list[str] | None = None
    status: ArticleStatus | None = None
    author_id: UUID | None = None

    @field_validator("title", "content", "category")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        """Strip optional text and reject blank strings."""
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Value must not be blank.")
        return stripped

    @field_validator("summary")
    @classmethod
    def strip_optional_summary(cls, value: str | None) -> str | None:
        """Normalize optional summary text."""
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("tags")
    @classmethod
    def normalize_optional_tags(cls, value: list[str] | None) -> list[str] | None:
        """Normalize optional tags."""
        if value is None:
            return None
        return ArticleCreate.normalize_tags(value)


class ArticleRead(BaseModel):
    """Article response payload."""

    id: UUID
    title: str
    content: str
    summary: str
    category: str
    tags: list[str]
    status: ArticleStatus
    author_id: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ArticleListResponse(BaseModel):
    """Paginated article response."""

    items: list[ArticleRead]
    total: int
    page: int
    page_size: int


class ArticleSearchResponse(ArticleListResponse):
    """Paginated article search response."""
