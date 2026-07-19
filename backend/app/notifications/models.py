"""Notification SQLModel models."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Column, Enum, String, Text
from sqlmodel import Field

from app.db.base import BaseSQLModel
from app.db.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin


class NotificationType(StrEnum):
    """Notification delivery channel or category."""

    EMAIL = "email"
    IN_APP = "in_app"
    SYSTEM = "system"


class NotificationStatus(StrEnum):
    """Notification read status."""

    UNREAD = "unread"
    READ = "read"


class RecipientType(StrEnum):
    """Notification recipient category."""

    CUSTOMER = "customer"
    AGENT = "agent"
    ADMIN = "admin"


class Notification(UUIDPrimaryKeyMixin, CreatedAtMixin, BaseSQLModel, table=True):
    """Notification sent to a platform recipient."""

    __tablename__ = "notifications"

    title: str = Field(sa_column=Column(String(255), nullable=False, index=True))
    message: str = Field(sa_column=Column(Text, nullable=False))
    notification_type: NotificationType = Field(
        sa_column=Column(
            Enum(NotificationType, name="notification_type"),
            nullable=False,
            index=True,
        ),
    )
    status: NotificationStatus = Field(
        default=NotificationStatus.UNREAD,
        sa_column=Column(
            Enum(NotificationStatus, name="notification_status"),
            nullable=False,
            index=True,
        ),
    )
    recipient_type: RecipientType = Field(
        sa_column=Column(
            Enum(RecipientType, name="recipient_type"),
            nullable=False,
            index=True,
        ),
    )
    recipient_id: UUID = Field(nullable=False, index=True)
    related_ticket_id: UUID | None = Field(
        default=None,
        foreign_key="support_tickets.id",
        index=True,
    )
    related_conversation_id: UUID | None = Field(
        default=None,
        foreign_key="conversations.id",
        index=True,
    )
    read_at: datetime | None = Field(default=None, nullable=True)
