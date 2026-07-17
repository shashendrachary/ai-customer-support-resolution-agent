from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repository import Repository
from app.domain.models import (
    Attachment,
    Conversation,
    Customer,
    KnowledgeArticle,
    Message,
    Order,
    OrderItem,
    Product,
    Shipment,
    SupportTicket,
)


class CustomerRepository(Repository[Customer]):
    """Repository for customers."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Customer, session)


class ProductRepository(Repository[Product]):
    """Repository for products."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Product, session)


class OrderRepository(Repository[Order]):
    """Repository for orders."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Order, session)


class OrderItemRepository(Repository[OrderItem]):
    """Repository for order items."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(OrderItem, session)


class ShipmentRepository(Repository[Shipment]):
    """Repository for shipments."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Shipment, session)


class SupportTicketRepository(Repository[SupportTicket]):
    """Repository for support tickets."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(SupportTicket, session)


class ConversationRepository(Repository[Conversation]):
    """Repository for conversations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Conversation, session)


class MessageRepository(Repository[Message]):
    """Repository for messages."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Message, session)


class KnowledgeArticleRepository(Repository[KnowledgeArticle]):
    """Repository for knowledge articles."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(KnowledgeArticle, session)


class AttachmentRepository(Repository[Attachment]):
    """Repository for attachments."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Attachment, session)
