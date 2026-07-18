"""Support agent data access layer."""

from collections.abc import Sequence
from typing import Any, cast
from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import select

from app.agents.models import AgentRole, AgentStatus, SupportAgent
from app.agents.schemas import AgentCreate, AgentUpdate


class AgentRepository:
    """Repository for support agent persistence."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        self.session = session

    async def create_agent(self, payload: AgentCreate) -> SupportAgent:
        """Create a support agent."""
        agent = SupportAgent(
            employee_id=payload.employee_id,
            first_name=payload.first_name,
            last_name=payload.last_name,
            email=str(payload.email).lower(),
            phone=payload.phone,
            department=payload.department,
            role=payload.role,
            status=payload.status,
            max_active_tickets=payload.max_active_tickets,
        )
        self.session.add(agent)
        await self.session.flush()
        await self.session.refresh(agent)
        return agent

    async def update_agent(self, agent_id: UUID, payload: AgentUpdate) -> SupportAgent | None:
        """Update a support agent."""
        agent = await self.get_agent(agent_id)
        if not agent:
            return None

        updates = payload.model_dump(exclude_unset=True)
        if "email" in updates and updates["email"] is not None:
            updates["email"] = str(updates["email"]).lower()
        for field_name, value in updates.items():
            setattr(agent, field_name, value)

        self.session.add(agent)
        await self.session.flush()
        await self.session.refresh(agent)
        return agent

    async def delete_agent(self, agent_id: UUID) -> bool:
        """Delete a support agent."""
        agent = await self.get_agent(agent_id)
        if not agent:
            return False
        await self.session.delete(agent)
        await self.session.flush()
        return True

    async def get_agent(self, agent_id: UUID) -> SupportAgent | None:
        """Return an agent by ID."""
        return await self.session.get(SupportAgent, agent_id)

    async def get_agent_by_employee_id(self, employee_id: str) -> SupportAgent | None:
        """Return an agent by employee ID."""
        employee_id_column = cast(ColumnElement[str], SupportAgent.employee_id)
        statement = select(SupportAgent).where(employee_id_column == employee_id)
        result = await self.session.execute(statement)
        return result.scalars().first()

    async def get_agent_by_email(self, email: str) -> SupportAgent | None:
        """Return an agent by email."""
        email_column = cast(ColumnElement[str], SupportAgent.email)
        statement = select(SupportAgent).where(email_column == email.lower())
        result = await self.session.execute(statement)
        return result.scalars().first()

    async def get_agent_by_phone(self, phone: str) -> SupportAgent | None:
        """Return an agent by phone."""
        phone_column = cast(ColumnElement[str], SupportAgent.phone)
        statement = select(SupportAgent).where(phone_column == phone)
        result = await self.session.execute(statement)
        return result.scalars().first()

    async def list_agents(
        self,
        *,
        page: int,
        page_size: int,
        role: AgentRole | None = None,
        status: AgentStatus | None = None,
        department: str | None = None,
    ) -> tuple[Sequence[SupportAgent], int]:
        """Return filtered and paginated agents."""
        filters: list[ColumnElement[bool]] = []
        if role:
            filters.append(cast(ColumnElement[bool], SupportAgent.role == role))
        if status:
            filters.append(cast(ColumnElement[bool], SupportAgent.status == status))
        if department:
            department_column = cast(ColumnElement[str], SupportAgent.department)
            filters.append(department_column.ilike(f"%{department}%"))

        return await self._paginate(filters=filters, page=page, page_size=page_size)

    async def search_agents(
        self,
        *,
        employee_id: str | None = None,
        name: str | None = None,
        email: str | None = None,
        page: int,
        page_size: int,
    ) -> tuple[Sequence[SupportAgent], int]:
        """Search agents by employee ID, name, or email."""
        filters: list[ColumnElement[bool]] = []
        if employee_id:
            employee_id_column = cast(ColumnElement[str], SupportAgent.employee_id)
            filters.append(employee_id_column.ilike(f"%{employee_id}%"))
        if name:
            first_name_column = cast(ColumnElement[str], SupportAgent.first_name)
            last_name_column = cast(ColumnElement[str], SupportAgent.last_name)
            filters.append(
                or_(
                    first_name_column.ilike(f"%{name}%"),
                    last_name_column.ilike(f"%{name}%"),
                )
            )
        if email:
            email_column = cast(ColumnElement[str], SupportAgent.email)
            filters.append(email_column.ilike(f"%{email}%"))

        if not filters:
            return [], 0

        return await self._paginate(filters=filters, page=page, page_size=page_size)

    async def _paginate(
        self,
        *,
        filters: list[ColumnElement[bool]],
        page: int,
        page_size: int,
    ) -> tuple[Sequence[SupportAgent], int]:
        """Apply pagination and return agents plus total count."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size

        statement = select(SupportAgent)
        count_statement = select(func.count()).select_from(SupportAgent)
        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        created_at_column = cast(ColumnElement[Any], SupportAgent.created_at)
        statement = (
            statement.order_by(created_at_column.desc())
            .offset(offset)
            .limit(safe_page_size)
        )

        result = await self.session.execute(statement)
        total_result = await self.session.execute(count_statement)
        return result.scalars().all(), int(total_result.scalar_one())
