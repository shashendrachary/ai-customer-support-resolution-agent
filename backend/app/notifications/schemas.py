"""Notification API schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.notifications.models import NotificationStatus, NotificationType, RecipientType


class NotificationCreate(BaseModel):
    """Notification creation payload."""

    title: str = Field(min_length=1, max_length=255)
    message: str = Field(min_length=1)
    notification_type: NotificationType
    recipient_type: RecipientType
    recipient_id: UUID
    related_ticket_id: UUID | None = None
    related_conversation_id: UUID | None = None

    @field_validator("title", "message")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Strip required text and reject blanks."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Value must not be blank.")
        return stripped


class NotificationRead(BaseModel):
    """Notification response payload."""

    id: UUID
    title: str
    message: str
    notification_type: NotificationType
    status: NotificationStatus
    recipient_type: RecipientType
    recipient_id: UUID
    related_ticket_id: UUID | None
    related_conversation_id: UUID | None
    created_at: datetime
    read_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class NotificationListResponse(BaseModel):
    """Paginated notification list response."""

    items: list[NotificationRead]
    total: int
    page: int
    page_size: int


class UnreadNotificationCountResponse(BaseModel):
    """Unread notification count response."""

    count: int
