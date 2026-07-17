from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.conversations.dependencies import get_conversation_service
from app.conversations.models import ConversationStatus
from app.conversations.schemas import (
    ConversationCreate,
    ConversationListResponse,
    ConversationRead,
    MessageCreate,
    MessageListResponse,
    MessageRead,
)
from app.conversations.service import (
    ConversationClosedError,
    ConversationNotFoundError,
    ConversationService,
    TicketNotFoundError,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post(
    "",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create conversation",
)
async def create_conversation(
    payload: ConversationCreate,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ConversationRead:
    """Create a conversation for an existing support ticket."""
    try:
        conversation = await service.create_conversation(payload)
        return ConversationRead.model_validate(conversation)
    except TicketNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("", response_model=ConversationListResponse, summary="List conversations")
async def list_conversations(
    service: Annotated[ConversationService, Depends(get_conversation_service)],
    ticket_id: UUID | None = None,
    customer_id: UUID | None = None,
    status_filter: Annotated[ConversationStatus | None, Query(alias="status")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ConversationListResponse:
    """List conversations with optional filters and pagination."""
    conversations, total = await service.list_conversations(
        page=page,
        page_size=page_size,
        ticket_id=ticket_id,
        customer_id=customer_id,
        status=status_filter,
    )
    return ConversationListResponse(
        items=[ConversationRead.model_validate(conversation) for conversation in conversations],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{conversation_id}", response_model=ConversationRead, summary="Get conversation")
async def get_conversation(
    conversation_id: UUID,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ConversationRead:
    """Get a conversation by ID."""
    try:
        conversation = await service.get_conversation(conversation_id)
        return ConversationRead.model_validate(conversation)
    except ConversationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/{conversation_id}/messages",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add message",
)
async def add_message(
    conversation_id: UUID,
    payload: MessageCreate,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> MessageRead:
    """Add a message to an open conversation."""
    try:
        message = await service.add_message(conversation_id, payload)
        return MessageRead.model_validate(message)
    except ConversationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConversationClosedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get(
    "/{conversation_id}/messages",
    response_model=MessageListResponse,
    summary="List messages",
)
async def get_messages(
    conversation_id: UUID,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
    search: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> MessageListResponse:
    """List messages for a conversation with optional content search."""
    try:
        messages, total = await service.get_messages(
            conversation_id,
            page=page,
            page_size=page_size,
            search=search,
        )
    except ConversationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return MessageListResponse(
        items=[MessageRead.model_validate(message) for message in messages],
        total=total,
        page=page,
        page_size=page_size,
    )
