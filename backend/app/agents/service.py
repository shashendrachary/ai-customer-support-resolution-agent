"""Support agent business logic layer."""

from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.models import AgentRole, AgentStatus, SupportAgent
from app.agents.repository import AgentRepository
from app.agents.schemas import AgentCreate, AgentUpdate


class AgentNotFoundError(Exception):
    """Raised when an agent does not exist."""


class DuplicateEmployeeIdError(Exception):
    """Raised when an employee ID is already in use."""


class DuplicateAgentEmailError(Exception):
    """Raised when an agent email is already in use."""


class DuplicateAgentPhoneError(Exception):
    """Raised when an agent phone is already in use."""


class AgentService:
    """Support agent management service."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize service dependencies."""
        self.session = session
        self.repository = AgentRepository(session)

    async def create_agent(self, payload: AgentCreate) -> SupportAgent:
        """Create an agent after business validation."""
        await self._validate_unique_employee_id(payload.employee_id)
        await self._validate_unique_email(str(payload.email))
        await self._validate_unique_phone(payload.phone)

        agent = await self.repository.create_agent(payload)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise DuplicateEmployeeIdError(
                "Agent employee ID, email, or phone already exists."
            ) from exc

        await self.session.refresh(agent)
        return agent

    async def update_agent(self, agent_id: UUID, payload: AgentUpdate) -> SupportAgent:
        """Update an agent after business validation."""
        agent = await self.get_agent(agent_id)

        if payload.employee_id is not None:
            await self._validate_unique_employee_id(payload.employee_id, exclude_id=agent.id)
        if payload.email is not None:
            await self._validate_unique_email(str(payload.email), exclude_id=agent.id)
        if payload.phone is not None:
            await self._validate_unique_phone(payload.phone, exclude_id=agent.id)

        updated = await self.repository.update_agent(agent_id, payload)
        if not updated:
            raise AgentNotFoundError(f"Agent {agent_id} not found.")

        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise DuplicateEmployeeIdError(
                "Agent employee ID, email, or phone already exists."
            ) from exc

        await self.session.refresh(updated)
        return updated

    async def delete_agent(self, agent_id: UUID) -> None:
        """Delete an agent."""
        await self.get_agent(agent_id)
        deleted = await self.repository.delete_agent(agent_id)
        if not deleted:
            raise AgentNotFoundError(f"Agent {agent_id} not found.")
        await self.session.commit()

    async def get_agent(self, agent_id: UUID) -> SupportAgent:
        """Return an agent or raise not found."""
        agent = await self.repository.get_agent(agent_id)
        if not agent:
            raise AgentNotFoundError(f"Agent {agent_id} not found.")
        return agent

    async def list_agents(
        self,
        *,
        page: int,
        page_size: int,
        role: AgentRole | None = None,
        status: AgentStatus | None = None,
        department: str | None = None,
    ) -> tuple[list[SupportAgent], int]:
        """List agents with optional filters and pagination."""
        agents, total = await self.repository.list_agents(
            page=page,
            page_size=page_size,
            role=role,
            status=status,
            department=department,
        )
        return list(agents), total

    async def search_agents(
        self,
        *,
        employee_id: str | None = None,
        name: str | None = None,
        email: str | None = None,
        page: int,
        page_size: int,
    ) -> tuple[list[SupportAgent], int]:
        """Search agents by employee ID, name, or email."""
        agents, total = await self.repository.search_agents(
            employee_id=employee_id,
            name=name,
            email=email,
            page=page,
            page_size=page_size,
        )
        return list(agents), total

    async def _validate_unique_employee_id(
        self,
        employee_id: str,
        *,
        exclude_id: UUID | None = None,
    ) -> None:
        """Validate employee ID uniqueness."""
        existing = await self.repository.get_agent_by_employee_id(employee_id)
        if existing and existing.id != exclude_id:
            raise DuplicateEmployeeIdError(f"Employee ID {employee_id} is already in use.")

    async def _validate_unique_email(
        self,
        email: str,
        *,
        exclude_id: UUID | None = None,
    ) -> None:
        """Validate email uniqueness."""
        existing = await self.repository.get_agent_by_email(email)
        if existing and existing.id != exclude_id:
            raise DuplicateAgentEmailError(f"Email {email} is already in use.")

    async def _validate_unique_phone(
        self,
        phone: str | None,
        *,
        exclude_id: UUID | None = None,
    ) -> None:
        """Validate phone uniqueness when supplied."""
        if phone is None:
            return
        existing = await self.repository.get_agent_by_phone(phone)
        if existing and existing.id != exclude_id:
            raise DuplicateAgentPhoneError(f"Phone {phone} is already in use.")
