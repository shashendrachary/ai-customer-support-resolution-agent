"""Ticket workflow module unit tests."""

from collections.abc import AsyncIterator
from uuid import UUID

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.agents.models import AgentRole, AgentStatus, SupportAgent
from app.customers.models import Customer
from app.db.database import dispose_database
from app.db.session import create_session_factory, get_session
from app.domain.models import SupportTicket
from app.main import create_app
from app.tickets.models import TicketPriority, TicketStatus
from app.tickets.repository import TicketRepository
from app.tickets.schemas import TicketPriorityUpdate, TicketStatusUpdate
from app.tickets.service import (
    InvalidTicketTransitionError,
    TicketAgentNotFoundError,
    TicketCustomerNotFoundError,
    TicketService,
)
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


@pytest_asyncio.fixture()
async def ticket_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated database for ticket workflow tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest_asyncio.fixture()
async def seeded_ticket_ids(ticket_engine: AsyncEngine) -> dict[str, str]:
    """Seed a customer, agent, and support ticket."""
    session_factory = create_session_factory(ticket_engine)
    async with session_factory() as session:
        customer = Customer(
            customer_number="CUS-2026-000001",
            first_name="Ticket",
            last_name="Customer",
            email="ticket-customer@example.com",
        )
        agent = SupportAgent(
            employee_id="EMP-TICKET",
            first_name="Ticket",
            last_name="Agent",
            email="ticket-agent@example.com",
            department="Support",
            role=AgentRole.AGENT,
            status=AgentStatus.AVAILABLE,
        )
        session.add(customer)
        session.add(agent)
        await session.flush()

        ticket = SupportTicket(
            ticket_number="TCK-WORKFLOW-001",
            title="Workflow ticket",
            description="Ticket for workflow testing.",
            customer_id=customer.id,
        )
        session.add(ticket)
        await session.commit()

        return {
            "agent_id": str(agent.id),
            "customer_id": str(customer.id),
            "ticket_id": str(ticket.id),
        }


@pytest_asyncio.fixture()
async def client(ticket_engine: AsyncEngine) -> AsyncIterator[TestClient]:
    """Create a test client with an isolated database dependency."""
    session_factory = async_sessionmaker(ticket_engine, expire_on_commit=False)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app = create_app(make_sqlite_settings())
    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


class TestTicketRepository:
    """Tests for TicketRepository."""

    @pytest.mark.asyncio()
    async def test_assign_unassign_priority_and_lists(
        self,
        ticket_engine: AsyncEngine,
        seeded_ticket_ids: dict[str, str],
    ) -> None:
        """Repository should persist ticket workflow updates."""
        session_factory = create_session_factory(ticket_engine)
        async with session_factory() as session:
            repository = TicketRepository(session)
            ticket = await repository.get_ticket(UUID(seeded_ticket_ids["ticket_id"]))
            assert ticket is not None

            assigned = await repository.assign_ticket(ticket, UUID(seeded_ticket_ids["agent_id"]))
            assert assigned.status == TicketStatus.ASSIGNED

            priority_changed = await repository.change_priority(
                assigned,
                TicketPriority.CRITICAL,
            )
            agent_tickets, agent_total = await repository.list_by_agent(
                UUID(seeded_ticket_ids["agent_id"]),
                page=1,
                page_size=10,
            )
            customer_tickets, customer_total = await repository.list_by_customer(
                UUID(seeded_ticket_ids["customer_id"]),
                page=1,
                page_size=10,
            )
            unassigned = await repository.unassign_ticket(priority_changed)

            assert priority_changed.priority == TicketPriority.CRITICAL
            assert agent_total == 1
            assert customer_total == 1
            assert len(agent_tickets) == 1
            assert len(customer_tickets) == 1
            assert unassigned.assigned_agent_id is None
            assert unassigned.status == TicketStatus.OPEN


