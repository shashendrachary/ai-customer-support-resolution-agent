"""Customer module unit tests."""

from collections.abc import AsyncIterator
from typing import Any, cast
from uuid import uuid4

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.customers.models import CustomerStatus
from app.customers.repository import CustomerRepository
from app.customers.schemas import CustomerCreate, CustomerUpdate
from app.customers.service import (
    CustomerNotFoundError,
    CustomerService,
    DuplicateEmailError,
    DuplicatePhoneError,
    InvalidPhoneError,
)
from app.db.database import dispose_database
from app.db.session import get_session
from app.main import create_app
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


@pytest_asyncio.fixture()
async def customer_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated database for customer API tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest_asyncio.fixture()
async def client(customer_engine: AsyncEngine) -> AsyncIterator[TestClient]:
    """Create a test client with an isolated database dependency."""
    session_factory = async_sessionmaker(customer_engine, expire_on_commit=False)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app = create_app(make_sqlite_settings())
    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def create_customer(client: TestClient, email: str = "api@example.com") -> dict[str, Any]:
    """Create a customer through the API."""
    response = client.post(
        "/api/v1/customers",
        json={
            "first_name": "Api",
            "last_name": "Customer",
            "email": email,
            "phone": "+15555550001",
            "company": "Acme Inc",
        },
    )
    assert response.status_code == 201
    return cast(dict[str, Any], response.json())


class TestCustomerRepository:
    """Tests for CustomerRepository."""

    @pytest.mark.asyncio()
    async def test_create_customer(self, session: AsyncSession) -> None:
        """Create should persist requested CRM fields."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="+1234567890",
            company="Acme Inc",
        )

        customer = await repo.create_customer(payload, customer_number="CUS-2026-000001")

        assert customer.id is not None
        assert customer.customer_number == "CUS-2026-000001"
        assert customer.first_name == "John"
        assert customer.last_name == "Doe"
        assert customer.email == "john@example.com"
        assert customer.phone == "+1234567890"
        assert customer.company == "Acme Inc"
        assert customer.status == CustomerStatus.ACTIVE

    @pytest.mark.asyncio()
    async def test_get_customer(self, session: AsyncSession) -> None:
        """Repository should retrieve a customer by ID."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(first_name="Jane", last_name="Smith", email="jane@example.com")

        created = await repo.create_customer(payload, customer_number="CUS-2026-000001")
        retrieved = await repo.get_customer(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.email == "jane@example.com"

    @pytest.mark.asyncio()
    async def test_get_customer_by_email_and_phone(self, session: AsyncSession) -> None:
        """Repository should retrieve customers by unique contact fields."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(
            first_name="Bob",
            last_name="Johnson",
            email="bob@example.com",
            phone="+19999999999",
        )

        created = await repo.create_customer(payload, customer_number="CUS-2026-000001")

        assert (await repo.get_customer_by_email("bob@example.com")) == created
        assert (await repo.get_customer_by_phone("+19999999999")) == created

    @pytest.mark.asyncio()
    async def test_get_customer_not_found(self, session: AsyncSession) -> None:
        """Repository should return None for unknown customers."""
        repo = CustomerRepository(session)

        assert await repo.get_customer(uuid4()) is None

    @pytest.mark.asyncio()
    async def test_update_customer(self, session: AsyncSession) -> None:
        """Repository should update mutable CRM fields."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(
            first_name="Alice",
            last_name="Brown",
            email="alice@example.com",
            phone="+1111111111",
        )
        created = await repo.create_customer(payload, customer_number="CUS-2026-000001")

        updated = await repo.update_customer(
            created.id,
            CustomerUpdate(first_name="Alicia", phone="+2222222222"),
        )

        assert updated is not None
        assert updated.first_name == "Alicia"
        assert updated.last_name == "Brown"
        assert updated.phone == "+2222222222"

    @pytest.mark.asyncio()
    async def test_delete_customer(self, session: AsyncSession) -> None:
        """Repository should delete a customer."""
        repo = CustomerRepository(session)
        payload = CustomerCreate(
            first_name="Charlie",
            last_name="Davis",
            email="charlie@example.com",
        )

        created = await repo.create_customer(payload, customer_number="CUS-2026-000001")

        assert await repo.delete_customer(created.id) is True
        assert await repo.get_customer(created.id) is None

    @pytest.mark.asyncio()
    async def test_list_customers(self, session: AsyncSession) -> None:
        """Repository list should support pagination and filters."""
        repo = CustomerRepository(session)
        for index in range(5):
            await repo.create_customer(
                CustomerCreate(
                    first_name=f"Customer{index}",
                    last_name="Test",
                    email=f"customer{index}@example.com",
                    company="Acme Inc",
                ),
                customer_number=f"CUS-2026-{index + 1:06d}",
            )

        customers, total = await repo.list_customers(
            page=1,
            page_size=2,
            company="Acme",
        )

        assert total == 5
        assert len(customers) == 2

    @pytest.mark.asyncio()
    async def test_search_customers(self, session: AsyncSession) -> None:
        """Repository search should match CRM fields."""
        repo = CustomerRepository(session)
        await repo.create_customer(
            CustomerCreate(
                first_name="Search",
                last_name="Target",
                email="search@example.com",
                phone="+5555555555",
                company="Search Co",
            ),
            customer_number="CUS-2026-000001",
        )

        _, first_name_total = await repo.search_customers(
            first_name="Search",
            page=1,
            page_size=10,
        )
        _, last_name_total = await repo.search_customers(
            last_name="Target",
            page=1,
            page_size=10,
        )
        _, email_total = await repo.search_customers(
            email="search@example.com",
            page=1,
            page_size=10,
        )
        _, phone_total = await repo.search_customers(phone="5555555555", page=1, page_size=10)
        _, company_total = await repo.search_customers(company="Search", page=1, page_size=10)

        assert first_name_total == 1
        assert last_name_total == 1
        assert email_total == 1
        assert phone_total == 1
        assert company_total == 1


