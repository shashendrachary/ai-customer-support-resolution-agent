from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.models import (
    ConversationStatus,
    CustomerStatus,
    KnowledgeArticleStatus,
    MessageType,
    OrderStatus,
    ProductStatus,
    SenderType,
    ShipmentStatus,
    TicketCategory,
    TicketPriority,
    TicketStatus,
)


class BaseReadSchema(BaseModel):
    """Base read schema for domain entities."""

    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CustomerCreate(BaseModel):
    """Customer creation schema."""

    customer_number: str = Field(min_length=1, max_length=32)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    company: str | None = Field(default=None, max_length=200)
    status: CustomerStatus = CustomerStatus.ACTIVE


class CustomerUpdate(BaseModel):
    """Customer update schema."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)
    company: str | None = Field(default=None, max_length=200)
    status: CustomerStatus | None = None


class CustomerRead(BaseReadSchema):
    """Customer read schema."""

    customer_number: str
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None
    company: str | None
    status: CustomerStatus


class ProductCreate(BaseModel):
    """Product creation schema."""

    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    unit_price: Decimal = Field(ge=0)
    status: ProductStatus = ProductStatus.ACTIVE


class ProductUpdate(BaseModel):
    """Product update schema."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    unit_price: Decimal | None = Field(default=None, ge=0)
    status: ProductStatus | None = None


class ProductRead(BaseReadSchema):
    """Product read schema."""

    sku: str
    name: str
    description: str | None
    unit_price: Decimal
    status: ProductStatus


class OrderCreate(BaseModel):
    """Order creation schema."""

    order_number: str = Field(min_length=1, max_length=64)
    customer_id: UUID
    status: OrderStatus = OrderStatus.PENDING
    total_amount: Decimal = Field(default=Decimal("0.00"), ge=0)


class OrderUpdate(BaseModel):
    """Order update schema."""

    status: OrderStatus | None = None
    total_amount: Decimal | None = Field(default=None, ge=0)


class OrderRead(BaseReadSchema):
    """Order read schema."""

    order_number: str
    customer_id: UUID
    status: OrderStatus
    total_amount: Decimal


class OrderItemCreate(BaseModel):
    """Order item creation schema."""

    order_id: UUID
    product_id: UUID
    quantity: int = Field(ge=1)
    unit_price: Decimal = Field(ge=0)


class OrderItemUpdate(BaseModel):
    """Order item update schema."""

    quantity: int | None = Field(default=None, ge=1)
    unit_price: Decimal | None = Field(default=None, ge=0)


class OrderItemRead(BaseReadSchema):
    """Order item read schema."""

    order_id: UUID
    product_id: UUID
    quantity: int
    unit_price: Decimal


class ShipmentCreate(BaseModel):
    """Shipment creation schema."""

    order_id: UUID
    carrier: str | None = Field(default=None, max_length=120)
    tracking_number: str | None = Field(default=None, max_length=120)
    status: ShipmentStatus = ShipmentStatus.PENDING
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None


class ShipmentUpdate(BaseModel):
    """Shipment update schema."""

    carrier: str | None = Field(default=None, max_length=120)
    tracking_number: str | None = Field(default=None, max_length=120)
    status: ShipmentStatus | None = None
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None


class ShipmentRead(BaseReadSchema):
    """Shipment read schema."""

    order_id: UUID
    carrier: str | None
    tracking_number: str | None
    status: ShipmentStatus
    shipped_at: datetime | None
    delivered_at: datetime | None


class SupportTicketCreate(BaseModel):
    """Support ticket creation schema."""

    ticket_number: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1)
    priority: TicketPriority = TicketPriority.MEDIUM
    status: TicketStatus = TicketStatus.OPEN
    category: TicketCategory = TicketCategory.GENERAL
    customer_id: UUID
    assigned_user_id: UUID | None = None
    assigned_agent_id: UUID | None = None


