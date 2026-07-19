from collections.abc import AsyncIterator

import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.auth.models import User  # noqa: F401
from app.db.database import dispose_database
from app.db.session import create_session_factory, get_session
from app.domain.models import Customer, SupportTicket
from app.main import create_app
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


@pytest_asyncio.fixture()
async def conversation_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated database for conversation tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest_asyncio.fixture()
async def seeded_ids(conversation_engine: AsyncEngine) -> dict[str, str]:
    """Seed a customer and support ticket."""
    session_factory = create_session_factory(conversation_engine)
    async with session_factory() as session:
        customer = Customer(
            customer_number="CUS-2026-000001",
            first_name="Conversation",
            last_name="Customer",
            email="conversation@example.com",
        )
        session.add(customer)
        await session.flush()
        ticket = SupportTicket(
            ticket_number="CONV-001",
            title="Conversation ticket",
            description="Conversation test ticket.",
            customer_id=customer.id,
        )
        session.add(ticket)
        await session.commit()
        return {"customer_id": str(customer.id), "ticket_id": str(ticket.id)}


@pytest_asyncio.fixture()
async def client(
    conversation_engine: AsyncEngine,
) -> AsyncIterator[TestClient]:
    """Create a test client with database dependency override."""
    session_factory = async_sessionmaker(conversation_engine, expire_on_commit=False)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app = create_app(make_sqlite_settings())
    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def create_conversation(client: TestClient, seeded_ids: dict[str, str]) -> str:
    """Create a conversation through the API."""
    response = client.post(
        "/api/v1/conversations",
        json={
            "ticket_id": seeded_ids["ticket_id"],
            "customer_id": seeded_ids["customer_id"],
        },
    )
    assert response.status_code == 201
    return str(response.json()["id"])


def test_conversation_creation(client: TestClient, seeded_ids: dict[str, str]) -> None:
    """Conversation creation should return an open conversation."""
    conversation_id = create_conversation(client, seeded_ids)
    response = client.get(f"/api/v1/conversations/{conversation_id}")

    assert response.status_code == 200
    assert response.json()["status"] == "open"
    assert response.json()["ticket_id"] == seeded_ids["ticket_id"]


def test_message_creation(client: TestClient, seeded_ids: dict[str, str]) -> None:
    """Messages should be added to open conversations."""
    conversation_id = create_conversation(client, seeded_ids)

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={
            "sender_type": "customer",
            "message_type": "text",
            "content": "I need help with my order.",
            "attachments": [],
        },
    )

    assert response.status_code == 201
    assert response.json()["content"] == "I need help with my order."
    assert response.json()["sender_type"] == "customer"


def test_validation_rejects_missing_ticket(client: TestClient, seeded_ids: dict[str, str]) -> None:
    """Conversation creation should validate the ticket exists."""
    response = client.post(
        "/api/v1/conversations",
        json={
            "ticket_id": "00000000-0000-0000-0000-000000000000",
            "customer_id": seeded_ids["customer_id"],
        },
    )

    assert response.status_code == 404


def test_conversation_pagination(client: TestClient, seeded_ids: dict[str, str]) -> None:
    """Conversation list should support pagination."""
    create_conversation(client, seeded_ids)
    create_conversation(client, seeded_ids)

    response = client.get("/api/v1/conversations?page=1&page_size=1")

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 1


def test_message_search(client: TestClient, seeded_ids: dict[str, str]) -> None:
    """Message list should support content search."""
    conversation_id = create_conversation(client, seeded_ids)
    client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"sender_type": "agent", "message_type": "text", "content": "Billing answer"},
    )
    client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"sender_type": "agent", "message_type": "text", "content": "Shipping answer"},
    )

    response = client.get(f"/api/v1/conversations/{conversation_id}/messages?search=Billing")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["content"] == "Billing answer"
