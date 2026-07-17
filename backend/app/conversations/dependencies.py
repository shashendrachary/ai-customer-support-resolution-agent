from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversations.service import ConversationService
from app.db.session import get_session


def get_conversation_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ConversationService:
    """Provide the conversation service."""
    return ConversationService(session)
