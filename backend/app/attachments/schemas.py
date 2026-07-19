"""Attachment API schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AttachmentRead(BaseModel):
    """Attachment metadata returned by the API."""

    id: UUID
    file_name: str
    original_name: str
    mime_type: str
    file_size: int
    storage_path: str
    uploaded_by: str | None
    ticket_id: UUID | None
    conversation_id: UUID | None
    knowledge_article_id: UUID | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AttachmentUploadForm(BaseModel):
    """Validated upload metadata."""

    uploaded_by: str | None = Field(default=None, max_length=120)
    ticket_id: UUID | None = None
    conversation_id: UUID | None = None
    knowledge_article_id: UUID | None = None
