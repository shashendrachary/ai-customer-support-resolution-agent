from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import JSON, Column, Enum, Numeric, String, Text
from sqlmodel import Field, Relationship

from app.db.base import BaseSQLModel
from app.db.mixins import CreatedAtMixin, UpdatedAtMixin, UUIDPrimaryKeyMixin, utc_now

if TYPE_CHECKING:
    from app.agents.models import SupportAgent


class CustomerStatus(StrEnum):
    """Customer lifecycle status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    BLOCKED = "blocked"


class ProductStatus(StrEnum):
    """Product lifecycle status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    DISCONTINUED = "discontinued"


class OrderStatus(StrEnum):
    """Order lifecycle status."""

    PENDING = "pending"
    PAID = "paid"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class ShipmentStatus(StrEnum):
    """Shipment lifecycle status."""

    PENDING = "pending"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    RETURNED = "returned"
    CANCELLED = "cancelled"


class TicketPriority(StrEnum):
    """Support ticket priority."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketStatus(StrEnum):
    """Support ticket status."""

    OPEN = "open"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    WAITING_CUSTOMER = "waiting_customer"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketCategory(StrEnum):
    """Support ticket category."""

    GENERAL = "general"
    BILLING = "billing"
    TECHNICAL = "technical"
    SHIPPING = "shipping"
    RETURNS = "returns"


class SenderType(StrEnum):
    """Conversation message sender type."""

    CUSTOMER = "customer"
    AGENT = "agent"
    AI = "ai"
    SYSTEM = "system"


class ConversationStatus(StrEnum):
    """Conversation lifecycle status."""

    OPEN = "open"
    CLOSED = "closed"
    ARCHIVED = "archived"


class MessageType(StrEnum):
    """Conversation message content type."""

    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    SYSTEM = "system"


class KnowledgeArticleStatus(StrEnum):
    """Knowledge article publication status."""

    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class AttachmentOwnerType(StrEnum):
    """Attachment owner type."""

    TICKET = "ticket"
    MESSAGE = "message"
    KNOWLEDGE_ARTICLE = "knowledge_article"


class Customer(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Customer domain entity."""

    __tablename__ = "customers"

    customer_number: str = Field(
        sa_column=Column(String(32), nullable=False, unique=True, index=True)
    )
    first_name: str = Field(sa_column=Column(String(100), nullable=False, index=True))
    last_name: str = Field(sa_column=Column(String(100), nullable=False, index=True))
    email: str = Field(sa_column=Column(String(320), nullable=False, unique=True, index=True))
    phone: str | None = Field(
        default=None,
        sa_column=Column(String(32), nullable=True, unique=True, index=True),
    )
    company: str | None = Field(default=None, sa_column=Column(String(200), nullable=True))
    status: CustomerStatus = Field(
        default=CustomerStatus.ACTIVE,
        sa_column=Column(
            Enum(CustomerStatus, name="customer_status"),
            nullable=False,
            index=True,
        ),
    )

    orders: list["Order"] = Relationship(back_populates="customer")
    tickets: list["SupportTicket"] = Relationship(back_populates="customer")
    conversations: list["Conversation"] = Relationship(back_populates="customer")

    @property
    def full_name(self) -> str:
        """Return the customer's display name."""
        return f"{self.first_name} {self.last_name}".strip()


class Product(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Product domain entity."""

    __tablename__ = "products"

    sku: str = Field(sa_column=Column(String(64), nullable=False, unique=True, index=True))
    name: str = Field(sa_column=Column(String(200), nullable=False, index=True))
    description: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    unit_price: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False),
    )
    status: ProductStatus = Field(
        default=ProductStatus.ACTIVE,
        sa_column=Column(
            Enum(ProductStatus, name="product_status"),
            nullable=False,
            index=True,
        ),
    )

    order_items: list["OrderItem"] = Relationship(back_populates="product")


class Order(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Customer order domain entity."""

    __tablename__ = "orders"

    order_number: str = Field(sa_column=Column(String(64), nullable=False, unique=True, index=True))
    customer_id: UUID = Field(foreign_key="customers.id", nullable=False, index=True)
    status: OrderStatus = Field(
        default=OrderStatus.PENDING,
        sa_column=Column(Enum(OrderStatus, name="order_status"), nullable=False, index=True),
    )
    total_amount: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False),
    )

    customer: Customer = Relationship(back_populates="orders")
    items: list["OrderItem"] = Relationship(back_populates="order")
    shipments: list["Shipment"] = Relationship(back_populates="order")


