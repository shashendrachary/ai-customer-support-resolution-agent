"""Support agent API endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.agents.dependencies import get_agent_service
from app.agents.models import AgentRole, AgentStatus
from app.agents.schemas import AgentCreate, AgentListResponse, AgentRead, AgentUpdate
from app.agents.service import (
    AgentNotFoundError,
    AgentService,
    DuplicateAgentEmailError,
    DuplicateAgentPhoneError,
    DuplicateEmployeeIdError,
)

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post(
    "",
    response_model=AgentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create support agent",
)
async def create_agent(
    payload: AgentCreate,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentRead:
    """Create a support agent."""
    try:
        agent = await service.create_agent(payload)
        return AgentRead.model_validate(agent)
    except (
        DuplicateEmployeeIdError,
        DuplicateAgentEmailError,
        DuplicateAgentPhoneError,
    ) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("", response_model=AgentListResponse, summary="List support agents")
async def list_agents(
    service: Annotated[AgentService, Depends(get_agent_service)],
    role: AgentRole | None = None,
    status_filter: Annotated[AgentStatus | None, Query(alias="status")] = None,
    department: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> AgentListResponse:
    """List agents with optional filters and pagination."""
    agents, total = await service.list_agents(
        page=page,
        page_size=page_size,
        role=role,
        status=status_filter,
        department=department,
    )
    return AgentListResponse(
        items=[AgentRead.model_validate(agent) for agent in agents],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/search", response_model=AgentListResponse, summary="Search support agents")
async def search_agents(
    service: Annotated[AgentService, Depends(get_agent_service)],
    employee_id: str | None = None,
    name: str | None = None,
    email: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> AgentListResponse:
    """Search agents by employee ID, name, or email."""
    agents, total = await service.search_agents(
        employee_id=employee_id,
        name=name,
        email=email,
        page=page,
        page_size=page_size,
    )
    return AgentListResponse(
        items=[AgentRead.model_validate(agent) for agent in agents],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{agent_id}", response_model=AgentRead, summary="Get support agent")
async def get_agent(
    agent_id: UUID,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentRead:
    """Get an agent by ID."""
    try:
        agent = await service.get_agent(agent_id)
        return AgentRead.model_validate(agent)
    except AgentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/{agent_id}", response_model=AgentRead, summary="Update support agent")
async def update_agent(
    agent_id: UUID,
    payload: AgentUpdate,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> AgentRead:
    """Update an agent."""
    try:
        agent = await service.update_agent(agent_id, payload)
        return AgentRead.model_validate(agent)
    except AgentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (
        DuplicateEmployeeIdError,
        DuplicateAgentEmailError,
        DuplicateAgentPhoneError,
    ) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete agent")
async def delete_agent(
    agent_id: UUID,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> None:
    """Delete an agent."""
    try:
        await service.delete_agent(agent_id)
    except AgentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
