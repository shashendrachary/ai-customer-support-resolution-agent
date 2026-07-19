"""Analytics query service."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any, cast

from sqlalchemy import extract, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import select

from app.agents.models import AgentStatus, SupportAgent
from app.analytics.schemas import (
    AgentAnalytics,
    AgentTicketCount,
    ConversationAnalytics,
    CustomerAnalytics,
    DashboardAnalytics,
    PeriodCount,
    TicketAnalytics,
)
from app.conversations.models import Conversation, ConversationStatus
from app.customers.models import Customer, CustomerStatus
from app.domain.models import KnowledgeArticle, Message, SenderType
from app.notifications.models import Notification, NotificationStatus
from app.tickets.models import SupportTicket, TicketStatus


class AnalyticsService:
    """Read-only analytics service built from existing platform data."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize service dependencies."""
        self.session = session

    async def get_dashboard(self) -> DashboardAnalytics:
        """Return high-level operational dashboard metrics."""
        return DashboardAnalytics(
            total_customers=await self._count(Customer),
            total_agents=await self._count(SupportAgent),
            total_tickets=await self._count(SupportTicket),
            open_tickets=await self._count(
                SupportTicket,
                [cast(ColumnElement[bool], SupportTicket.status == TicketStatus.OPEN)],
            ),
            closed_tickets=await self._count(
                SupportTicket,
                [cast(ColumnElement[bool], SupportTicket.status == TicketStatus.CLOSED)],
            ),
            resolved_tickets=await self._count(
                SupportTicket,
                [cast(ColumnElement[bool], SupportTicket.status == TicketStatus.RESOLVED)],
            ),
            average_resolution_time_seconds=await self._average_resolution_time_seconds(),
            average_first_response_time_seconds=await self._average_first_response_time_seconds(),
            knowledge_articles=await self._count(KnowledgeArticle),
            active_conversations=await self._count(
                Conversation,
                [cast(ColumnElement[bool], Conversation.status == ConversationStatus.OPEN)],
            ),
            unread_notifications=await self._count(
                Notification,
                [cast(ColumnElement[bool], Notification.status == NotificationStatus.UNREAD)],
            ),
        )

    async def get_ticket_analytics(self) -> TicketAnalytics:
        """Return ticket distribution and creation trend metrics."""
        return TicketAnalytics(
            tickets_by_status=await self._group_count(SupportTicket.status, SupportTicket),
            tickets_by_priority=await self._group_count(SupportTicket.priority, SupportTicket),
            tickets_by_category=await self._group_count(SupportTicket.category, SupportTicket),
            daily_ticket_creation=await self._daily_ticket_creation(),
            monthly_ticket_creation=await self._monthly_ticket_creation(),
        )

    async def get_customer_analytics(self) -> CustomerAnalytics:
        """Return customer lifecycle metrics."""
        return CustomerAnalytics(
            new_customers=await self._count(Customer),
            active_customers=await self._count(
                Customer,
                [cast(ColumnElement[bool], Customer.status == CustomerStatus.ACTIVE)],
            ),
            blocked_customers=await self._count(
                Customer,
                [cast(ColumnElement[bool], Customer.status == CustomerStatus.BLOCKED)],
            ),
        )

    async def get_agent_analytics(self) -> AgentAnalytics:
        """Return agent availability and workload metrics."""
        total_agents = await self._count(SupportAgent)
        assigned_ticket_count = await self._count(
            SupportTicket,
            [
                cast(
                    ColumnElement[bool],
                    cast(ColumnElement[Any], SupportTicket.assigned_agent_id).is_not(None),
                )
            ],
        )
        return AgentAnalytics(
            available_agents=await self._count(
                SupportAgent,
                [cast(ColumnElement[bool], SupportAgent.status == AgentStatus.AVAILABLE)],
            ),
            busy_agents=await self._count(
                SupportAgent,
                [cast(ColumnElement[bool], SupportAgent.status == AgentStatus.BUSY)],
            ),
            tickets_per_agent=await self._tickets_per_agent(),
            average_workload=round(assigned_ticket_count / total_agents, 2)
            if total_agents
            else 0.0,
        )

    async def get_conversation_analytics(self) -> ConversationAnalytics:
        """Return conversation state and message density metrics."""
        total_conversations = await self._count(Conversation)
        total_messages = await self._count(Message)
        return ConversationAnalytics(
            open_conversations=await self._count(
                Conversation,
                [cast(ColumnElement[bool], Conversation.status == ConversationStatus.OPEN)],
            ),
            closed_conversations=await self._count(
                Conversation,
                [cast(ColumnElement[bool], Conversation.status == ConversationStatus.CLOSED)],
            ),
            average_messages=round(total_messages / total_conversations, 2)
            if total_conversations
            else 0.0,
        )

    async def _count(
        self,
        model: Any,
        filters: Sequence[ColumnElement[bool]] | None = None,
    ) -> int:
        """Return row count for a model with optional filters."""
        statement = select(func.count()).select_from(model)
        if filters:
            statement = statement.where(*filters)
        result = await self.session.execute(statement)
        return int(result.scalar_one())

    async def _group_count(self, column: Any, model: Any) -> dict[str, int]:
        """Return counts grouped by a model column."""
        statement = select(column, func.count()).select_from(model).group_by(column)
        result = await self.session.execute(statement)
        grouped: dict[str, int] = {}
        for key, count in result.all():
            grouped[str(getattr(key, "value", key))] = int(count)
        return grouped

    async def _daily_ticket_creation(self) -> list[PeriodCount]:
        """Return ticket creation counts grouped by calendar day."""
        day_column = func.date(SupportTicket.created_at)
        statement = (
            select(day_column, func.count())
            .select_from(SupportTicket)
            .group_by(day_column)
            .order_by(day_column.asc())
        )
        result = await self.session.execute(statement)
        return [PeriodCount(period=str(day), count=int(count)) for day, count in result.all()]

    async def _monthly_ticket_creation(self) -> list[PeriodCount]:
        """Return ticket creation counts grouped by calendar month."""
        created_at_column = cast(ColumnElement[Any], SupportTicket.created_at)
        year_column = extract("year", created_at_column)
        month_column = extract("month", created_at_column)
        statement = (
            select(year_column, month_column, func.count())
            .select_from(SupportTicket)
            .group_by(year_column, month_column)
            .order_by(year_column.asc(), month_column.asc())
        )
        result = await self.session.execute(statement)
        return [
            PeriodCount(period=f"{int(year):04d}-{int(month):02d}", count=int(count))
            for year, month, count in result.all()
        ]

    async def _average_resolution_time_seconds(self) -> float | None:
        """Return average time from ticket creation to resolution in seconds."""
        statement = select(SupportTicket.created_at, SupportTicket.resolved_at).where(
            cast(ColumnElement[Any], SupportTicket.resolved_at).is_not(None)
        )
        result = await self.session.execute(statement)
        durations = [
            self._duration_seconds(created_at, resolved_at)
            for created_at, resolved_at in result.all()
            if resolved_at is not None
        ]
        return round(sum(durations) / len(durations), 2) if durations else None

    async def _average_first_response_time_seconds(self) -> float | None:
        """Return average time from conversation start to first agent or AI response."""
        first_response = (
            select(
                cast(ColumnElement[Any], Message.conversation_id).label("conversation_id"),
                func.min(Message.created_at).label("first_response_at"),
            )
            .where(
                cast(ColumnElement[Any], Message.sender_type).in_(
                    [SenderType.AGENT, SenderType.AI]
                )
            )
            .group_by(cast(ColumnElement[Any], Message.conversation_id))
            .subquery()
        )
        statement = select(Conversation.started_at, first_response.c.first_response_at).join(
            first_response,
            cast(ColumnElement[bool], Conversation.id == first_response.c.conversation_id),
        )
        result = await self.session.execute(statement)
        durations = [
            self._duration_seconds(started_at, first_response_at)
            for started_at, first_response_at in result.all()
            if first_response_at is not None
        ]
        return round(sum(durations) / len(durations), 2) if durations else None

    async def _tickets_per_agent(self) -> list[AgentTicketCount]:
        """Return assigned ticket counts for each support agent."""
        statement = (
            select(
                SupportAgent,
                func.count(cast(ColumnElement[Any], SupportTicket.id)),
            )
            .outerjoin(
                SupportTicket,
                cast(ColumnElement[bool], SupportTicket.assigned_agent_id == SupportAgent.id),
            )
            .group_by(
                cast(ColumnElement[Any], SupportAgent.id),
            )
            .order_by(cast(ColumnElement[Any], SupportAgent.created_at).desc())
        )
        result = await self.session.execute(statement)
        return [
            AgentTicketCount(
                agent_id=agent.id,
                employee_id=agent.employee_id,
                name=f"{agent.first_name} {agent.last_name}".strip(),
                ticket_count=int(ticket_count),
            )
            for agent, ticket_count in result.all()
        ]

    def _duration_seconds(self, start: datetime, end: datetime) -> float:
        """Return positive elapsed seconds between two timestamps."""
        return max((end - start).total_seconds(), 0.0)