class OrderItem(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Line item for a customer order."""

    __tablename__ = "order_items"

    order_id: UUID = Field(foreign_key="orders.id", nullable=False, index=True)
    product_id: UUID = Field(foreign_key="products.id", nullable=False, index=True)
    quantity: int = Field(default=1, nullable=False)
    unit_price: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(12, 2), nullable=False),
    )

    order: Order = Relationship(back_populates="items")
    product: Product = Relationship(back_populates="order_items")


class Shipment(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Shipment for an order."""

    __tablename__ = "shipments"

    order_id: UUID = Field(foreign_key="orders.id", nullable=False, index=True)
    carrier: str | None = Field(default=None, sa_column=Column(String(120), nullable=True))
    tracking_number: str | None = Field(
        default=None,
        sa_column=Column(String(120), nullable=True, unique=True, index=True),
    )
    status: ShipmentStatus = Field(
        default=ShipmentStatus.PENDING,
        sa_column=Column(Enum(ShipmentStatus, name="shipment_status"), nullable=False, index=True),
    )
    shipped_at: datetime | None = Field(default=None, nullable=True)
    delivered_at: datetime | None = Field(default=None, nullable=True)

    order: Order = Relationship(back_populates="shipments")


class SupportTicket(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Customer support ticket."""

    __tablename__ = "support_tickets"

    ticket_number: str = Field(
        sa_column=Column(String(64), nullable=False, unique=True, index=True)
    )
    title: str = Field(sa_column=Column(String(255), nullable=False, index=True))
    description: str = Field(sa_column=Column(Text, nullable=False))
    priority: TicketPriority = Field(
        default=TicketPriority.MEDIUM,
        sa_column=Column(Enum(TicketPriority, name="ticket_priority"), nullable=False, index=True),
    )
    status: TicketStatus = Field(
        default=TicketStatus.OPEN,
        sa_column=Column(Enum(TicketStatus, name="ticket_status"), nullable=False, index=True),
    )
    category: TicketCategory = Field(
        default=TicketCategory.GENERAL,
        sa_column=Column(Enum(TicketCategory, name="ticket_category"), nullable=False, index=True),
    )
    customer_id: UUID = Field(foreign_key="customers.id", nullable=False, index=True)
    assigned_user_id: UUID | None = Field(default=None, foreign_key="users.id", index=True)
    assigned_agent_id: UUID | None = Field(
        default=None,
        foreign_key="support_agents.id",
        index=True,
    )
    resolved_at: datetime | None = Field(default=None, nullable=True)
    closed_at: datetime | None = Field(default=None, nullable=True)

    customer: Customer = Relationship(back_populates="tickets")
    assigned_agent: "SupportAgent" = Relationship(back_populates="tickets")
    conversations: list["Conversation"] = Relationship(back_populates="ticket")
    attachments: list["Attachment"] = Relationship(back_populates="ticket")


class Conversation(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Conversation associated with a support ticket."""

    __tablename__ = "conversations"

    ticket_id: UUID = Field(foreign_key="support_tickets.id", nullable=False, index=True)
    customer_id: UUID = Field(foreign_key="customers.id", nullable=False, index=True)
    status: ConversationStatus = Field(
        default=ConversationStatus.OPEN,
        sa_column=Column(
            Enum(ConversationStatus, name="conversation_status"),
            nullable=False,
            index=True,
        ),
    )
    started_at: datetime = Field(default_factory=utc_now, nullable=False, index=True)
    ended_at: datetime | None = Field(default=None, nullable=True)

    ticket: SupportTicket = Relationship(back_populates="conversations")
    customer: Customer = Relationship(back_populates="conversations")
    messages: list["Message"] = Relationship(back_populates="conversation")


class Message(UUIDPrimaryKeyMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Message in a conversation."""

    __tablename__ = "messages"

    conversation_id: UUID = Field(foreign_key="conversations.id", nullable=False, index=True)
    sender_type: SenderType = Field(
        sa_column=Column(Enum(SenderType, name="sender_type"), nullable=False, index=True),
    )
    message_type: MessageType = Field(
        default=MessageType.TEXT,
        sa_column=Column(Enum(MessageType, name="message_type"), nullable=False, index=True),
    )
    content: str = Field(sa_column=Column(Text, nullable=False))
    attachments: list[dict[str, str]] = Field(
        default_factory=list,
        sa_column=Column(JSON, nullable=False),
    )
    created_at: datetime = Field(default_factory=utc_now, nullable=False, index=True)

    conversation: Conversation = Relationship(back_populates="messages")
    attachment_records: list["Attachment"] = Relationship(back_populates="message")


class KnowledgeArticle(
    UUIDPrimaryKeyMixin,
    CreatedAtMixin,
    UpdatedAtMixin,
    BaseSQLModel,
    table=True,
):
    """Knowledge base article."""

    __tablename__ = "knowledge_articles"

    title: str = Field(sa_column=Column(String(255), nullable=False, unique=True, index=True))
    content: str = Field(sa_column=Column(Text, nullable=False))
    summary: str = Field(default="", sa_column=Column(Text, nullable=False))
    category: str = Field(
        default="general",
        sa_column=Column(String(120), nullable=False, index=True),
    )
    tags: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    status: KnowledgeArticleStatus = Field(
        default=KnowledgeArticleStatus.DRAFT,
        sa_column=Column(
            Enum(KnowledgeArticleStatus, name="knowledge_article_status"),
            nullable=False,
            index=True,
        ),
    )
    author_id: UUID | None = Field(default=None, foreign_key="users.id", index=True)

    attachments: list["Attachment"] = Relationship(back_populates="knowledge_article")


class Attachment(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """File attachment associated with supported domain entities."""

    __tablename__ = "attachments"

    owner_type: AttachmentOwnerType = Field(
        sa_column=Column(Enum(AttachmentOwnerType, name="attachment_owner_type"), nullable=False),
    )
    ticket_id: UUID | None = Field(default=None, foreign_key="support_tickets.id", index=True)
    message_id: UUID | None = Field(default=None, foreign_key="messages.id", index=True)
    knowledge_article_id: UUID | None = Field(
        default=None,
        foreign_key="knowledge_articles.id",
        index=True,
    )
    file_name: str = Field(sa_column=Column(String(255), nullable=False))
    content_type: str = Field(sa_column=Column(String(120), nullable=False))
    storage_url: str = Field(sa_column=Column(String(2048), nullable=False))
    size_bytes: int = Field(default=0, nullable=False)

    ticket: SupportTicket | None = Relationship(back_populates="attachments")
    message: Message | None = Relationship(back_populates="attachment_records")
    knowledge_article: KnowledgeArticle | None = Relationship(back_populates="attachments")
