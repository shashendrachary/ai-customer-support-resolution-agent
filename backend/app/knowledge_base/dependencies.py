"""Knowledge base dependencies."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.knowledge_base.service import KnowledgeArticleService


def get_knowledge_article_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> KnowledgeArticleService:
    """Provide the knowledge article service."""
    return KnowledgeArticleService(session)
