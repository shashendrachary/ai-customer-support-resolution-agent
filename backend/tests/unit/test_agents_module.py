"""Support agent module unit tests."""

from collections.abc import AsyncIterator
from typing import Any, cast
from uuid import uuid4

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.agents.models import AgentRole, AgentStatus
from app.agents.repository import AgentRepository
from app.agents.schemas import AgentCreate, AgentUpdate
from app.agents.service import (
    AgentNotFoundError,
    AgentService,
    DuplicateAgentEmailError,
    DuplicateAgentPhoneError,
    DuplicateEmployeeIdError,
)
from app.db.database import dispose_database
from app.db.session import get_session
from app.main import create_app
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


@pytest_asyncio.fixture()
async def agent_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated database for agent API tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest_asyncio.fixture()
async def client(agent_engine: AsyncEngine) -> AsyncIterator[TestClient]:
    """Create a test client with an isolated database dependency."""
    session_factory = async_sessionmaker(agent_engine, expire_on_commit=False)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app = create_app(make_sqlite_settings())
    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def create_agent(client: TestClient, employee_id: str = "EMP-001") -> dict[str, Any]:
    """Create an agent through the API."""
    response = client.post(
        "/api/v1/agents",
        json={
            "employee_id": employee_id,
            "first_name": "Ada",
            "last_name": "Lovelace",
            "email": f"{employee_id.lower()}@example.com",
            "phone": f"+1555{employee_id[-3:]}0000",
            "department": "Support",
            "role": "agent",
            "status": "available",
            "max_active_tickets": 8,
        },
    )
    assert response.status_code == 201
    return cast(dict[str, Any], response.json())


class TestAgentRepository:
    """Tests for AgentRepository."""

    @pytest.mark.asyncio()
    async def test_create_agent(self, session: AsyncSession) -> None:
        """Create should persist agent fields."""
        repository = AgentRepository(session)
        payload = AgentCreate(
            employee_id="EMP-001",
            first_name="Grace",
            last_name="Hopper",
            email="grace@example.com",
            phone="+15555550001",
            department="Support",
            role=AgentRole.SUPERVISOR,
            status=AgentStatus.AVAILABLE,
            max_active_tickets=10,
        )

        agent = await repository.create_agent(payload)

        assert agent.id is not None
        assert agent.employee_id == "EMP-001"
        assert agent.email == "grace@example.com"
        assert agent.role == AgentRole.SUPERVISOR
        assert agent.status == AgentStatus.AVAILABLE

    @pytest.mark.asyncio()
    async def test_unique_lookup_helpers(self, session: AsyncSession) -> None:
        """Repository should retrieve agents by unique fields."""
        repository = AgentRepository(session)
        agent = await repository.create_agent(
            AgentCreate(
                employee_id="EMP-002",
                first_name="Alan",
                last_name="Turing",
                email="alan@example.com",
                phone="+15555550002",
                department="Support",
            )
        )

        assert await repository.get_agent_by_employee_id("EMP-002") == agent
        assert await repository.get_agent_by_email("alan@example.com") == agent
        assert await repository.get_agent_by_phone("+15555550002") == agent

    @pytest.mark.asyncio()
    async def test_get_update_delete_agent(self, session: AsyncSession) -> None:
        """Repository should support read, update, and delete."""
        repository = AgentRepository(session)
        created = await repository.create_agent(
            AgentCreate(
                employee_id="EMP-003",
                first_name="Katherine",
                last_name="Johnson",
                email="katherine@example.com",
                department="Support",
            )
        )

        fetched = await repository.get_agent(created.id)
        updated = await repository.update_agent(
            created.id,
            AgentUpdate(status=AgentStatus.BUSY, max_active_tickets=12),
        )

        assert fetched is not None
        assert updated is not None
        assert updated.status == AgentStatus.BUSY
        assert updated.max_active_tickets == 12
        assert await repository.delete_agent(created.id) is True
        assert await repository.get_agent(created.id) is None

    @pytest.mark.asyncio()
    async def test_list_agents(self, session: AsyncSession) -> None:
        """Repository list should support filters and pagination."""
        repository = AgentRepository(session)
        for index in range(5):
            await repository.create_agent(
                AgentCreate(
                    employee_id=f"EMP-10{index}",
                    first_name=f"Agent{index}",
                    last_name="Test",
                    email=f"agent{index}@example.com",
                    department="Tier 1",
                    role=AgentRole.AGENT,
                    status=AgentStatus.AVAILABLE,
                )
            )

        agents, total = await repository.list_agents(
            page=1,
            page_size=2,
            role=AgentRole.AGENT,
            status=AgentStatus.AVAILABLE,
            department="Tier",
        )

        assert total == 5
        assert len(agents) == 2

    @pytest.mark.asyncio()
    async def test_search_agents(self, session: AsyncSession) -> None:
        """Repository search should match employee ID, name, and email."""
        repository = AgentRepository(session)
        await repository.create_agent(
            AgentCreate(
                employee_id="EMP-SEARCH",
                first_name="Search",
                last_name="Target",
                email="search-agent@example.com",
                department="Support",
            )
        )

        _, employee_total = await repository.search_agents(
            employee_id="SEARCH",
            page=1,
            page_size=10,
        )
        _, name_total = await repository.search_agents(name="Target", page=1, page_size=10)
        _, email_total = await repository.search_agents(
            email="search-agent",
            page=1,
            page_size=10,
        )

        assert employee_total == 1
        assert name_total == 1
        assert email_total == 1


