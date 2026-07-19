"""Attachment dependencies."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.attachments.service import AttachmentService
from app.db.session import get_session


def get_attachment_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AttachmentService:
    """Provide the attachment service."""
    return AttachmentService(session)
