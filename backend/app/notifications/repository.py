"""Notification data access layer."""

from collections.abc import Sequence
from typing import Any, cast
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import select

from app.notifications.models import (
    Notification,
    NotificationStatus,
    NotificationType,
    RecipientType,
)
from app.notifications.schemas import NotificationCreate


class NotificationRepository:
    """Repository for notification persistence."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        self.session = session

    async def create_notification(self, payload: NotificationCreate) -> Notification:
        """Create a notification."""
        notification = Notification(
            title=payload.title,
            message=payload.message,
            notification_type=payload.notification_type,
            recipient_type=payload.recipient_type,
            recipient_id=payload.recipient_id,
            related_ticket_id=payload.related_ticket_id,
            related_conversation_id=payload.related_conversation_id,
        )
        self.session.add(notification)
        await self.session.flush()
        await self.session.refresh(notification)
        return notification

    async def get_notification(self, notification_id: UUID) -> Notification | None:
        """Return a notification by ID."""
        return await self.session.get(Notification, notification_id)

    async def list_notifications(
        self,
        *,
        page: int,
        page_size: int,
        recipient_type: RecipientType | None = None,
        recipient_id: UUID | None = None,
        status: NotificationStatus | None = None,
        notification_type: NotificationType | None = None,
    ) -> tuple[Sequence[Notification], int]:
        """Return filtered and paginated notifications."""
        filters = self._build_filters(
            recipient_type=recipient_type,
            recipient_id=recipient_id,
            status=status,
            notification_type=notification_type,
        )
        return await self._paginate(filters=filters, page=page, page_size=page_size)

    async def mark_as_read(self, notification: Notification) -> Notification:
        """Mark a notification as read."""
        from app.db.mixins import utc_now

        notification.status = NotificationStatus.READ
        if notification.read_at is None:
            notification.read_at = utc_now()
        self.session.add(notification)
        await self.session.flush()
        await self.session.refresh(notification)
        return notification

    async def delete_notification(self, notification: Notification) -> None:
        """Delete a notification."""
        await self.session.delete(notification)
        await self.session.flush()

    async def unread_count(
        self,
        *,
        recipient_type: RecipientType | None = None,
        recipient_id: UUID | None = None,
        notification_type: NotificationType | None = None,
    ) -> int:
        """Return unread notification count."""
        filters = self._build_filters(
            recipient_type=recipient_type,
            recipient_id=recipient_id,
            status=NotificationStatus.UNREAD,
            notification_type=notification_type,
        )
        statement = select(func.count()).select_from(Notification)
        if filters:
            statement = statement.where(*filters)
        result = await self.session.execute(statement)
        return int(result.scalar_one())

    async def _paginate(
        self,
        *,
        filters: list[ColumnElement[bool]],
        page: int,
        page_size: int,
    ) -> tuple[Sequence[Notification], int]:
        """Apply pagination and return notifications plus total count."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size

        statement = select(Notification)
        count_statement = select(func.count()).select_from(Notification)
        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        created_at_column = cast(ColumnElement[Any], Notification.created_at)
        statement = (
            statement.order_by(created_at_column.desc())
            .offset(offset)
            .limit(safe_page_size)
        )

        result = await self.session.execute(statement)
        total_result = await self.session.execute(count_statement)
        return result.scalars().all(), int(total_result.scalar_one())

    def _build_filters(
        self,
        *,
        recipient_type: RecipientType | None,
        recipient_id: UUID | None,
        status: NotificationStatus | None,
        notification_type: NotificationType | None,
    ) -> list[ColumnElement[bool]]:
        """Build reusable notification filters."""
        filters: list[ColumnElement[bool]] = []
        if recipient_type:
            filters.append(cast(ColumnElement[bool], Notification.recipient_type == recipient_type))
        if recipient_id:
            filters.append(cast(ColumnElement[bool], Notification.recipient_id == recipient_id))
        if status:
            filters.append(cast(ColumnElement[bool], Notification.status == status))
        if notification_type:
            filters.append(
                cast(ColumnElement[bool], Notification.notification_type == notification_type)
            )
        return filters
