"""Unified search module unit tests."""

from collections.abc import AsyncIterator
from decimal import Decimal
from typing import Any, cast

import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.agents.models import AgentRole, AgentStatus, SupportAgent
from app.db.database import dispose_database
from app.db.session import get_session
from app.domain.models import (
    Conversation,
    Customer,
    KnowledgeArticle,
    KnowledgeArticleStatus,
    Product,
    ProductStatus,
    SupportTicket,
    TicketCategory,
    TicketPriority,
    TicketStatus,
)
from app.main import create_app
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


@pytest_asyncio.fixture()
async def search_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated database for unified search tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest_asyncio.fixture()
async def client(search_engine: AsyncEngine) -> AsyncIterator[TestClient]:
    """Create a test client with seeded searchable resources."""
    session_factory = async_sessionmaker(search_engine, expire_on_commit=False)
    async with session_factory() as session:
        await seed_search_data(session)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app = create_app(make_sqlite_settings())
    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


async def seed_search_data(session: AsyncSession) -> None:
    """Seed searchable resources across all supported modules."""
    customer = Customer(
        customer_number="CUS-2026-000777",
        first_name="Acme",
        last_name="Buyer",
        email="buyer@acme.example",
        phone="+15555550111",
        company="Acme Corp",
    )
    second_customer = Customer(
        customer_number="CUS-2026-000778",
        first_name="Acme",
        last_name="Reviewer",
        email="reviewer@acme.example",
        phone="+15555550112",
        company="Acme Corp",
    )
    agent = SupportAgent(
        employee_id="EMP-BILLING-001",
        first_name="Grace",
        last_name="Hopper",
        email="grace@example.com",
        phone="+15555550113",
        department="Billing",
        role=AgentRole.AGENT,
        status=AgentStatus.AVAILABLE,
        max_active_tickets=10,
    )
    product = Product(
        sku="SEARCH-SKU",
        name="Search Fixture",
        unit_price=Decimal("1.00"),
        status=ProductStatus.ACTIVE,
    )
    session.add_all([customer, second_customer, agent, product])
    await session.flush()

    ticket = SupportTicket(
        ticket_number="TCK-SEARCH-001",
        title="Printer calibration failure",
        description="Customer reports printer alignment issues.",
        priority=TicketPriority.HIGH,
        status=TicketStatus.OPEN,
        category=TicketCategory.TECHNICAL,
        customer_id=customer.id,
    )
    session.add(ticket)
    await session.flush()

    conversation = Conversation(ticket_id=ticket.id, customer_id=customer.id)
    article = KnowledgeArticle(
        title="Refund policy",
        content="Refunds are available for eligible billing cases.",
        summary="Refund guidance.",
        category="billing",
        tags=["refunds", "payments"],
        status=KnowledgeArticleStatus.PUBLISHED,
    )
    session.add_all([conversation, article])
    await session.commit()


def test_unified_search_returns_all_resource_groups(client: TestClient) -> None:
    """Search should include all resource collections by default."""
    response = client.get("/api/v1/search?q=billing")

    assert response.status_code == 200
    payload = cast(dict[str, Any], response.json())
    assert set(payload) == {
        "customers",
        "agents",
        "tickets",
        "conversations",
        "knowledge_articles",
    }
    assert payload["agents"][0]["department"] == "Billing"
    assert payload["knowledge_articles"][0]["title"] == "Refund policy"


def test_search_can_limit_to_customers_and_paginate(client: TestClient) -> None:
    """Search should include only requested customer results with pagination."""
    response = client.get("/api/v1/search?q=acme&resource=customers&page=1&page_size=1")

    assert response.status_code == 200
    payload = cast(dict[str, Any], response.json())
    assert set(payload) == {"customers"}
    assert len(payload["customers"]) == 1
    assert payload["customers"][0]["customer_number"].startswith("CUS-2026-")


def test_search_trims_query_whitespace(client: TestClient) -> None:
    """Search should trim whitespace before matching."""
    response = client.get("/api/v1/search?q=%20%20%20printer%20%20%20&resource=tickets")

    assert response.status_code == 200
    payload = cast(dict[str, Any], response.json())
    assert set(payload) == {"tickets"}
    assert payload["tickets"][0]["ticket_number"] == "TCK-SEARCH-001"


def test_search_conversations_by_ticket_subject(client: TestClient) -> None:
    """Conversation search should match linked ticket subject fields."""
    response = client.get("/api/v1/search?q=calibration&resource=conversations")

    assert response.status_code == 200
    payload = cast(dict[str, Any], response.json())
    assert set(payload) == {"conversations"}
    assert len(payload["conversations"]) == 1


def test_search_rejects_unknown_resource(client: TestClient) -> None:
    """Search should reject unsupported resource values."""
    response = client.get("/api/v1/search?q=acme&resource=orders")

    assert response.status_code == 422