class TestAgentService:
    """Tests for AgentService."""

    @pytest.mark.asyncio()
    async def test_create_agent_success(self, session: AsyncSession) -> None:
        """Service should create an agent after validation."""
        service = AgentService(session)

        agent = await service.create_agent(
            AgentCreate(
                employee_id="EMP-201",
                first_name="Mary",
                last_name="Jackson",
                email="mary@example.com",
                phone="+15555550201",
                department="Support",
            )
        )

        assert agent.employee_id == "EMP-201"
        assert agent.status == AgentStatus.OFFLINE

    @pytest.mark.asyncio()
    async def test_duplicate_employee_id(self, session: AsyncSession) -> None:
        """Service should reject duplicate employee IDs."""
        service = AgentService(session)
        payload = AgentCreate(
            employee_id="EMP-DUP",
            first_name="First",
            last_name="Agent",
            email="first@example.com",
            department="Support",
        )

        await service.create_agent(payload)

        with pytest.raises(DuplicateEmployeeIdError):
            await service.create_agent(
                AgentCreate(
                    employee_id="EMP-DUP",
                    first_name="Second",
                    last_name="Agent",
                    email="second@example.com",
                    department="Support",
                )
            )

    @pytest.mark.asyncio()
    async def test_duplicate_email_and_phone(self, session: AsyncSession) -> None:
        """Service should reject duplicate email and phone values."""
        service = AgentService(session)
        await service.create_agent(
            AgentCreate(
                employee_id="EMP-301",
                first_name="Unique",
                last_name="Agent",
                email="unique@example.com",
                phone="+15555550301",
                department="Support",
            )
        )

        with pytest.raises(DuplicateAgentEmailError):
            await service.create_agent(
                AgentCreate(
                    employee_id="EMP-302",
                    first_name="Email",
                    last_name="Duplicate",
                    email="unique@example.com",
                    department="Support",
                )
            )

        with pytest.raises(DuplicateAgentPhoneError):
            await service.create_agent(
                AgentCreate(
                    employee_id="EMP-303",
                    first_name="Phone",
                    last_name="Duplicate",
                    email="phone-duplicate@example.com",
                    phone="+15555550301",
                    department="Support",
                )
            )

    @pytest.mark.asyncio()
    async def test_get_agent_not_found(self, session: AsyncSession) -> None:
        """Service should raise when an agent is missing."""
        service = AgentService(session)

        with pytest.raises(AgentNotFoundError):
            await service.get_agent(uuid4())


def test_agent_create_endpoint(client: TestClient) -> None:
    """Create endpoint should return an agent."""
    agent = create_agent(client)

    assert agent["employee_id"] == "EMP-001"
    assert agent["role"] == "agent"
    assert agent["status"] == "available"


def test_agent_duplicate_endpoint_validation(client: TestClient) -> None:
    """Create endpoint should reject duplicate unique fields."""
    create_agent(client)
    response = client.post(
        "/api/v1/agents",
        json={
            "employee_id": "EMP-001",
            "first_name": "Duplicate",
            "last_name": "Agent",
            "email": "different@example.com",
            "department": "Support",
        },
    )

    assert response.status_code == 409


def test_agent_list_and_filters(client: TestClient) -> None:
    """List endpoint should support filters and pagination."""
    create_agent(client, employee_id="EMP-011")
    client.post(
        "/api/v1/agents",
        json={
            "employee_id": "EMP-012",
            "first_name": "Busy",
            "last_name": "Agent",
            "email": "busy@example.com",
            "department": "Billing",
            "role": "supervisor",
            "status": "busy",
        },
    )

    response = client.get("/api/v1/agents?role=agent&status=available&page=1&page_size=1")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["employee_id"] == "EMP-011"


def test_agent_search_endpoint(client: TestClient) -> None:
    """Search endpoint should match agent fields."""
    create_agent(client, employee_id="EMP-021")

    response = client.get("/api/v1/agents/search?name=Lovelace")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["employee_id"] == "EMP-021"


def test_agent_get_update_delete(client: TestClient) -> None:
    """Agent endpoints should support read, update, and delete."""
    agent = create_agent(client, employee_id="EMP-031")

    get_response = client.get(f"/api/v1/agents/{agent['id']}")
    update_response = client.patch(
        f"/api/v1/agents/{agent['id']}",
        json={"status": "busy", "max_active_tickets": 15},
    )
    delete_response = client.delete(f"/api/v1/agents/{agent['id']}")
    missing_response = client.get(f"/api/v1/agents/{agent['id']}")

    assert get_response.status_code == 200
    assert update_response.status_code == 200
    assert update_response.json()["status"] == "busy"
    assert update_response.json()["max_active_tickets"] == 15
    assert delete_response.status_code == 204
    assert missing_response.status_code == 404
