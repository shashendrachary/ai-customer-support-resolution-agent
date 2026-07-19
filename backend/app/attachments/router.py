"""Attachment API routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.attachments.dependencies import get_attachment_service
from app.attachments.schemas import AttachmentRead
from app.attachments.service import (
    AttachmentNotFoundError,
    AttachmentService,
    AttachmentStorageError,
    AttachmentValidationError,
    DuplicateAttachmentError,
)

router = APIRouter(prefix="/attachments", tags=["attachments"])


@router.post(
    "/upload",
    response_model=AttachmentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Upload attachment",
)
async def upload_attachment(
    service: Annotated[AttachmentService, Depends(get_attachment_service)],
    file: Annotated[UploadFile, File(description="Attachment file to store locally.")],
    uploaded_by: Annotated[str | None, Form(max_length=120)] = None,
    ticket_id: Annotated[UUID | None, Form()] = None,
    conversation_id: Annotated[UUID | None, Form()] = None,
    knowledge_article_id: Annotated[UUID | None, Form()] = None,
) -> AttachmentRead:
    """Upload an attachment and return metadata."""
    try:
        attachment = await service.upload_file(
            file=file,
            uploaded_by=uploaded_by,
            ticket_id=ticket_id,
            conversation_id=conversation_id,
            knowledge_article_id=knowledge_article_id,
        )
        return AttachmentRead.model_validate(attachment)
    except DuplicateAttachmentError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except AttachmentValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get(
    "/download/{attachment_id}",
    response_class=FileResponse,
    summary="Download attachment",
)
async def download_attachment(
    attachment_id: UUID,
    service: Annotated[AttachmentService, Depends(get_attachment_service)],
) -> FileResponse:
    """Download an attachment file from local storage."""
    try:
        file_path, attachment = await service.get_download_path(attachment_id)
        return FileResponse(
            path=file_path,
            media_type=attachment.mime_type,
            filename=attachment.original_name,
        )
    except AttachmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AttachmentStorageError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/{attachment_id}", response_model=AttachmentRead, summary="Get attachment metadata")
async def get_attachment(
    attachment_id: UUID,
    service: Annotated[AttachmentService, Depends(get_attachment_service)],
) -> AttachmentRead:
    """Get attachment metadata by ID."""
    try:
        attachment = await service.get_metadata(attachment_id)
        return AttachmentRead.model_validate(attachment)
    except AttachmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete(
    "/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete attachment",
)
async def delete_attachment(
    attachment_id: UUID,
    service: Annotated[AttachmentService, Depends(get_attachment_service)],
) -> None:
    """Delete attachment metadata and local file."""
    try:
        await service.delete_file(attachment_id)
    except AttachmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AttachmentStorageError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
