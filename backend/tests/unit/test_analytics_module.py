"""Analytics module unit tests."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.agents.models import AgentRole, AgentStatus, SupportAgent
from app.db.database import dispose_database
from app.db.session import get_session
from app.domain.models import (
    Conversation,
    ConversationStatus,
    Customer,
    CustomerStatus,
    KnowledgeArticle,
    KnowledgeArticleStatus,
    Message,
    SenderType,
    SupportTicket,
    TicketCategory,
    TicketPriority,
    TicketStatus,
)
from app.main import create_app
from app.notifications.models import (
    Notification,
    NotificationStatus,
    NotificationType,
    RecipientType,
)
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


@pytest_asyncio.fixture()
async def analytics_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated database for analytics tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest_asyncio.fixture()
async def client(analytics_engine: AsyncEngine) -> AsyncIterator[TestClient]:
    """Create a test client with seeded analytics data."""
    session_factory = async_sessionmaker(analytics_engine, expire_on_commit=False)
    async with session_factory() as session:
        await seed_analytics_data(session)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app = create_app(make_sqlite_settings())
    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


async def seed_analytics_data(session: AsyncSession) -> None:
    """Seed data used by analytics endpoint tests."""
    base_time = datetime(2026, 7, 18, 9, 0, tzinfo=UTC)
    customer = Customer(
        customer_number="CUS-2026-020001",
        first_name="Analytics",
        last_name="Customer",
        email="analytics@example.com",
        status=CustomerStatus.ACTIVE,
        created_at=base_time,
    )
    blocked_customer = Customer(
        customer_number="CUS-2026-020002",
        first_name="Blocked",
        last_name="Customer",
        email="blocked-analytics@example.com",
        status=CustomerStatus.BLOCKED,
        created_at=base_time + timedelta(days=1),
    )
    available_agent = SupportAgent(
        employee_id="EMP-AN-001",
        first_name="Available",
        last_name="Agent",
        email="available-agent@example.com",
        department="Support",
        role=AgentRole.AGENT,
        status=AgentStatus.AVAILABLE,
    )
    busy_agent = SupportAgent(
        employee_id="EMP-AN-002",
        first_name="Busy",
        last_name="Agent",
        email="busy-agent@example.com",
        department="Support",
        role=AgentRole.AGENT,
        status=AgentStatus.BUSY,
    )
    session.add_all([customer, blocked_customer, available_agent, busy_agent])
    await session.flush()

    open_ticket = SupportTicket(
        ticket_number="TCK-AN-001",
        title="Open analytics ticket",
        description="Open ticket.",
        priority=TicketPriority.HIGH,
        status=TicketStatus.OPEN,
        category=TicketCategory.TECHNICAL,
        customer_id=customer.id,
        assigned_agent_id=available_agent.id,
        created_at=base_time,
    )
    resolved_ticket = SupportTicket(
        ticket_number="TCK-AN-002",
        title="Resolved analytics ticket",
        description="Resolved ticket.",
        priority=TicketPriority.LOW,
        status=TicketStatus.RESOLVED,
        category=TicketCategory.BILLING,
        customer_id=customer.id,
        assigned_agent_id=available_agent.id,
        created_at=base_time - timedelta(hours=4),
        resolved_at=base_time,
    )
    closed_ticket = SupportTicket(
        ticket_number="TCK-AN-003",
        title="Closed analytics ticket",
        description="Closed ticket.",
        priority=TicketPriority.MEDIUM,
        status=TicketStatus.CLOSED,
        category=TicketCategory.GENERAL,
        customer_id=blocked_customer.id,
        assigned_agent_id=busy_agent.id,
        created_at=base_time.replace(day=1),
        resolved_at=base_time.replace(day=1, hour=13),
        closed_at=base_time.replace(day=1, hour=14),
    )
    session.add_all([open_ticket, resolved_ticket, closed_ticket])
    await session.flush()

    open_conversation = Conversation(
        ticket_id=open_ticket.id,
        customer_id=customer.id,
        status=ConversationStatus.OPEN,
        started_at=base_time,
    )
    closed_conversation = Conversation(
        ticket_id=closed_ticket.id,
        customer_id=blocked_customer.id,
        status=ConversationStatus.CLOSED,
        started_at=base_time - timedelta(minutes=30),
        ended_at=base_time,
    )
    session.add_all([open_conversation, closed_conversation])
    await session.flush()

    session.add_all(
        [
            Message(
                conversation_id=open_conversation.id,
                sender_type=SenderType.CUSTOMER,
                content="Need help.",
                created_at=base_time,
            ),
            Message(
                conversation_id=open_conversation.id,
                sender_type=SenderType.AGENT,
                content="I can help.",
                created_at=base_time + timedelta(minutes=5),
            ),
            Message(
                conversation_id=closed_conversation.id,
                sender_type=SenderType.AI,
                content="Automated response.",
                created_at=base_time - timedelta(minutes=20),
            ),
            KnowledgeArticle(
                title="Analytics article",
                content="Analytics knowledge content.",
                summary="Analytics summary.",
                category="reporting",
                tags=["analytics"],
                status=KnowledgeArticleStatus.PUBLISHED,
            ),
            Notification(
                title="Unread analytics notification",
                message="Unread notification.",
                notification_type=NotificationType.IN_APP,
                status=NotificationStatus.UNREAD,
                recipient_type=RecipientType.AGENT,
                recipient_id=available_agent.id,
            ),
            Notification(
                title="Read analytics notification",
                message="Read notification.",
                notification_type=NotificationType.SYSTEM,
                status=NotificationStatus.READ,
                recipient_type=RecipientType.ADMIN,
                recipient_id=uuid4(),
                read_at=base_time,
            ),
        ]
    )
    await session.commit()


def test_dashboard_analytics(client: TestClient) -> None:
    """Dashboard analytics should return core operational metrics."""
    response = client.get("/api/v1/analytics/dashboard")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total_customers"] == 2
    assert payload["total_agents"] == 2
    assert payload["total_tickets"] == 3
    assert payload["open_tickets"] == 1
    assert payload["closed_tickets"] == 1
    assert payload["resolved_tickets"] == 1
    assert payload["knowledge_articles"] == 1
    assert payload["active_conversations"] == 1
    assert payload["unread_notifications"] == 1
    assert payload["average_resolution_time_seconds"] == 14400.0
    assert payload["average_first_response_time_seconds"] == 450.0


def test_ticket_analytics(client: TestClient) -> None:
    """Ticket analytics should return distributions and date buckets."""
    response = client.get("/api/v1/analytics/tickets")

    assert response.status_code == 200
    payload = response.json()
    assert payload["tickets_by_status"]["open"] == 1
    assert payload["tickets_by_status"]["resolved"] == 1
    assert payload["tickets_by_status"]["closed"] == 1
    assert payload["tickets_by_priority"]["high"] == 1
    assert payload["tickets_by_category"]["technical"] == 1
    assert {"period": "2026-07", "count": 3} in payload["monthly_ticket_creation"]


def test_customer_analytics(client: TestClient) -> None:
    """Customer analytics should return lifecycle counts."""
    response = client.get("/api/v1/analytics/customers")

    assert response.status_code == 200
    payload = response.json()
    assert payload["new_customers"] == 2
    assert payload["active_customers"] == 1
    assert payload["blocked_customers"] == 1


def test_agent_analytics(client: TestClient) -> None:
    """Agent analytics should return availability and workload metrics."""
    response = client.get("/api/v1/analytics/agents")

    assert response.status_code == 200
    payload = response.json()
    assert payload["available_agents"] == 1
    assert payload["busy_agents"] == 1
    assert payload["average_workload"] == 1.5
    ticket_counts = {
        item["employee_id"]: item["ticket_count"] for item in payload["tickets_per_agent"]
    }
    assert ticket_counts["EMP-AN-001"] == 2
    assert ticket_counts["EMP-AN-002"] == 1


def test_conversation_analytics(client: TestClient) -> None:
    """Conversation analytics should return state and message metrics."""
    response = client.get("/api/v1/analytics/conversations")

    assert response.status_code == 200
    payload = response.json()
    assert payload["open_conversations"] == 1
    assert payload["closed_conversations"] == 1
    assert payload["average_messages"] == 1.5
