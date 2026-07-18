"""Customer business logic layer."""

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.customers.models import Customer, CustomerStatus
from app.customers.repository import CustomerRepository
from app.customers.schemas import CustomerCreate, CustomerUpdate


class CustomerNotFoundError(Exception):
    """Raised when a customer does not exist."""


class DuplicateEmailError(Exception):
    """Raised when email is already in use."""


class InvalidPhoneError(Exception):
    """Raised when phone number format is invalid."""


class CustomerService:
    """Customer management service."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize service dependencies."""
        self.session = session
        self.repository = CustomerRepository(session)

    def _generate_customer_number(self, customer_id: UUID) -> str:
        """Generate customer number from customer ID.

        Format: CUS-YYYY-XXXXXX
        """
        customer_id_str = str(customer_id).replace("-", "").upper()[:6]
        return f"CUS-2026-{customer_id_str.zfill(6)}"

    def _validate_phone(self, phone: str | None) -> bool:
        """Validate phone number format."""
        if phone is None:
            return True
        # Basic validation: at least 10 digits
        digits = "".join(c for c in phone if c.isdigit())
        return len(digits) >= 10

    async def _validate_unique_email(self, email: str, exclude_id: UUID | None = None) -> bool:
        """Check if email is unique."""
        existing = await self.repository.get_customer_by_email(email)
        if existing is None:
            return True
        return exclude_id is not None and existing.id == exclude_id

    async def create_customer(self, payload: CustomerCreate) -> Customer:
        """Create a customer after validation."""
        # Validate email uniqueness
        if not await self._validate_unique_email(payload.email):
            raise DuplicateEmailError(f"Email {payload.email} is already in use.")

        # Validate phone if provided
        if payload.phone and not self._validate_phone(payload.phone):
            raise InvalidPhoneError("Phone number must contain at least 10 digits.")

        customer = await self.repository.create_customer(payload)
        await self.session.commit()
        await self.session.refresh(customer)
        return customer

    async def get_customer(self, customer_id: UUID) -> Customer:
        """Return a customer or raise not found error."""
        customer = await self.repository.get_customer(customer_id)
        if not customer:
            raise CustomerNotFoundError(f"Customer {customer_id} not found.")
        return customer

    async def update_customer(self, customer_id: UUID, payload: CustomerUpdate) -> Customer:
        """Update a customer."""
        await self.get_customer(customer_id)

        # If email is being changed, validate uniqueness
        # (Note: email is not in the update payload, so this is for future extension)

        # Validate phone if provided
        if payload.phone and not self._validate_phone(payload.phone):
            raise InvalidPhoneError("Phone number must contain at least 10 digits.")

        updated = await self.repository.update_customer(customer_id, payload)
        if not updated:
            raise CustomerNotFoundError(f"Customer {customer_id} not found.")

        await self.session.commit()
        await self.session.refresh(updated)
        return updated

    async def delete_customer(self, customer_id: UUID) -> None:
        """Delete a customer."""
        await self.get_customer(customer_id)
        success = await self.repository.delete_customer(customer_id)
        if not success:
            raise CustomerNotFoundError(f"Customer {customer_id} not found.")
        await self.session.commit()

    async def list_customers(
        self,
        *,
        page: int,
        page_size: int,
        status: CustomerStatus | None = None,
        company: str | None = None,
    ) -> tuple[list[Customer], int]:
        """List customers with optional filters and pagination."""
        customers, total = await self.repository.list_customers(
            page=page,
            page_size=page_size,
            status=status,
            company=company,
        )
        return list(customers), total

    async def search_customers(
        self,
        *,
        name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        page: int,
        page_size: int,
    ) -> tuple[list[Customer], int]:
        """Search for customers."""
        customers, total = await self.repository.search_customers(
            name=name,
            email=email,
            phone=phone,
            page=page,
            page_size=page_size,
        )
        return list(customers), total

    def format_customer_response(self, customer: Customer) -> dict[str, Any]:
        """Format customer for API response with customer_number."""
        return {
            "id": customer.id,
            "customer_number": self._generate_customer_number(customer.id),
            "first_name": customer.full_name.split()[0] if customer.full_name else "",
            "last_name": " ".join(customer.full_name.split()[1:])
            if len(customer.full_name.split()) > 1
            else "",
            "email": customer.email,
            "phone": customer.phone_number,
            "company": customer.company_name,
            "status": customer.status.value
            if hasattr(customer.status, "value")
            else str(customer.status),
            "created_at": customer.created_at,
            "updated_at": customer.updated_at,
        }
