"""Knowledge base service layer."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge_base.models import ArticleStatus, KnowledgeArticle
from app.knowledge_base.repository import KnowledgeArticleRepository
from app.knowledge_base.schemas import ArticleCreate, ArticleUpdate


class ArticleNotFoundError(Exception):
    """Raised when an article does not exist."""


class DuplicateArticleTitleError(Exception):
    """Raised when an article title is already in use."""


class InvalidArticleStatusTransitionError(Exception):
    """Raised when an article status transition is invalid."""


class KnowledgeArticleService:
    """Application service for knowledge-base articles."""

    _allowed_status_transitions = {
        ArticleStatus.DRAFT: {ArticleStatus.DRAFT, ArticleStatus.PUBLISHED, ArticleStatus.ARCHIVED},
        ArticleStatus.PUBLISHED: {ArticleStatus.PUBLISHED, ArticleStatus.ARCHIVED},
        ArticleStatus.ARCHIVED: {ArticleStatus.ARCHIVED, ArticleStatus.DRAFT},
    }

    def __init__(self, session: AsyncSession) -> None:
        """Initialize service dependencies."""
        self.session = session
        self.repository = KnowledgeArticleRepository(session)

    async def create_article(self, payload: ArticleCreate) -> KnowledgeArticle:
        """Create a validated article."""
        await self._validate_unique_title(payload.title)
        summary = payload.summary or self._generate_summary(payload.content)
        article = await self.repository.create_article(payload, summary=summary)
        await self.session.commit()
        await self.session.refresh(article)
        return article

    async def update_article(self, article_id: UUID, payload: ArticleUpdate) -> KnowledgeArticle:
        """Update a validated article."""
        article = await self.get_article(article_id)

        if payload.title is not None:
            await self._validate_unique_title(payload.title, exclude_id=article.id)
        if payload.status is not None:
            self._validate_status_transition(article.status, payload.status)

        summary = None
        if "summary" in payload.model_fields_set and not payload.summary:
            summary = self._generate_summary(payload.content or article.content)

        article = await self.repository.update_article(article, payload, summary=summary)
        await self.session.commit()
        await self.session.refresh(article)
        return article

    async def delete_article(self, article_id: UUID) -> None:
        """Delete an article."""
        article = await self.get_article(article_id)
        await self.repository.delete_article(article)
        await self.session.commit()

    async def get_article(self, article_id: UUID) -> KnowledgeArticle:
        """Return an article or raise not found."""
        article = await self.repository.get_article(article_id)
        if not article:
            raise ArticleNotFoundError("Article not found.")
        return article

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
        return await self.repository.list_articles(
            page=page,
            page_size=page_size,
            status=status,
            category=category,
            author_id=author_id,
            tags=self._normalize_tags(tags),
        )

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
        """Run keyword search across article text fields."""
        return await self.repository.search_articles(
            query=query.strip(),
            page=page,
            page_size=page_size,
            status=status,
            category=category,
            author_id=author_id,
            tags=self._normalize_tags(tags),
        )

    async def _validate_unique_title(
        self,
        title: str,
        *,
        exclude_id: UUID | None = None,
    ) -> None:
        """Validate article title uniqueness."""
        existing = await self.repository.get_article_by_title(title, exclude_id=exclude_id)
        if existing:
            raise DuplicateArticleTitleError("Article title already exists.")

    def _validate_status_transition(
        self,
        current_status: ArticleStatus,
        next_status: ArticleStatus,
    ) -> None:
        """Validate status transition rules."""
        if next_status not in self._allowed_status_transitions[current_status]:
            raise InvalidArticleStatusTransitionError(
                f"Cannot transition article from {current_status} to {next_status}."
            )

    def _generate_summary(self, content: str) -> str:
        """Generate a deterministic short summary from article content."""
        normalized = " ".join(content.split())
        if len(normalized) <= 240:
            return normalized
        return normalized[:237].rstrip() + "..."

    def _normalize_tags(self, tags: list[str] | None) -> list[str] | None:
        """Normalize optional filter tags."""
        if not tags:
            return None
        normalized = []
        seen = set()
        for tag in tags:
            cleaned = tag.strip().lower()
            if cleaned and cleaned not in seen:
                normalized.append(cleaned)
                seen.add(cleaned)
        return normalized or None
