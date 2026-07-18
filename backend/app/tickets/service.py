"""Ticket workflow business logic layer."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.models import SupportAgent
from app.customers.models import Customer
from app.tickets.models import SupportTicket, TicketPriority, TicketStatus
from app.tickets.repository import TicketRepository


class TicketNotFoundError(Exception):
    """Raised when a ticket does not exist."""


class TicketAgentNotFoundError(Exception):
    """Raised when an assigned agent does not exist."""


class TicketCustomerNotFoundError(Exception):
    """Raised when a ticket customer does not exist."""


class InvalidTicketTransitionError(Exception):
    """Raised when a ticket status transition is invalid."""


class TicketService:
    """Ticket assignment and workflow service."""

    _allowed_status_transitions = {
        TicketStatus.OPEN: {TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS, TicketStatus.CLOSED},
        TicketStatus.ASSIGNED: {
            TicketStatus.OPEN,
            TicketStatus.IN_PROGRESS,
            TicketStatus.WAITING_CUSTOMER,
        },
        TicketStatus.IN_PROGRESS: {
            TicketStatus.WAITING_CUSTOMER,
            TicketStatus.RESOLVED,
            TicketStatus.CLOSED,
        },
        TicketStatus.WAITING_CUSTOMER: {TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED},
        TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.IN_PROGRESS},
        TicketStatus.CLOSED: set(),
    }

    def __init__(self, session: AsyncSession) -> None:
        """Initialize service dependencies."""
        self.session = session
        self.repository = TicketRepository(session)

    async def assign_ticket(self, ticket_id: UUID, agent_id: UUID) -> SupportTicket:
        """Assign a ticket to an existing support agent."""
        ticket = await self.get_ticket(ticket_id)
        await self._validate_agent_exists(agent_id)
        updated = await self.repository.assign_ticket(ticket, agent_id)
        await self.session.commit()
        await self.session.refresh(updated)
        return updated

    async def unassign_ticket(self, ticket_id: UUID) -> SupportTicket:
        """Remove a ticket's assigned support agent."""
        ticket = await self.get_ticket(ticket_id)
        updated = await self.repository.unassign_ticket(ticket)
        await self.session.commit()
        await self.session.refresh(updated)
        return updated

    async def change_status(self, ticket_id: UUID, status: TicketStatus) -> SupportTicket:
        """Change ticket status after transition validation."""
        ticket = await self.get_ticket(ticket_id)
        self._validate_status_transition(ticket.status, status)

        now = datetime.now(UTC)
        resolved_at = (
            now if status == TicketStatus.RESOLVED and ticket.resolved_at is None else None
        )
        closed_at = now if status == TicketStatus.CLOSED and ticket.closed_at is None else None

        updated = await self.repository.change_status(
            ticket,
            status,
            resolved_at=resolved_at,
            closed_at=closed_at,
        )
        await self.session.commit()
        await self.session.refresh(updated)
        return updated

    async def change_priority(
        self,
        ticket_id: UUID,
        priority: TicketPriority,
    ) -> SupportTicket:
        """Change ticket priority."""
        ticket = await self.get_ticket(ticket_id)
        updated = await self.repository.change_priority(ticket, priority)
        await self.session.commit()
        await self.session.refresh(updated)
        return updated

    async def list_tickets_by_agent(
        self,
        agent_id: UUID,
        *,
        page: int,
        page_size: int,
    ) -> tuple[list[SupportTicket], int]:
        """List tickets assigned to an existing agent."""
        await self._validate_agent_exists(agent_id)
        tickets, total = await self.repository.list_by_agent(
            agent_id,
            page=page,
            page_size=page_size,
        )
        return list(tickets), total

    async def list_tickets_by_customer(
        self,
        customer_id: UUID,
        *,
        page: int,
        page_size: int,
    ) -> tuple[list[SupportTicket], int]:
        """List tickets for an existing customer."""
        await self._validate_customer_exists(customer_id)
        tickets, total = await self.repository.list_by_customer(
            customer_id,
            page=page,
            page_size=page_size,
        )
        return list(tickets), total

    async def get_ticket(self, ticket_id: UUID) -> SupportTicket:
        """Return a ticket or raise not found."""
        ticket = await self.repository.get_ticket(ticket_id)
        if not ticket:
            raise TicketNotFoundError("Ticket not found.")
        return ticket

    async def _validate_agent_exists(self, agent_id: UUID) -> None:
        agent = await self.session.get(SupportAgent, agent_id)
        if not agent:
            raise TicketAgentNotFoundError("Assigned agent not found.")

    async def _validate_customer_exists(self, customer_id: UUID) -> None:
        customer = await self.session.get(Customer, customer_id)
        if not customer:
            raise TicketCustomerNotFoundError("Customer not found.")

    def _validate_status_transition(
        self,
        current_status: TicketStatus,
        next_status: TicketStatus,
    ) -> None:
        """Validate ticket status transitions."""
        if current_status == next_status:
            return
        if next_status == TicketStatus.CLOSED and current_status != TicketStatus.RESOLVED:
            raise InvalidTicketTransitionError("Only resolved tickets can be closed.")
        if next_status not in self._allowed_status_transitions[current_status]:
            raise InvalidTicketTransitionError(
                f"Cannot transition ticket from {current_status} to {next_status}."
            )
