"""Notification business logic layer."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Conversation, SupportTicket
from app.notifications.models import (
    Notification,
    NotificationStatus,
    NotificationType,
    RecipientType,
)
from app.notifications.repository import NotificationRepository
from app.notifications.schemas import NotificationCreate


class NotificationNotFoundError(Exception):
    """Raised when a notification does not exist."""


class NotificationValidationError(Exception):
    """Raised when notification data is invalid."""


class NotificationService:
    """Notification management service."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize service dependencies."""
        self.session = session
        self.repository = NotificationRepository(session)

    async def create_notification(self, payload: NotificationCreate) -> Notification:
        """Create a notification after reference validation."""
        await self._validate_related_entities(payload)
        notification = await self.repository.create_notification(payload)
        await self.session.commit()
        await self.session.refresh(notification)
        return notification

    async def list_notifications(
        self,
        *,
        page: int,
        page_size: int,
        recipient_type: RecipientType | None = None,
        recipient_id: UUID | None = None,
        status: NotificationStatus | None = None,
        notification_type: NotificationType | None = None,
    ) -> tuple[list[Notification], int]:
        """List notifications with optional filters and pagination."""
        notifications, total = await self.repository.list_notifications(
            page=page,
            page_size=page_size,
            recipient_type=recipient_type,
            recipient_id=recipient_id,
            status=status,
            notification_type=notification_type,
        )
        return list(notifications), total

    async def get_notification(self, notification_id: UUID) -> Notification:
        """Return a notification or raise not found."""
        notification = await self.repository.get_notification(notification_id)
        if not notification:
            raise NotificationNotFoundError(f"Notification {notification_id} not found.")
        return notification

    async def mark_as_read(self, notification_id: UUID) -> Notification:
        """Mark a notification as read."""
        notification = await self.get_notification(notification_id)
        notification = await self.repository.mark_as_read(notification)
        await self.session.commit()
        await self.session.refresh(notification)
        return notification

    async def delete_notification(self, notification_id: UUID) -> None:
        """Delete a notification."""
        notification = await self.get_notification(notification_id)
        await self.repository.delete_notification(notification)
        await self.session.commit()

    async def unread_count(
        self,
        *,
        recipient_type: RecipientType | None = None,
        recipient_id: UUID | None = None,
        notification_type: NotificationType | None = None,
    ) -> int:
        """Return unread notification count."""
        return await self.repository.unread_count(
            recipient_type=recipient_type,
            recipient_id=recipient_id,
            notification_type=notification_type,
        )

    async def _validate_related_entities(self, payload: NotificationCreate) -> None:
        """Validate optional ticket and conversation references."""
        if payload.related_ticket_id and not await self.session.get(
            SupportTicket,
            payload.related_ticket_id,
        ):
            raise NotificationValidationError("Related ticket does not exist.")
        if payload.related_conversation_id and not await self.session.get(
            Conversation,
            payload.related_conversation_id,
        ):
            raise NotificationValidationError("Related conversation does not exist.")
