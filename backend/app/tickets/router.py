"""Ticket workflow API endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.tickets.dependencies import get_ticket_service
from app.tickets.schemas import (
    TicketAssignRequest,
    TicketListResponse,
    TicketPriorityUpdate,
    TicketRead,
    TicketStatusUpdate,
)
from app.tickets.service import (
    InvalidTicketTransitionError,
    TicketAgentNotFoundError,
    TicketCustomerNotFoundError,
    TicketNotFoundError,
    TicketService,
)

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("/{ticket_id}/assign", response_model=TicketRead, summary="Assign ticket")
async def assign_ticket(
    ticket_id: UUID,
    payload: TicketAssignRequest,
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketRead:
    """Assign a ticket to a support agent."""
    try:
        ticket = await service.assign_ticket(ticket_id, payload.agent_id)
        return TicketRead.model_validate(ticket)
    except (TicketNotFoundError, TicketAgentNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{ticket_id}/unassign", response_model=TicketRead, summary="Unassign ticket")
async def unassign_ticket(
    ticket_id: UUID,
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketRead:
    """Remove a ticket's support agent assignment."""
    try:
        ticket = await service.unassign_ticket(ticket_id)
        return TicketRead.model_validate(ticket)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/{ticket_id}/status", response_model=TicketRead, summary="Change ticket status")
async def change_ticket_status(
    ticket_id: UUID,
    payload: TicketStatusUpdate,
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketRead:
    """Change a ticket's workflow status."""
    try:
        ticket = await service.change_status(ticket_id, payload.status)
        return TicketRead.model_validate(ticket)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidTicketTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.patch("/{ticket_id}/priority", response_model=TicketRead, summary="Change ticket priority")
async def change_ticket_priority(
    ticket_id: UUID,
    payload: TicketPriorityUpdate,
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketRead:
    """Change a ticket's priority."""
    try:
        ticket = await service.change_priority(ticket_id, payload.priority)
        return TicketRead.model_validate(ticket)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/agent/{agent_id}", response_model=TicketListResponse, summary="List agent tickets")
async def list_agent_tickets(
    agent_id: UUID,
    service: Annotated[TicketService, Depends(get_ticket_service)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> TicketListResponse:
    """List tickets assigned to a support agent."""
    try:
        tickets, total = await service.list_tickets_by_agent(
            agent_id,
            page=page,
            page_size=page_size,
        )
    except TicketAgentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return TicketListResponse(
        items=[TicketRead.model_validate(ticket) for ticket in tickets],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/customer/{customer_id}",
    response_model=TicketListResponse,
    summary="List customer tickets",
)
async def list_customer_tickets(
    customer_id: UUID,
    service: Annotated[TicketService, Depends(get_ticket_service)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> TicketListResponse:
    """List tickets for a customer."""
    try:
        tickets, total = await service.list_tickets_by_customer(
            customer_id,
            page=page,
            page_size=page_size,
        )
    except TicketCustomerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return TicketListResponse(
        items=[TicketRead.model_validate(ticket) for ticket in tickets],
        total=total,
        page=page,
        page_size=page_size,
    )
