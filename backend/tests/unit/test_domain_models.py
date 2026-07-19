from collections.abc import AsyncIterator
from decimal import Decimal

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncEngine

from app.auth.models import User  # noqa: F401
from app.db.database import dispose_database
from app.db.session import create_session_factory
from app.domain.models import (
    Attachment,
    Conversation,
    Customer,
    CustomerStatus,
    KnowledgeArticle,
    KnowledgeArticleStatus,
    Message,
    Order,
    OrderItem,
    OrderStatus,
    Product,
    ProductStatus,
    SenderType,
    Shipment,
    ShipmentStatus,
    SupportTicket,
    TicketCategory,
    TicketPriority,
    TicketStatus,
)
from app.domain.repositories import (
    AttachmentRepository,
    ConversationRepository,
    CustomerRepository,
    KnowledgeArticleRepository,
    MessageRepository,
    OrderItemRepository,
    OrderRepository,
    ProductRepository,
    ShipmentRepository,
    SupportTicketRepository,
)
from tests.unit.support import create_initialized_sqlite_engine


@pytest_asyncio.fixture()
async def domain_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated async database engine for domain model tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest.mark.asyncio()
async def test_domain_models_persist_with_relationship_keys(domain_engine: AsyncEngine) -> None:
    """Domain models should persist with expected foreign key relationships."""
    session_factory = create_session_factory(domain_engine)

    async with session_factory() as session:
        customers = CustomerRepository(session)
        products = ProductRepository(session)
        orders = OrderRepository(session)
        order_items = OrderItemRepository(session)
        shipments = ShipmentRepository(session)
        tickets = SupportTicketRepository(session)
        conversations = ConversationRepository(session)
        messages = MessageRepository(session)
        articles = KnowledgeArticleRepository(session)
        attachments = AttachmentRepository(session)

        customer = await customers.create(
            Customer(
                customer_number="CUS-2026-000001",
                first_name="Example",
                last_name="Customer",
                email="customer@example.com",
                status=CustomerStatus.ACTIVE,
            )
        )
        product = await products.create(
            Product(
                sku="SKU-001",
                name="Example Product",
                unit_price=Decimal("19.99"),
                status=ProductStatus.ACTIVE,
            )
        )
        order = await orders.create(
            Order(
                order_number="ORD-001",
                customer_id=customer.id,
                status=OrderStatus.PAID,
                total_amount=Decimal("19.99"),
            )
        )
        item = await order_items.create(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=1,
                unit_price=Decimal("19.99"),
            )
        )
        shipment = await shipments.create(
            Shipment(
                order_id=order.id,
                carrier="Carrier",
                tracking_number="TRACK-001",
                status=ShipmentStatus.PENDING,
            )
        )
        ticket = await tickets.create(
            SupportTicket(
                ticket_number="TCK-001",
                title="Example ticket",
                description="A support ticket.",
                priority=TicketPriority.HIGH,
                status=TicketStatus.OPEN,
                category=TicketCategory.TECHNICAL,
                customer_id=customer.id,
            )
        )
        conversation = await conversations.create(
            Conversation(ticket_id=ticket.id, customer_id=customer.id)
        )
        message = await messages.create(
            Message(
                conversation_id=conversation.id,
                sender_type=SenderType.CUSTOMER,
                content="I need help.",
            )
        )
        article = await articles.create(
            KnowledgeArticle(
                title="Example article",
                content="Troubleshooting content.",
                tags=["support", "setup"],
                status=KnowledgeArticleStatus.DRAFT,
            )
        )
        attachment = await attachments.create(
            Attachment(
                conversation_id=conversation.id,
                file_name="screenshot.png",
                original_name="screenshot.png",
                mime_type="image/png",
                storage_path="storage/attachments/screenshot.png",
                file_size=128,
                uploaded_by="customer",
            )
        )
        await session.commit()

        assert item.order_id == order.id
        assert item.product_id == product.id
        assert shipment.order_id == order.id
        assert ticket.customer_id == customer.id
        assert conversation.ticket_id == ticket.id
        assert conversation.customer_id == customer.id
        assert message.conversation_id == conversation.id
        assert article.tags == ["support", "setup"]
        assert attachment.conversation_id == conversation.id


def test_domain_model_tables_are_named() -> None:
    """Domain models should expose stable database table names."""
    assert Customer.__tablename__ == "customers"
    assert Product.__tablename__ == "products"
    assert Order.__tablename__ == "orders"
    assert OrderItem.__tablename__ == "order_items"
    assert Shipment.__tablename__ == "shipments"
    assert SupportTicket.__tablename__ == "support_tickets"
    assert Conversation.__tablename__ == "conversations"
    assert Message.__tablename__ == "messages"
    assert KnowledgeArticle.__tablename__ == "knowledge_articles"
    assert Attachment.__tablename__ == "attachments"


def test_support_ticket_required_fields_and_defaults() -> None:
    """Support ticket model should include required fields and safe defaults."""
    customer = Customer(
        customer_number="CUS-2026-000002",
        first_name="Ticket",
        last_name="Customer",
        email="ticket@example.com",
    )
    ticket = SupportTicket(
        ticket_number="TCK-DEFAULT",
        title="Default ticket",
        description="Default description.",
        customer_id=customer.id,
    )

    assert ticket.priority == TicketPriority.MEDIUM
    assert ticket.status == TicketStatus.OPEN
    assert ticket.category == TicketCategory.GENERAL
    assert ticket.created_at is not None
    assert ticket.updated_at is not None
