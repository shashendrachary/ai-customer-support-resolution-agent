"""Notification API endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.notifications.dependencies import get_notification_service
from app.notifications.models import NotificationStatus, NotificationType, RecipientType
from app.notifications.schemas import (
    NotificationCreate,
    NotificationListResponse,
    NotificationRead,
    UnreadNotificationCountResponse,
)
from app.notifications.service import (
    NotificationNotFoundError,
    NotificationService,
    NotificationValidationError,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.post(
    "",
    response_model=NotificationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create notification",
    description="Create a notification for a customer, agent, or administrator.",
)
async def create_notification(
    payload: NotificationCreate,
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> NotificationRead:
    """Create a notification."""
    try:
        notification = await service.create_notification(payload)
        return NotificationRead.model_validate(notification)
    except NotificationValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get(
    "",
    response_model=NotificationListResponse,
    summary="List notifications",
    description="List notifications with recipient, status, and type filters.",
)
async def list_notifications(
    service: Annotated[NotificationService, Depends(get_notification_service)],
    recipient_type: RecipientType | None = None,
    recipient_id: UUID | None = None,
    status_filter: Annotated[NotificationStatus | None, Query(alias="status")] = None,
    notification_type: NotificationType | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> NotificationListResponse:
    """List notifications with optional filters and pagination."""
    notifications, total = await service.list_notifications(
        page=page,
        page_size=page_size,
        recipient_type=recipient_type,
        recipient_id=recipient_id,
        status=status_filter,
        notification_type=notification_type,
    )
    return NotificationListResponse(
        items=[NotificationRead.model_validate(notification) for notification in notifications],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/unread/count",
    response_model=UnreadNotificationCountResponse,
    summary="Get unread notification count",
    description="Return the unread notification count with optional recipient and type filters.",
)
async def get_unread_count(
    service: Annotated[NotificationService, Depends(get_notification_service)],
    recipient_type: RecipientType | None = None,
    recipient_id: UUID | None = None,
    notification_type: NotificationType | None = None,
) -> UnreadNotificationCountResponse:
    """Return unread notification count."""
    count = await service.unread_count(
        recipient_type=recipient_type,
        recipient_id=recipient_id,
        notification_type=notification_type,
    )
    return UnreadNotificationCountResponse(count=count)


@router.get(
    "/{notification_id}",
    response_model=NotificationRead,
    summary="Get notification",
    description="Get notification metadata and read status by ID.",
)
async def get_notification(
    notification_id: UUID,
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> NotificationRead:
    """Get a notification by ID."""
    try:
        notification = await service.get_notification(notification_id)
        return NotificationRead.model_validate(notification)
    except NotificationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationRead,
    summary="Mark notification as read",
    description="Mark a notification as read and set its read timestamp.",
)
async def mark_notification_as_read(
    notification_id: UUID,
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> NotificationRead:
    """Mark a notification as read."""
    try:
        notification = await service.mark_as_read(notification_id)
        return NotificationRead.model_validate(notification)
    except NotificationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete(
    "/{notification_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete notification",
    description="Delete a notification by ID.",
)
async def delete_notification(
    notification_id: UUID,
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> None:
    """Delete a notification."""
    try:
        await service.delete_notification(notification_id)
    except NotificationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
