"""Customer module unit tests."""

from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.customers.models import CustomerStatus
from app.customers.repository import CustomerRepository
from app.customers.schemas import CustomerCreate, CustomerUpdate
from app.customers.service import (
    CustomerNotFoundError,
    CustomerService,
    DuplicateEmailError,
    InvalidPhoneError,
)


class TestCustomerRepository:
    """Tests for CustomerRepository."""

    @pytest.mark.asyncio
    async def test_create_customer(self, session: AsyncSession) -> None:
        """Test creating a customer."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="+1234567890",
            company="Acme Inc",
        )

        customer = await repo.create_customer(payload)

        assert customer.id is not None
        assert customer.full_name == "John Doe"
        assert customer.email == "john@example.com"
        assert customer.phone_number == "+1234567890"
        assert customer.company_name == "Acme Inc"
        assert customer.status == CustomerStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_get_customer(self, session: AsyncSession) -> None:
        """Test retrieving a customer."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com",
        )

        created = await repo.create_customer(payload)
        retrieved = await repo.get_customer(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.email == "jane@example.com"

    @pytest.mark.asyncio
    async def test_get_customer_by_email(self, session: AsyncSession) -> None:
        """Test retrieving a customer by email."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(
            first_name="Bob",
            last_name="Johnson",
            email="bob@example.com",
        )

        created = await repo.create_customer(payload)
        retrieved = await repo.get_customer_by_email("bob@example.com")

        assert retrieved is not None
        assert retrieved.id == created.id

    @pytest.mark.asyncio
    async def test_get_customer_not_found(self, session: AsyncSession) -> None:
        """Test retrieving non-existent customer."""
        repo = CustomerRepository(session)
        customer_id = uuid4()

        retrieved = await repo.get_customer(customer_id)

        assert retrieved is None

    @pytest.mark.asyncio
    async def test_update_customer(self, session: AsyncSession) -> None:
        """Test updating a customer."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(
            first_name="Alice",
            last_name="Brown",
            email="alice@example.com",
            phone="+1111111111",
        )

        created = await repo.create_customer(payload)
        update_payload = CustomerUpdate(
            first_name="Alicia",
            phone="+2222222222",
        )

        updated = await repo.update_customer(created.id, update_payload)

        assert updated is not None
        assert "Alicia" in updated.full_name
        assert updated.phone_number == "+2222222222"

    @pytest.mark.asyncio
    async def test_delete_customer(self, session: AsyncSession) -> None:
        """Test deleting a customer."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(
            first_name="Charlie",
            last_name="Davis",
            email="charlie@example.com",
        )

        created = await repo.create_customer(payload)
        success = await repo.delete_customer(created.id)

        assert success is True
        retrieved = await repo.get_customer(created.id)
        assert retrieved is None

    @pytest.mark.asyncio
    async def test_list_customers(self, session: AsyncSession) -> None:
        """Test listing customers with pagination."""
        repo = CustomerRepository(session)

        # Create multiple customers
        for i in range(5):
            payload = CustomerCreate(
                first_name=f"Customer{i}",
                last_name="Test",
                email=f"customer{i}@example.com",
            )
            await repo.create_customer(payload)

        customers, total = await repo.list_customers(page=1, page_size=10)

        assert total >= 5
        assert len(customers) >= 5

    @pytest.mark.asyncio
    async def test_search_customers(self, session: AsyncSession) -> None:
        """Test searching customers."""
        repo = CustomerRepository(session)

        payload = CustomerCreate(
            first_name="Search",
            last_name="Test",
            email="search@example.com",
            phone="+5555555555",
        )
        await repo.create_customer(payload)

        # Search by name
        results, total = await repo.search_customers(name="Search", page=1, page_size=10)
        assert total > 0

        # Search by email
        results, total = await repo.search_customers(
            email="search@example.com", page=1, page_size=10
        )
        assert total > 0

        # Search by phone
        results, total = await repo.search_customers(phone="5555555555", page=1, page_size=10)
        assert total > 0


class TestCustomerService:
    """Tests for CustomerService."""

    @pytest.mark.asyncio
    async def test_create_customer_success(self, session: AsyncSession) -> None:
        """Test successful customer creation."""
        service = CustomerService(session)
        payload = CustomerCreate(
            first_name="Test",
            last_name="User",
            email="test@example.com",
            phone="+1234567890",
        )

        customer = await service.create_customer(payload)

        assert customer.id is not None
        assert customer.email == "test@example.com"

    @pytest.mark.asyncio
    async def test_create_customer_duplicate_email(self, session: AsyncSession) -> None:
        """Test duplicate email validation."""
        service = CustomerService(session)
        payload = CustomerCreate(
            first_name="User",
            last_name="One",
            email="duplicate@example.com",
        )

        await service.create_customer(payload)

        with pytest.raises(DuplicateEmailError):
            await service.create_customer(payload)

    @pytest.mark.asyncio
    async def test_create_customer_invalid_phone(self, session: AsyncSession) -> None:
        """Test invalid phone validation."""
        service = CustomerService(session)
        payload = CustomerCreate(
            first_name="User",
            last_name="Test",
            email="phone@example.com",
            phone="123",  # Too short
        )

        with pytest.raises(InvalidPhoneError):
            await service.create_customer(payload)

    @pytest.mark.asyncio
    async def test_get_customer_not_found(self, session: AsyncSession) -> None:
        """Test getting non-existent customer."""
        service = CustomerService(session)
        customer_id = uuid4()

        with pytest.raises(CustomerNotFoundError):
            await service.get_customer(customer_id)

    @pytest.mark.asyncio
    async def test_generate_customer_number(self, session: AsyncSession) -> None:
        """Test customer number generation."""
        service = CustomerService(session)
        customer_id = uuid4()

        customer_number = service._generate_customer_number(customer_id)

        assert customer_number.startswith("CUS-2026-")
        assert len(customer_number) == 15  # CUS-2026-XXXXXX

    @pytest.mark.asyncio
    async def test_validate_phone_valid(self, session: AsyncSession) -> None:
        """Test valid phone validation."""
        service = CustomerService(session)

        assert service._validate_phone("+1234567890") is True
        assert service._validate_phone("1234567890") is True
        assert service._validate_phone(None) is True

    @pytest.mark.asyncio
    async def test_validate_phone_invalid(self, session: AsyncSession) -> None:
        """Test invalid phone validation."""
        service = CustomerService(session)

        assert service._validate_phone("123") is False
        assert service._validate_phone("abc") is False

    @pytest.mark.asyncio
    async def test_format_customer_response(self, session: AsyncSession) -> None:
        """Test customer response formatting."""
        service = CustomerService(session)
        payload = CustomerCreate(
            first_name="Format",
            last_name="Test",
            email="format@example.com",
        )

        customer = await service.create_customer(payload)
        formatted = service.format_customer_response(customer)

        assert formatted["id"] == customer.id
        assert formatted["customer_number"].startswith("CUS-2026-")
        assert formatted["first_name"] == "Format"
        assert formatted["last_name"] == "Test"
        assert formatted["email"] == "format@example.com"
