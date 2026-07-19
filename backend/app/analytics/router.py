"""Analytics API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.analytics.dependencies import get_analytics_service
from app.analytics.schemas import (
    AgentAnalytics,
    ConversationAnalytics,
    CustomerAnalytics,
    DashboardAnalytics,
    TicketAnalytics,
)
from app.analytics.service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get(
    "/dashboard",
    response_model=DashboardAnalytics,
    summary="Get dashboard analytics",
    description="Return high-level operational counts and timing metrics.",
)
async def get_dashboard_analytics(
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> DashboardAnalytics:
    """Return dashboard analytics."""
    return await service.get_dashboard()


@router.get(
    "/tickets",
    response_model=TicketAnalytics,
    summary="Get ticket analytics",
    description="Return ticket distributions and creation trends.",
)
async def get_ticket_analytics(
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> TicketAnalytics:
    """Return ticket analytics."""
    return await service.get_ticket_analytics()


@router.get(
    "/customers",
    response_model=CustomerAnalytics,
    summary="Get customer analytics",
    description="Return customer lifecycle counts.",
)
async def get_customer_analytics(
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> CustomerAnalytics:
    """Return customer analytics."""
    return await service.get_customer_analytics()


@router.get(
    "/agents",
    response_model=AgentAnalytics,
    summary="Get agent analytics",
    description="Return agent availability and workload metrics.",
)
async def get_agent_analytics(
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> AgentAnalytics:
    """Return agent analytics."""
    return await service.get_agent_analytics()


@router.get(
    "/conversations",
    response_model=ConversationAnalytics,
    summary="Get conversation analytics",
    description="Return conversation state and message density metrics.",
)
async def get_conversation_analytics(
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> ConversationAnalytics:
    """Return conversation analytics."""
    return await service.get_conversation_analytics()
