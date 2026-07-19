"""Unified search dependencies."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.search.service import SearchService


def get_search_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SearchService:
    """Provide the unified search service."""
    return SearchService(session)
