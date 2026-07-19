"""Analytics dependencies."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.service import AnalyticsService
from app.db.session import get_session


def get_analytics_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AnalyticsService:
    """Provide the analytics service."""
    return AnalyticsService(session)
