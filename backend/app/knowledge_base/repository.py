"""Knowledge base repository."""

from collections.abc import Sequence
from typing import Any, cast
from uuid import UUID

from sqlalchemy import String, func, or_
from sqlalchemy import cast as sa_cast
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import select

from app.knowledge_base.models import ArticleStatus, KnowledgeArticle
from app.knowledge_base.schemas import ArticleCreate, ArticleUpdate


class KnowledgeArticleRepository:
    """Repository for knowledge-base article persistence."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        self.session = session

    async def create_article(self, payload: ArticleCreate, summary: str) -> KnowledgeArticle:
        """Create a knowledge article."""
        article = KnowledgeArticle(
            title=payload.title,
            content=payload.content,
            summary=summary,
            category=payload.category,
            tags=payload.tags,
            status=payload.status,
            author_id=payload.author_id,
        )
        self.session.add(article)
        await self.session.flush()
        await self.session.refresh(article)
        return article

    async def update_article(
        self,
        article: KnowledgeArticle,
        payload: ArticleUpdate,
        *,
        summary: str | None = None,
    ) -> KnowledgeArticle:
        """Update an existing knowledge article."""
        updates = payload.model_dump(exclude_unset=True)
        if summary is not None:
            updates["summary"] = summary

        for field_name, value in updates.items():
            setattr(article, field_name, value)

        self.session.add(article)
        await self.session.flush()
        await self.session.refresh(article)
        return article

    async def delete_article(self, article: KnowledgeArticle) -> None:
        """Delete an article."""
        await self.session.delete(article)
        await self.session.flush()

    async def get_article(self, article_id: UUID) -> KnowledgeArticle | None:
        """Return an article by ID."""
        return await self.session.get(KnowledgeArticle, article_id)

    async def get_article_by_title(
        self,
        title: str,
        *,
        exclude_id: UUID | None = None,
    ) -> KnowledgeArticle | None:
        """Return an article by normalized title."""
        title_column = cast(ColumnElement[str], KnowledgeArticle.title)
        statement = select(KnowledgeArticle).where(func.lower(title_column) == title.lower())
        if exclude_id:
            statement = statement.where(KnowledgeArticle.id != exclude_id)

        result = await self.session.execute(statement)
        return result.scalars().first()

    async def list_articles(
        self,
        *,
        page: int,
        page_size: int,
        status: ArticleStatus | None = None,
        category: str | None = None,
        author_id: UUID | None = None,
        tags: list[str] | None = None,
    ) -> tuple[Sequence[KnowledgeArticle], int]:
        """Return filtered and paginated articles."""
        filters = self._build_filters(
            status=status,
            category=category,
            author_id=author_id,
            tags=tags,
        )
        return await self._paginate(filters=filters, page=page, page_size=page_size)

    async def search_articles(
        self,
        *,
        query: str,
        page: int,
        page_size: int,
        status: ArticleStatus | None = None,
        category: str | None = None,
        author_id: UUID | None = None,
        tags: list[str] | None = None,
    ) -> tuple[Sequence[KnowledgeArticle], int]:
        """Search articles by title, content, and tags.

        This keyword search is intentionally isolated so a future Qdrant-backed
        semantic adapter can be introduced without changing the API service.
        """
        filters = self._build_filters(
            status=status,
            category=category,
            author_id=author_id,
            tags=tags,
        )

        title_column = cast(ColumnElement[str], KnowledgeArticle.title)
        content_column = cast(ColumnElement[str], KnowledgeArticle.content)
        tags_column = sa_cast(KnowledgeArticle.tags, String)
        search_pattern = f"%{query}%"
        filters.append(
            or_(
                title_column.ilike(search_pattern),
                content_column.ilike(search_pattern),
                tags_column.ilike(search_pattern),
            )
        )

        return await self._paginate(filters=filters, page=page, page_size=page_size)

    async def _paginate(
        self,
        *,
        filters: list[ColumnElement[bool]],
        page: int,
        page_size: int,
    ) -> tuple[Sequence[KnowledgeArticle], int]:
        """Apply pagination and return articles plus total count."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size

        statement = select(KnowledgeArticle)
        count_statement = select(func.count()).select_from(KnowledgeArticle)
        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        updated_at_column = cast(ColumnElement[Any], KnowledgeArticle.updated_at)
        statement = (
            statement.order_by(updated_at_column.desc())
            .offset(offset)
            .limit(safe_page_size)
        )

        result = await self.session.execute(statement)
        total_result = await self.session.execute(count_statement)
        return result.scalars().all(), int(total_result.scalar_one())

    def _build_filters(
        self,
        *,
        status: ArticleStatus | None,
        category: str | None,
        author_id: UUID | None,
        tags: list[str] | None,
    ) -> list[ColumnElement[bool]]:
        """Build reusable article filters."""
        filters: list[ColumnElement[bool]] = []
        if status:
            filters.append(cast(ColumnElement[bool], KnowledgeArticle.status == status))
        if category:
            category_column = cast(ColumnElement[str], KnowledgeArticle.category)
            filters.append(category_column == category)
        if author_id:
            filters.append(cast(ColumnElement[bool], KnowledgeArticle.author_id == author_id))
        if tags:
            tags_column = sa_cast(KnowledgeArticle.tags, String)
            for tag in tags:
                filters.append(tags_column.ilike(f"%{tag.lower()}%"))
        return filters
