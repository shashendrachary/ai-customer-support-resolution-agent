from collections.abc import Sequence
from typing import Any, cast
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import select

from app.conversations.models import Conversation, ConversationStatus, Message
from app.conversations.schemas import ConversationCreate, MessageCreate


class ConversationRepository:
    """Repository for conversations and messages."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        self.session = session

    async def create_conversation(self, payload: ConversationCreate) -> Conversation:
        """Create a conversation."""
        return await self.create_conversation_with_id(
            conversation_id=None,
            ticket_id=payload.ticket_id,
            customer_id=payload.customer_id,
        )

    async def create_conversation_with_id(
        self,
        *,
        conversation_id: UUID | None,
        ticket_id: UUID,
        customer_id: UUID,
    ) -> Conversation:
        """Create a conversation with an explicit identifier when provided."""
        conversation = Conversation(ticket_id=ticket_id, customer_id=customer_id)
        if conversation_id is not None:
            conversation.id = conversation_id
        self.session.add(conversation)
        await self.session.flush()
        await self.session.refresh(conversation)
        return conversation

    async def get_conversation(self, conversation_id: UUID) -> Conversation | None:
        """Return a conversation by ID."""
        return await self.session.get(Conversation, conversation_id)

    async def list_conversations(
        self,
        *,
        page: int,
        page_size: int,
        ticket_id: UUID | None = None,
        customer_id: UUID | None = None,
        status: ConversationStatus | None = None,
    ) -> tuple[Sequence[Conversation], int]:
        """Return filtered and paginated conversations."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size

        statement = select(Conversation)
        count_statement = select(func.count()).select_from(Conversation)

        filters = []
        if ticket_id:
            filters.append(Conversation.ticket_id == ticket_id)
        if customer_id:
            filters.append(Conversation.customer_id == customer_id)
        if status:
            filters.append(Conversation.status == status)

        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        started_at_column = cast(ColumnElement[Any], Conversation.started_at)
        statement = (
            statement.order_by(started_at_column.desc()).offset(offset).limit(safe_page_size)
        )

        result = await self.session.execute(statement)
        total_result = await self.session.execute(count_statement)
        return result.scalars().all(), int(total_result.scalar_one())

    async def add_message(self, conversation_id: UUID, payload: MessageCreate) -> Message:
        """Add a message to a conversation."""
        message = Message(
            conversation_id=conversation_id,
            sender_type=payload.sender_type,
            message_type=payload.message_type,
            content=payload.content,
            attachments=[attachment.model_dump() for attachment in payload.attachments],
        )
        self.session.add(message)
        await self.session.flush()
        await self.session.refresh(message)
        return message

    async def get_messages(
        self,
        conversation_id: UUID,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> tuple[Sequence[Message], int]:
        """Return messages for a conversation."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size

        statement = select(Message).where(Message.conversation_id == conversation_id)
        count_statement = (
            select(func.count())
            .select_from(Message)
            .where(Message.conversation_id == conversation_id)
        )

        if search:
            content_column = cast(ColumnElement[str], Message.content)
            search_filter = content_column.ilike(f"%{search}%")
            statement = statement.where(search_filter)
            count_statement = count_statement.where(search_filter)

        created_at_column = cast(ColumnElement[Any], Message.created_at)
        statement = statement.order_by(created_at_column.asc()).offset(offset).limit(safe_page_size)

        result = await self.session.execute(statement)
        total_result = await self.session.execute(count_statement)
        return result.scalars().all(), int(total_result.scalar_one())

    async def get_recent_messages(
        self,
        conversation_id: UUID,
        *,
        limit: int = 10,
    ) -> list[Message]:
        """Return the most recent messages for a conversation in chronological order."""
        statement = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(cast(ColumnElement[Any], Message.created_at).asc())
        )
        result = await self.session.execute(statement)
        messages = list(result.scalars().all())
        if limit <= 0:
            return []
        return messages[-limit:] if len(messages) > limit else messages

    async def delete_message(self, message_id: UUID) -> None:
        """Delete a message."""
        message = await self.session.get(Message, message_id)
        if message:
            await self.session.delete(message)
            await self.session.flush()
