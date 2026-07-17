from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.conversations.models import ConversationStatus, MessageType, SenderType


class MessageAttachment(BaseModel):
    """Message attachment metadata."""

    file_name: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=120)
    url: str = Field(min_length=1, max_length=2048)


class ConversationCreate(BaseModel):
    """Conversation creation payload."""

    ticket_id: UUID
    customer_id: UUID


class ConversationRead(BaseModel):
    """Conversation response payload."""

    id: UUID
    ticket_id: UUID
    customer_id: UUID
    status: ConversationStatus
    started_at: datetime
    ended_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationListResponse(BaseModel):
    """Paginated conversation list response."""

    items: list[ConversationRead]
    total: int
    page: int
    page_size: int


class MessageCreate(BaseModel):
    """Message creation payload."""

    sender_type: SenderType
    message_type: MessageType = MessageType.TEXT
    content: str = Field(min_length=1)
    attachments: list[MessageAttachment] = Field(default_factory=list)


class MessageRead(BaseModel):
    """Message response payload."""

    id: UUID
    conversation_id: UUID
    sender_type: SenderType
    message_type: MessageType
    content: str
    attachments: list[dict[str, str]]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageListResponse(BaseModel):
    """Paginated message list response."""

    items: list[MessageRead]
    total: int
    page: int
    page_size: int
