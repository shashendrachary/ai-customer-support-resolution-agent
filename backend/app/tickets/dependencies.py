"""Ticket workflow dependency injection."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.tickets.service import TicketService


def get_ticket_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TicketService:
    """Provide the ticket workflow service."""
    return TicketService(session)
