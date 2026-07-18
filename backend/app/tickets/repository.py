"""Ticket workflow data access layer."""

from collections.abc import Sequence
from typing import Any, cast
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import select

from app.tickets.models import SupportTicket, TicketPriority, TicketStatus


class TicketRepository:
    """Repository for ticket workflow persistence."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        self.session = session

    async def get_ticket(self, ticket_id: UUID) -> SupportTicket | None:
        """Return a ticket by ID."""
        return await self.session.get(SupportTicket, ticket_id)

    async def assign_ticket(
        self,
        ticket: SupportTicket,
        agent_id: UUID,
    ) -> SupportTicket:
        """Assign a ticket to an agent."""
        ticket.assigned_agent_id = agent_id
        ticket.status = TicketStatus.ASSIGNED
        self.session.add(ticket)
        await self.session.flush()
        await self.session.refresh(ticket)
        return ticket

    async def unassign_ticket(self, ticket: SupportTicket) -> SupportTicket:
        """Remove the assigned agent from a ticket."""
        ticket.assigned_agent_id = None
        if ticket.status == TicketStatus.ASSIGNED:
            ticket.status = TicketStatus.OPEN
        self.session.add(ticket)
        await self.session.flush()
        await self.session.refresh(ticket)
        return ticket

    async def change_status(
        self,
        ticket: SupportTicket,
        status: TicketStatus,
        *,
        resolved_at: Any = None,
        closed_at: Any = None,
    ) -> SupportTicket:
        """Change ticket status."""
        ticket.status = status
        if resolved_at is not None:
            ticket.resolved_at = resolved_at
        if closed_at is not None:
            ticket.closed_at = closed_at
        self.session.add(ticket)
        await self.session.flush()
        await self.session.refresh(ticket)
        return ticket

    async def change_priority(
        self,
        ticket: SupportTicket,
        priority: TicketPriority,
    ) -> SupportTicket:
        """Change ticket priority."""
        ticket.priority = priority
        self.session.add(ticket)
        await self.session.flush()
        await self.session.refresh(ticket)
        return ticket

    async def list_by_agent(
        self,
        agent_id: UUID,
        *,
        page: int,
        page_size: int,
    ) -> tuple[Sequence[SupportTicket], int]:
        """List tickets assigned to an agent."""
        agent_filter = cast(ColumnElement[bool], SupportTicket.assigned_agent_id == agent_id)
        return await self._paginate(filters=[agent_filter], page=page, page_size=page_size)

    async def list_by_customer(
        self,
        customer_id: UUID,
        *,
        page: int,
        page_size: int,
    ) -> tuple[Sequence[SupportTicket], int]:
        """List tickets for a customer."""
        customer_filter = cast(ColumnElement[bool], SupportTicket.customer_id == customer_id)
        return await self._paginate(filters=[customer_filter], page=page, page_size=page_size)

    async def _paginate(
        self,
        *,
        filters: list[ColumnElement[bool]],
        page: int,
        page_size: int,
    ) -> tuple[Sequence[SupportTicket], int]:
        """Apply pagination and return tickets plus total count."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size

        statement = select(SupportTicket)
        count_statement = select(func.count()).select_from(SupportTicket)
        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        updated_at_column = cast(ColumnElement[Any], SupportTicket.updated_at)
        statement = (
            statement.order_by(updated_at_column.desc())
            .offset(offset)
            .limit(safe_page_size)
        )

        result = await self.session.execute(statement)
        total_result = await self.session.execute(count_statement)
        return result.scalars().all(), int(total_result.scalar_one())
