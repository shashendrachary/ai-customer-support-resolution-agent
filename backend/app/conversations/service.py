from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.conversations.models import Conversation, ConversationStatus, Message
from app.conversations.repository import ConversationRepository
from app.conversations.schemas import ConversationCreate, MessageCreate
from app.domain.models import SupportTicket


class ConversationNotFoundError(Exception):
    """Raised when a conversation does not exist."""


class TicketNotFoundError(Exception):
    """Raised when a ticket does not exist."""


class ConversationClosedError(Exception):
    """Raised when a conversation does not accept new messages."""


class ConversationService:
    """Conversation and messaging service."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize service dependencies."""
        self.session = session
        self.repository = ConversationRepository(session)

    async def create_conversation(self, payload: ConversationCreate) -> Conversation:
        """Create a conversation after validating the ticket exists."""
        await self._validate_ticket_exists(payload.ticket_id)
        conversation = await self.repository.create_conversation(payload)
        await self.session.commit()
        await self.session.refresh(conversation)
        return conversation

    async def get_or_create_conversation(
        self,
        *,
        conversation_id: UUID,
        ticket_id: UUID,
        customer_id: UUID,
    ) -> Conversation:
        """Return an existing conversation or create a new one for the AI workflow."""
        conversation = await self.repository.get_conversation(conversation_id)
        if conversation is not None:
            return conversation

        await self._validate_ticket_exists(ticket_id)
        conversation = await self.repository.create_conversation_with_id(
            conversation_id=conversation_id,
            ticket_id=ticket_id,
            customer_id=customer_id,
        )
        await self.session.commit()
        await self.session.refresh(conversation)
        return conversation

    async def get_conversation(self, conversation_id: UUID) -> Conversation:
        """Return a conversation or raise a not found error."""
        conversation = await self.repository.get_conversation(conversation_id)
        if not conversation:
            raise ConversationNotFoundError("Conversation not found.")
        return conversation

    async def list_conversations(
        self,
        *,
        page: int,
        page_size: int,
        ticket_id: UUID | None = None,
        customer_id: UUID | None = None,
        status: ConversationStatus | None = None,
    ) -> tuple[list[Conversation], int]:
        """Return filtered and paginated conversations."""
        conversations, total = await self.repository.list_conversations(
            page=page,
            page_size=page_size,
            ticket_id=ticket_id,
            customer_id=customer_id,
            status=status,
        )
        return list(conversations), total

    async def add_message(self, conversation_id: UUID, payload: MessageCreate) -> Message:
        """Add a message to an open conversation."""
        conversation = await self.get_conversation(conversation_id)
        if conversation.status != ConversationStatus.OPEN:
            raise ConversationClosedError("Conversation is closed and cannot accept messages.")

        message = await self.repository.add_message(conversation_id, payload)
        await self.session.commit()
        await self.session.refresh(message)
        return message

    async def get_messages(
        self,
        conversation_id: UUID,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> tuple[list[Message], int]:
        """Return messages for a validated conversation."""
        await self.get_conversation(conversation_id)
        messages, total = await self.repository.get_messages(
            conversation_id,
            page=page,
            page_size=page_size,
            search=search,
        )
        return list(messages), total

    async def get_recent_messages(self, conversation_id: UUID, *, limit: int = 10) -> list[Message]:
        """Return the latest messages for a conversation in chronological order."""
        await self.get_conversation(conversation_id)
        return await self.repository.get_recent_messages(conversation_id, limit=limit)

    async def delete_message(self, message_id: UUID) -> None:
        """Delete a message."""
        await self.repository.delete_message(message_id)
        await self.session.commit()

    async def _validate_ticket_exists(self, ticket_id: UUID) -> None:
        ticket = await self.session.get(SupportTicket, ticket_id)
        if not ticket:
            raise TicketNotFoundError("Ticket not found.")