class TestTicketService:
    """Tests for TicketService."""

    @pytest.mark.asyncio()
    async def test_assign_ticket_validates_agent(
        self,
        ticket_engine: AsyncEngine,
        seeded_ticket_ids: dict[str, str],
    ) -> None:
        """Service should reject assignment to missing agents."""
        session_factory = create_session_factory(ticket_engine)
        async with session_factory() as session:
            service = TicketService(session)

            with pytest.raises(TicketAgentNotFoundError):
                await service.assign_ticket(UUID(seeded_ticket_ids["ticket_id"]), UUID(int=0))

    @pytest.mark.asyncio()
    async def test_status_workflow_prevents_closing_unresolved(
        self,
        ticket_engine: AsyncEngine,
        seeded_ticket_ids: dict[str, str],
    ) -> None:
        """Service should require resolution before closing."""
        session_factory = create_session_factory(ticket_engine)
        async with session_factory() as session:
            service = TicketService(session)

            with pytest.raises(InvalidTicketTransitionError):
                await service.change_status(
                    UUID(seeded_ticket_ids["ticket_id"]),
                    TicketStatus.CLOSED,
                )

            resolved = await service.change_status(
                UUID(seeded_ticket_ids["ticket_id"]),
                TicketStatus.IN_PROGRESS,
            )
            resolved = await service.change_status(resolved.id, TicketStatus.RESOLVED)
            closed = await service.change_status(resolved.id, TicketStatus.CLOSED)

            assert resolved.resolved_at is not None
            assert closed.closed_at is not None
            assert closed.status == TicketStatus.CLOSED

    @pytest.mark.asyncio()
    async def test_list_by_customer_validates_customer(
        self,
        ticket_engine: AsyncEngine,
    ) -> None:
        """Service should reject listing tickets for a missing customer."""
        session_factory = create_session_factory(ticket_engine)
        async with session_factory() as session:
            service = TicketService(session)

            with pytest.raises(TicketCustomerNotFoundError):
                await service.list_tickets_by_customer(UUID(int=0), page=1, page_size=10)


def test_assign_and_unassign_endpoints(
    client: TestClient,
    seeded_ticket_ids: dict[str, str],
) -> None:
    """Assignment endpoints should assign and unassign tickets."""
    assign_response = client.post(
        f"/api/v1/tickets/{seeded_ticket_ids['ticket_id']}/assign",
        json={"agent_id": seeded_ticket_ids["agent_id"]},
    )
    unassign_response = client.post(
        f"/api/v1/tickets/{seeded_ticket_ids['ticket_id']}/unassign"
    )

    assert assign_response.status_code == 200
    assert assign_response.json()["assigned_agent_id"] == seeded_ticket_ids["agent_id"]
    assert assign_response.json()["status"] == "assigned"
    assert unassign_response.status_code == 200
    assert unassign_response.json()["assigned_agent_id"] is None


def test_status_and_priority_endpoints(
    client: TestClient,
    seeded_ticket_ids: dict[str, str],
) -> None:
    """Status and priority endpoints should update ticket workflow fields."""
    priority_response = client.patch(
        f"/api/v1/tickets/{seeded_ticket_ids['ticket_id']}/priority",
        json=TicketPriorityUpdate(priority=TicketPriority.CRITICAL).model_dump(mode="json"),
    )
    invalid_close_response = client.patch(
        f"/api/v1/tickets/{seeded_ticket_ids['ticket_id']}/status",
        json=TicketStatusUpdate(status=TicketStatus.CLOSED).model_dump(mode="json"),
    )
    in_progress_response = client.patch(
        f"/api/v1/tickets/{seeded_ticket_ids['ticket_id']}/status",
        json=TicketStatusUpdate(status=TicketStatus.IN_PROGRESS).model_dump(mode="json"),
    )
    resolved_response = client.patch(
        f"/api/v1/tickets/{seeded_ticket_ids['ticket_id']}/status",
        json=TicketStatusUpdate(status=TicketStatus.RESOLVED).model_dump(mode="json"),
    )
    closed_response = client.patch(
        f"/api/v1/tickets/{seeded_ticket_ids['ticket_id']}/status",
        json=TicketStatusUpdate(status=TicketStatus.CLOSED).model_dump(mode="json"),
    )

    assert priority_response.status_code == 200
    assert priority_response.json()["priority"] == "critical"
    assert invalid_close_response.status_code == 409
    assert in_progress_response.status_code == 200
    assert resolved_response.status_code == 200
    assert resolved_response.json()["resolved_at"] is not None
    assert closed_response.status_code == 200
    assert closed_response.json()["closed_at"] is not None


def test_agent_and_customer_ticket_list_endpoints(
    client: TestClient,
    seeded_ticket_ids: dict[str, str],
) -> None:
    """Agent and customer list endpoints should return paginated tickets."""
    client.post(
        f"/api/v1/tickets/{seeded_ticket_ids['ticket_id']}/assign",
        json={"agent_id": seeded_ticket_ids["agent_id"]},
    )

    agent_response = client.get(f"/api/v1/tickets/agent/{seeded_ticket_ids['agent_id']}")
    customer_response = client.get(
        f"/api/v1/tickets/customer/{seeded_ticket_ids['customer_id']}"
    )

    assert agent_response.status_code == 200
    assert agent_response.json()["total"] == 1
    assert customer_response.status_code == 200
    assert customer_response.json()["total"] == 1
