"""Knowledge base API routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.knowledge_base.dependencies import get_knowledge_article_service
from app.knowledge_base.models import ArticleStatus
from app.knowledge_base.schemas import (
    ArticleCreate,
    ArticleListResponse,
    ArticleRead,
    ArticleSearchResponse,
    ArticleUpdate,
)
from app.knowledge_base.service import (
    ArticleNotFoundError,
    DuplicateArticleTitleError,
    InvalidArticleStatusTransitionError,
    KnowledgeArticleService,
)

router = APIRouter(prefix="/articles", tags=["knowledge-base"])


@router.post(
    "",
    response_model=ArticleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create knowledge article",
)
async def create_article(
    payload: ArticleCreate,
    service: Annotated[KnowledgeArticleService, Depends(get_knowledge_article_service)],
) -> ArticleRead:
    """Create a knowledge-base article."""
    try:
        article = await service.create_article(payload)
        return ArticleRead.model_validate(article)
    except DuplicateArticleTitleError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("", response_model=ArticleListResponse, summary="List knowledge articles")
async def list_articles(
    service: Annotated[KnowledgeArticleService, Depends(get_knowledge_article_service)],
    status_filter: Annotated[ArticleStatus | None, Query(alias="status")] = None,
    category: str | None = None,
    author_id: Annotated[UUID | None, Query(alias="author")] = None,
    tags: Annotated[list[str] | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ArticleListResponse:
    """List articles with filters and pagination."""
    articles, total = await service.list_articles(
        page=page,
        page_size=page_size,
        status=status_filter,
        category=category,
        author_id=author_id,
        tags=tags,
    )
    return ArticleListResponse(
        items=[ArticleRead.model_validate(article) for article in articles],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/search", response_model=ArticleSearchResponse, summary="Search knowledge articles")
async def search_articles(
    service: Annotated[KnowledgeArticleService, Depends(get_knowledge_article_service)],
    q: Annotated[str, Query(min_length=1, description="Keyword query for title/content/tags.")],
    status_filter: Annotated[ArticleStatus | None, Query(alias="status")] = None,
    category: str | None = None,
    author_id: Annotated[UUID | None, Query(alias="author")] = None,
    tags: Annotated[list[str] | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ArticleSearchResponse:
    """Search articles by title, content, and tags."""
    articles, total = await service.search_articles(
        query=q,
        page=page,
        page_size=page_size,
        status=status_filter,
        category=category,
        author_id=author_id,
        tags=tags,
    )
    return ArticleSearchResponse(
        items=[ArticleRead.model_validate(article) for article in articles],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{article_id}", response_model=ArticleRead, summary="Get knowledge article")
async def get_article(
    article_id: UUID,
    service: Annotated[KnowledgeArticleService, Depends(get_knowledge_article_service)],
) -> ArticleRead:
    """Get an article by ID."""
    try:
        article = await service.get_article(article_id)
        return ArticleRead.model_validate(article)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/{article_id}", response_model=ArticleRead, summary="Update knowledge article")
async def update_article(
    article_id: UUID,
    payload: ArticleUpdate,
    service: Annotated[KnowledgeArticleService, Depends(get_knowledge_article_service)],
) -> ArticleRead:
    """Update an article."""
    try:
        article = await service.update_article(article_id, payload)
        return ArticleRead.model_validate(article)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DuplicateArticleTitleError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except InvalidArticleStatusTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.delete("/{article_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete article")
async def delete_article(
    article_id: UUID,
    service: Annotated[KnowledgeArticleService, Depends(get_knowledge_article_service)],
) -> None:
    """Delete an article."""
    try:
        await service.delete_article(article_id)
    except ArticleNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
