"""Ticket workflow request and response schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.tickets.models import TicketPriority, TicketStatus


class TicketAssignRequest(BaseModel):
    """Ticket assignment payload."""

    agent_id: UUID


class TicketStatusUpdate(BaseModel):
    """Ticket status update payload."""

    status: TicketStatus


class TicketPriorityUpdate(BaseModel):
    """Ticket priority update payload."""

    priority: TicketPriority


class TicketRead(BaseModel):
    """Ticket workflow response payload."""

    id: UUID
    ticket_number: str
    title: str
    description: str
    priority: TicketPriority
    status: TicketStatus
    category: str
    customer_id: UUID
    assigned_agent_id: UUID | None
    resolved_at: datetime | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketListResponse(BaseModel):
    """Paginated ticket response."""

    items: list[TicketRead]
    total: int
    page: int
    page_size: int