class TestCustomerService:
    """Tests for CustomerService."""

    @pytest.mark.asyncio()
    async def test_create_customer_success_generates_customer_number(
        self,
        session: AsyncSession,
    ) -> None:
        """Service should generate the first sequential customer number."""
        service = CustomerService(session)
        payload = CustomerCreate(
            first_name="Test",
            last_name="User",
            email="test@example.com",
            phone="+1234567890",
        )

        customer = await service.create_customer(payload)

        assert customer.customer_number == "CUS-2026-000001"
        assert customer.email == "test@example.com"

    @pytest.mark.asyncio()
    async def test_customer_number_increments(self, session: AsyncSession) -> None:
        """Customer numbers should increment automatically."""
        service = CustomerService(session)

        first = await service.create_customer(
            CustomerCreate(first_name="One", last_name="User", email="one@example.com")
        )
        second = await service.create_customer(
            CustomerCreate(first_name="Two", last_name="User", email="two@example.com")
        )

        assert first.customer_number == "CUS-2026-000001"
        assert second.customer_number == "CUS-2026-000002"

    @pytest.mark.asyncio()
    async def test_create_customer_duplicate_email(self, session: AsyncSession) -> None:
        """Service should reject duplicate emails."""
        service = CustomerService(session)
        payload = CustomerCreate(
            first_name="User",
            last_name="One",
            email="duplicate@example.com",
        )

        await service.create_customer(payload)

        with pytest.raises(DuplicateEmailError):
            await service.create_customer(payload)

    @pytest.mark.asyncio()
    async def test_create_customer_duplicate_phone(self, session: AsyncSession) -> None:
        """Service should reject duplicate phones."""
        service = CustomerService(session)

        await service.create_customer(
            CustomerCreate(
                first_name="Phone",
                last_name="One",
                email="phone-one@example.com",
                phone="+15555550000",
            )
        )

        with pytest.raises(DuplicatePhoneError):
            await service.create_customer(
                CustomerCreate(
                    first_name="Phone",
                    last_name="Two",
                    email="phone-two@example.com",
                    phone="+15555550000",
                )
            )

    @pytest.mark.asyncio()
    async def test_create_customer_invalid_phone(self, session: AsyncSession) -> None:
        """Service should validate phone shape."""
        service = CustomerService(session)
        payload = CustomerCreate(
            first_name="User",
            last_name="Test",
            email="phone@example.com",
            phone="123",
        )

        with pytest.raises(InvalidPhoneError):
            await service.create_customer(payload)

    @pytest.mark.asyncio()
    async def test_get_customer_not_found(self, session: AsyncSession) -> None:
        """Service should raise when customer is missing."""
        service = CustomerService(session)

        with pytest.raises(CustomerNotFoundError):
            await service.get_customer(uuid4())

    @pytest.mark.asyncio()
    async def test_format_customer_response(self, session: AsyncSession) -> None:
        """Service should format API customer responses."""
        service = CustomerService(session)
        customer = await service.create_customer(
            CustomerCreate(
                first_name="Format",
                last_name="Test",
                email="format@example.com",
            )
        )

        formatted = service.format_customer_response(customer)

        assert formatted["id"] == customer.id
        assert formatted["customer_number"] == "CUS-2026-000001"
        assert formatted["first_name"] == "Format"
        assert formatted["last_name"] == "Test"
        assert formatted["email"] == "format@example.com"


def test_customer_create_endpoint(client: TestClient) -> None:
    """Create endpoint should return a CRM customer."""
    customer = create_customer(client)

    assert customer["customer_number"] == "CUS-2026-000001"
    assert customer["first_name"] == "Api"
    assert customer["status"] == "active"


def test_customer_list_and_filters(client: TestClient) -> None:
    """List endpoint should support filters and pagination."""
    create_customer(client, email="first@example.com")
    client.post(
        "/api/v1/customers",
        json={
            "first_name": "Second",
            "last_name": "Customer",
            "email": "second@example.com",
            "company": "Other Co",
        },
    )

    response = client.get("/api/v1/customers?company=Acme&page=1&page_size=1")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["company"] == "Acme Inc"


def test_customer_get_update_delete(client: TestClient) -> None:
    """Customer endpoints should support read, update, and delete."""
    customer = create_customer(client)

    get_response = client.get(f"/api/v1/customers/{customer['id']}")
    update_response = client.patch(
        f"/api/v1/customers/{customer['id']}",
        json={"first_name": "Updated", "status": "inactive"},
    )
    delete_response = client.delete(f"/api/v1/customers/{customer['id']}")
    missing_response = client.get(f"/api/v1/customers/{customer['id']}")

    assert get_response.status_code == 200
    assert update_response.status_code == 200
    assert update_response.json()["first_name"] == "Updated"
    assert update_response.json()["status"] == "inactive"
    assert delete_response.status_code == 204
    assert missing_response.status_code == 404


def test_customer_search_endpoint(client: TestClient) -> None:
    """Search endpoint should match first name, last name, email, phone, and company."""
    create_customer(client)

    response = client.get("/api/v1/customers/search?first_name=Api")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["email"] == "api@example.com"


def test_customer_duplicate_phone_endpoint(client: TestClient) -> None:
    """Create endpoint should reject duplicate phones."""
    create_customer(client)
    response = client.post(
        "/api/v1/customers",
        json={
            "first_name": "Duplicate",
            "last_name": "Phone",
            "email": "duplicate-phone@example.com",
            "phone": "+15555550001",
        },
    )

    assert response.status_code == 409
