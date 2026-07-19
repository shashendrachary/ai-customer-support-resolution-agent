from typing import Any, cast
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import select

from app.attachments.models import Attachment


class AttachmentRepository:
    """Repository for attachment metadata persistence."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        self.session = session

    async def create_attachment(
        self,
        *,
        file_name: str,
        original_name: str,
        mime_type: str,
        file_size: int,
        storage_path: str,
        uploaded_by: str | None,
        ticket_id: UUID | None,
        conversation_id: UUID | None,
        knowledge_article_id: UUID | None,
    ) -> Attachment:
        """Create attachment metadata."""
        attachment = Attachment(
            file_name=file_name,
            original_name=original_name,
            mime_type=mime_type,
            file_size=file_size,
            storage_path=storage_path,
            uploaded_by=uploaded_by,
            ticket_id=ticket_id,
            conversation_id=conversation_id,
            knowledge_article_id=knowledge_article_id,
        )
        self.session.add(attachment)
        await self.session.flush()
        await self.session.refresh(attachment)
        return attachment

    async def get_attachment(self, attachment_id: UUID) -> Attachment | None:
        """Return an attachment by ID."""
        return await self.session.get(Attachment, attachment_id)

    async def delete_attachment(self, attachment: Attachment) -> None:
        """Delete attachment metadata."""
        await self.session.delete(attachment)
        await self.session.flush()

    async def find_duplicate(
        self,
        *,
        original_name: str,
        file_size: int,
        uploaded_by: str | None,
        ticket_id: UUID | None,
        conversation_id: UUID | None,
        knowledge_article_id: UUID | None,
    ) -> Attachment | None:
        """Return a duplicate upload within the same owner scope, if present."""
        filters: list[ColumnElement[bool]] = [
            cast(ColumnElement[bool], Attachment.original_name == original_name),
            cast(ColumnElement[bool], Attachment.file_size == file_size),
            self._nullable_filter(Attachment.uploaded_by, uploaded_by),
            self._nullable_filter(Attachment.ticket_id, ticket_id),
            self._nullable_filter(Attachment.conversation_id, conversation_id),
            self._nullable_filter(Attachment.knowledge_article_id, knowledge_article_id),
        ]
        statement = select(Attachment).where(*filters).limit(1)
        result = await self.session.execute(statement)
        return result.scalars().first()

    async def filename_exists(self, file_name: str) -> bool:
        """Return whether a generated storage filename already exists."""
        statement = (
            select(func.count())
            .select_from(Attachment)
            .where(Attachment.file_name == file_name)
        )
        result = await self.session.execute(statement)
        return int(result.scalar_one()) > 0

    def _nullable_filter(self, column: Any, value: object | None) -> ColumnElement[bool]:
        """Build a nullable equality filter for SQLModel fields."""
        expression = column.is_(None) if value is None else column == value
        return cast(ColumnElement[bool], expression)
