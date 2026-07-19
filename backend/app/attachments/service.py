"""Attachment service layer."""

from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.attachments.models import Attachment
from app.attachments.repository import AttachmentRepository
from app.domain.models import Conversation, KnowledgeArticle, SupportTicket

ALLOWED_MIME_TYPES = frozenset(
    {
        "application/pdf",
        "image/gif",
        "image/jpeg",
        "image/png",
        "text/csv",
        "text/plain",
    }
)
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
STORAGE_ROOT = Path("storage/attachments")


class AttachmentNotFoundError(Exception):
    """Raised when an attachment does not exist."""


class AttachmentValidationError(Exception):
    """Raised when an attachment upload fails validation."""


class DuplicateAttachmentError(Exception):
    """Raised when an upload duplicates an existing attachment."""


class AttachmentStorageError(Exception):
    """Raised when local storage cannot safely serve the file."""


class AttachmentService:
    """Application service for local attachment management."""

    def __init__(self, session: AsyncSession, storage_root: Path = STORAGE_ROOT) -> None:
        """Initialize service dependencies."""
        self.session = session
        self.repository = AttachmentRepository(session)
        self.storage_root = storage_root

    async def upload_file(
        self,
        *,
        file: UploadFile,
        uploaded_by: str | None = None,
        ticket_id: UUID | None = None,
        conversation_id: UUID | None = None,
        knowledge_article_id: UUID | None = None,
    ) -> Attachment:
        """Validate, store, and persist uploaded file metadata."""
        original_name = self._validate_original_name(file.filename)
        mime_type = self._validate_mime_type(file.content_type)
        content = await file.read()
        file_size = len(content)
        self._validate_file_size(file_size)
        await self._validate_parent_references(
            ticket_id=ticket_id,
            conversation_id=conversation_id,
            knowledge_article_id=knowledge_article_id,
        )
        duplicate = await self.repository.find_duplicate(
            original_name=original_name,
            file_size=file_size,
            uploaded_by=uploaded_by,
            ticket_id=ticket_id,
            conversation_id=conversation_id,
            knowledge_article_id=knowledge_article_id,
        )
        if duplicate:
            raise DuplicateAttachmentError("Attachment has already been uploaded.")

        storage_path = await self._build_storage_path(original_name)
        storage_path.parent.mkdir(parents=True, exist_ok=True)
        storage_path.write_bytes(content)

        try:
            attachment = await self.repository.create_attachment(
                file_name=storage_path.name,
                original_name=original_name,
                mime_type=mime_type,
                file_size=file_size,
                storage_path=str(storage_path),
                uploaded_by=uploaded_by,
                ticket_id=ticket_id,
                conversation_id=conversation_id,
                knowledge_article_id=knowledge_article_id,
            )
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            storage_path.unlink(missing_ok=True)
            raise DuplicateAttachmentError("Attachment metadata already exists.") from exc
        except Exception:
            await self.session.rollback()
            storage_path.unlink(missing_ok=True)
            raise

        await self.session.refresh(attachment)
        return attachment

    async def get_metadata(self, attachment_id: UUID) -> Attachment:
        """Return attachment metadata or raise not found."""
        attachment = await self.repository.get_attachment(attachment_id)
        if not attachment:
            raise AttachmentNotFoundError("Attachment not found.")
        return attachment

    async def delete_file(self, attachment_id: UUID) -> None:
        """Delete an attachment file and metadata."""
        attachment = await self.get_metadata(attachment_id)
        file_path = self._resolve_storage_path(attachment.storage_path)
        file_path.unlink(missing_ok=True)
        await self.repository.delete_attachment(attachment)
        await self.session.commit()

    async def get_download_path(self, attachment_id: UUID) -> tuple[Path, Attachment]:
        """Return a safe local path and attachment metadata for download."""
        attachment = await self.get_metadata(attachment_id)
        file_path = self._resolve_storage_path(attachment.storage_path)
        if not file_path.is_file():
            raise AttachmentStorageError("Attachment file is not available.")
        return file_path, attachment

    def _validate_original_name(self, filename: str | None) -> str:
        """Validate the client-provided file name."""
        if not filename:
            raise AttachmentValidationError("File name is required.")

        original_name = filename.strip()
        if (
            not original_name
            or Path(original_name).name != original_name
            or "/" in original_name
            or "\\" in original_name
            or ".." in Path(original_name).parts
        ):
            raise AttachmentValidationError("File name is not safe.")

        return original_name

    def _validate_mime_type(self, content_type: str | None) -> str:
        """Validate the upload MIME type."""
        if not content_type or content_type not in ALLOWED_MIME_TYPES:
            raise AttachmentValidationError("File type is not allowed.")
        return content_type

    def _validate_file_size(self, file_size: int) -> None:
        """Validate upload size."""
        if file_size <= 0:
            raise AttachmentValidationError("File must not be empty.")
        if file_size > MAX_FILE_SIZE_BYTES:
            raise AttachmentValidationError("File exceeds the maximum allowed size.")

    async def _validate_parent_references(
        self,
        *,
        ticket_id: UUID | None,
        conversation_id: UUID | None,
        knowledge_article_id: UUID | None,
    ) -> None:
        """Validate optional attachment owner references."""
        if ticket_id and not await self.session.get(SupportTicket, ticket_id):
            raise AttachmentValidationError("Ticket does not exist.")
        if conversation_id and not await self.session.get(Conversation, conversation_id):
            raise AttachmentValidationError("Conversation does not exist.")
        if knowledge_article_id and not await self.session.get(
            KnowledgeArticle,
            knowledge_article_id,
        ):
            raise AttachmentValidationError("Knowledge article does not exist.")

    async def _build_storage_path(self, original_name: str) -> Path:
        """Build a unique local storage path using a UUID filename."""
        suffix = Path(original_name).suffix.lower()
        storage_root = self.storage_root.resolve()

        while True:
            file_name = f"{uuid4()}{suffix}"
            if not await self.repository.filename_exists(file_name):
                path = (storage_root / file_name).resolve()
                if path.parent != storage_root:
                    raise AttachmentStorageError("Resolved storage path is unsafe.")
                return path

    def _resolve_storage_path(self, storage_path: str) -> Path:
        """Resolve and validate a persisted local storage path."""
        path = Path(storage_path).resolve()
        storage_root = self.storage_root.resolve()
        if path.parent != storage_root:
            raise AttachmentStorageError("Attachment path is outside local storage.")
        return path