class SupportTicketUpdate(BaseModel):
    """Support ticket update schema."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, min_length=1)
    priority: TicketPriority | None = None
    status: TicketStatus | None = None
    category: TicketCategory | None = None
    assigned_user_id: UUID | None = None
    assigned_agent_id: UUID | None = None


class SupportTicketRead(BaseReadSchema):
    """Support ticket read schema."""

    ticket_number: str
    title: str
    description: str
    priority: TicketPriority
    status: TicketStatus
    category: TicketCategory
    customer_id: UUID
    assigned_user_id: UUID | None
    assigned_agent_id: UUID | None
    resolved_at: datetime | None
    closed_at: datetime | None


class ConversationCreate(BaseModel):
    """Conversation creation schema."""

    ticket_id: UUID
    customer_id: UUID
    started_at: datetime | None = None
    ended_at: datetime | None = None


class ConversationUpdate(BaseModel):
    """Conversation update schema."""

    ended_at: datetime | None = None


class ConversationRead(BaseReadSchema):
    """Conversation read schema."""

    ticket_id: UUID
    customer_id: UUID
    status: ConversationStatus
    started_at: datetime
    ended_at: datetime | None


class MessageCreate(BaseModel):
    """Message creation schema."""

    conversation_id: UUID
    sender_type: SenderType
    message_type: MessageType = MessageType.TEXT
    content: str = Field(min_length=1)
    attachments: list[dict[str, str]] = Field(default_factory=list)


class MessageUpdate(BaseModel):
    """Message update schema."""

    content: str | None = Field(default=None, min_length=1)


class MessageRead(BaseModel):
    """Message read schema."""

    id: UUID
    conversation_id: UUID
    sender_type: SenderType
    message_type: MessageType
    content: str
    attachments: list[dict[str, str]]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KnowledgeArticleCreate(BaseModel):
    """Knowledge article creation schema."""

    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    summary: str | None = None
    category: str = Field(default="general", min_length=1, max_length=120)
    tags: list[str] = Field(default_factory=list)
    status: KnowledgeArticleStatus = KnowledgeArticleStatus.DRAFT
    author_id: UUID | None = None


class KnowledgeArticleUpdate(BaseModel):
    """Knowledge article update schema."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None, min_length=1)
    summary: str | None = None
    category: str | None = Field(default=None, min_length=1, max_length=120)
    tags: list[str] | None = None
    status: KnowledgeArticleStatus | None = None
    author_id: UUID | None = None


class KnowledgeArticleRead(BaseReadSchema):
    """Knowledge article read schema."""

    title: str
    content: str
    summary: str
    category: str
    tags: list[str]
    status: KnowledgeArticleStatus
    author_id: UUID | None


class AttachmentCreate(BaseModel):
    """Attachment creation schema."""

    ticket_id: UUID | None = None
    conversation_id: UUID | None = None
    knowledge_article_id: UUID | None = None
    file_name: str = Field(min_length=1, max_length=255)
    original_name: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=1, max_length=120)
    file_size: int = Field(default=0, ge=0)
    storage_path: str = Field(min_length=1, max_length=2048)
    uploaded_by: str | None = Field(default=None, max_length=120)


class AttachmentUpdate(BaseModel):
    """Attachment update schema."""

    file_name: str | None = Field(default=None, min_length=1, max_length=255)
    original_name: str | None = Field(default=None, min_length=1, max_length=255)
    mime_type: str | None = Field(default=None, min_length=1, max_length=120)
    file_size: int | None = Field(default=None, ge=0)
    storage_path: str | None = Field(default=None, min_length=1, max_length=2048)
    uploaded_by: str | None = Field(default=None, max_length=120)


class AttachmentRead(BaseModel):
    """Attachment read schema."""

    id: UUID
    created_at: datetime
    ticket_id: UUID | None
    conversation_id: UUID | None
    knowledge_article_id: UUID | None
    file_name: str
    original_name: str
    mime_type: str
    file_size: int
    storage_path: str
    uploaded_by: str | None

    model_config = ConfigDict(from_attributes=True)
