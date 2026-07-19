"""Notification module unit tests."""

from collections.abc import AsyncIterator
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.db.database import dispose_database
from app.db.session import get_session
from app.domain.models import Customer, SupportTicket, TicketCategory, TicketPriority, TicketStatus
from app.main import create_app
from app.notifications.models import NotificationStatus, NotificationType, RecipientType
from app.notifications.repository import NotificationRepository
from app.notifications.schemas import NotificationCreate
from app.notifications.service import (
    NotificationNotFoundError,
    NotificationService,
    NotificationValidationError,
)
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


@pytest_asyncio.fixture()
async def notification_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated database for notification tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest_asyncio.fixture()
async def notification_session(
    notification_engine: AsyncEngine,
) -> AsyncIterator[AsyncSession]:
    """Create an isolated session for notification tests."""
    session_factory = async_sessionmaker(notification_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture()
async def client(notification_engine: AsyncEngine) -> AsyncIterator[TestClient]:
    """Create a test client with an isolated database dependency."""
    session_factory = async_sessionmaker(notification_engine, expire_on_commit=False)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app = create_app(make_sqlite_settings())
    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def notification_payload(
    *,
    recipient_id: UUID | None = None,
    title: str = "Ticket updated",
) -> dict[str, Any]:
    """Build a notification creation payload."""
    return {
        "title": title,
        "message": "A support ticket was updated.",
        "notification_type": "in_app",
        "recipient_type": "agent",
        "recipient_id": str(recipient_id or uuid4()),
    }


async def seed_ticket(session: AsyncSession) -> SupportTicket:
    """Create a ticket for related notification validation."""
    customer = Customer(
        customer_number="CUS-2026-009001",
        first_name="Notify",
        last_name="Customer",
        email="notify@example.com",
    )
    session.add(customer)
    await session.flush()

    ticket = SupportTicket(
        ticket_number="TCK-NOTIFY-001",
        title="Notification ticket",
        description="Ticket used by notification tests.",
        priority=TicketPriority.MEDIUM,
        status=TicketStatus.OPEN,
        category=TicketCategory.GENERAL,
        customer_id=customer.id,
    )
    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)
    return ticket


class TestNotificationRepository:
    """Notification repository tests."""

    @pytest.mark.asyncio()
    async def test_create_get_list_and_count(
        self,
        notification_session: AsyncSession,
    ) -> None:
        """Repository should persist, list, and count unread notifications."""
        repository = NotificationRepository(notification_session)
        recipient_id = uuid4()
        payload = NotificationCreate(
            title="Repository notification",
            message="Repository message",
            notification_type=NotificationType.EMAIL,
            recipient_type=RecipientType.CUSTOMER,
            recipient_id=recipient_id,
        )

        notification = await repository.create_notification(payload)
        await notification_session.commit()
        found = await repository.get_notification(notification.id)
        notifications, total = await repository.list_notifications(
            recipient_type=RecipientType.CUSTOMER,
            recipient_id=recipient_id,
            status=NotificationStatus.UNREAD,
            notification_type=NotificationType.EMAIL,
            page=1,
            page_size=10,
        )
        count = await repository.unread_count(recipient_id=recipient_id)

        assert found is not None
        assert found.title == "Repository notification"
        assert total == 1
        assert list(notifications)[0].id == notification.id
        assert count == 1


class TestNotificationService:
    """Notification service tests."""

    @pytest.mark.asyncio()
    async def test_mark_as_read_and_delete(
        self,
        notification_session: AsyncSession,
    ) -> None:
        """Service should mark notifications as read and delete them."""
        service = NotificationService(notification_session)
        notification = await service.create_notification(
            NotificationCreate(
                title="Read notification",
                message="Read me",
                notification_type=NotificationType.SYSTEM,
                recipient_type=RecipientType.ADMIN,
                recipient_id=uuid4(),
            )
        )

        read_notification = await service.mark_as_read(notification.id)
        await service.delete_notification(notification.id)

        assert read_notification.status == NotificationStatus.READ
        assert read_notification.read_at is not None
        with pytest.raises(NotificationNotFoundError):
            await service.get_notification(notification.id)

    @pytest.mark.asyncio()
    async def test_related_ticket_must_exist(
        self,
        notification_session: AsyncSession,
    ) -> None:
        """Service should reject missing related ticket IDs."""
        service = NotificationService(notification_session)

        with pytest.raises(NotificationValidationError):
            await service.create_notification(
                NotificationCreate(
                    title="Invalid relation",
                    message="Missing ticket",
                    notification_type=NotificationType.IN_APP,
                    recipient_type=RecipientType.AGENT,
                    recipient_id=uuid4(),
                    related_ticket_id=uuid4(),
                )
            )


def create_notification(
    client: TestClient,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a notification through the API."""
    response = client.post("/api/v1/notifications", json=payload or notification_payload())
    assert response.status_code == 201
    return cast(dict[str, Any], response.json())


def test_notification_create_get_read_delete_flow(client: TestClient) -> None:
    """Notification API should create, retrieve, mark read, and delete."""
    notification = create_notification(client)
    notification_id = notification["id"]

    get_response = client.get(f"/api/v1/notifications/{notification_id}")
    read_response = client.patch(f"/api/v1/notifications/{notification_id}/read")
    delete_response = client.delete(f"/api/v1/notifications/{notification_id}")
    missing_response = client.get(f"/api/v1/notifications/{notification_id}")

    assert notification["status"] == "unread"
    assert get_response.status_code == 200
    assert read_response.status_code == 200
    assert read_response.json()["status"] == "read"
    assert read_response.json()["read_at"] is not None
    assert delete_response.status_code == 204
    assert missing_response.status_code == 404


def test_notification_list_filters_and_pagination(client: TestClient) -> None:
    """Notification API should filter by recipient, status, and type."""
    recipient_id = uuid4()
    create_notification(client, notification_payload(recipient_id=recipient_id, title="First"))
    create_notification(client, notification_payload(title="Second"))

    response = client.get(
        "/api/v1/notifications",
        params={
            "recipient_type": "agent",
            "recipient_id": str(recipient_id),
            "status": "unread",
            "notification_type": "in_app",
            "page": 1,
            "page_size": 1,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["recipient_id"] == str(recipient_id)


def test_unread_count(client: TestClient) -> None:
    """Notification API should return unread counts."""
    recipient_id = uuid4()
    notification = create_notification(client, notification_payload(recipient_id=recipient_id))
    create_notification(client)
    client.patch(f"/api/v1/notifications/{notification['id']}/read")

    response = client.get(
        "/api/v1/notifications/unread/count",
        params={"recipient_type": "agent", "recipient_id": str(recipient_id)},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 0


@pytest.mark.asyncio()
async def test_create_notification_with_related_ticket(
    notification_session: AsyncSession,
) -> None:
    """Service should allow existing related ticket IDs."""
    ticket = await seed_ticket(notification_session)
    service = NotificationService(notification_session)

    notification = await service.create_notification(
        NotificationCreate(
            title="Ticket notification",
            message="Ticket relation exists.",
            notification_type=NotificationType.IN_APP,
            recipient_type=RecipientType.AGENT,
            recipient_id=uuid4(),
            related_ticket_id=ticket.id,
        )
    )

    assert notification.related_ticket_id == ticket.id
