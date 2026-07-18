"""Customer data access layer."""

from collections.abc import Sequence
from typing import Any, cast
from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import select

from app.customers.models import Customer, CustomerStatus
from app.customers.schemas import CustomerCreate, CustomerUpdate


class CustomerRepository:
    """Repository for customer data access."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        self.session = session

    async def create_customer(self, payload: CustomerCreate) -> Customer:
        """Create a customer."""
        full_name = f"{payload.first_name} {payload.last_name}"
        customer = Customer(
            email=payload.email,
            full_name=full_name,
            phone_number=payload.phone,
            company_name=payload.company,
            status=CustomerStatus.ACTIVE,
        )
        self.session.add(customer)
        await self.session.flush()
        await self.session.refresh(customer)
        return customer

    async def get_customer(self, customer_id: UUID) -> Customer | None:
        """Return a customer by ID."""
        return await self.session.get(Customer, customer_id)

    async def get_customer_by_email(self, email: str) -> Customer | None:
        """Return a customer by email."""
        statement = select(Customer).where(Customer.email == email)
        result = await self.session.execute(statement)
        return result.scalars().first()

    async def update_customer(self, customer_id: UUID, payload: CustomerUpdate) -> Customer | None:
        """Update a customer."""
        customer = await self.get_customer(customer_id)
        if not customer:
            return None

        if payload.first_name or payload.last_name:
            first_name = payload.first_name or customer.full_name.split()[0]
            last_name = payload.last_name or (
                customer.full_name.split()[1] if len(customer.full_name.split()) > 1 else ""
            )
            customer.full_name = f"{first_name} {last_name}".strip()

        if payload.phone is not None:
            customer.phone_number = payload.phone
        if payload.company is not None:
            customer.company_name = payload.company

        self.session.add(customer)
        await self.session.flush()
        await self.session.refresh(customer)
        return customer

    async def delete_customer(self, customer_id: UUID) -> bool:
        """Delete a customer."""
        customer = await self.get_customer(customer_id)
        if not customer:
            return False
        await self.session.delete(customer)
        await self.session.flush()
        return True

    async def list_customers(
        self,
        *,
        page: int,
        page_size: int,
        status: CustomerStatus | None = None,
        company: str | None = None,
    ) -> tuple[Sequence[Customer], int]:
        """Return filtered and paginated customers."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size

        statement = select(Customer)
        count_statement = select(func.count()).select_from(Customer)

        filters: list[ColumnElement[bool]] = []
        if status:
            filters.append(cast(ColumnElement[bool], Customer.status == status))
        if company:
            company_column = cast(ColumnElement[str], Customer.company_name)
            filters.append(company_column.ilike(f"%{company}%"))

        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        created_at_column = cast(ColumnElement[Any], Customer.created_at)
        statement = (
            statement.order_by(created_at_column.desc()).offset(offset).limit(safe_page_size)
        )

        result = await self.session.execute(statement)
        total_result = await self.session.execute(count_statement)
        return result.scalars().all(), int(total_result.scalar_one())

    async def search_customers(
        self,
        *,
        name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        page: int,
        page_size: int,
    ) -> tuple[Sequence[Customer], int]:
        """Search for customers by name, email, or phone."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size

        statement = select(Customer)
        count_statement = select(func.count()).select_from(Customer)

        filters: list[ColumnElement[bool]] = []
        if name:
            full_name_column = cast(ColumnElement[str], Customer.full_name)
            filters.append(full_name_column.ilike(f"%{name}%"))
        if email:
            email_column = cast(ColumnElement[str], Customer.email)
            filters.append(email_column.ilike(f"%{email}%"))
        if phone:
            phone_column = cast(ColumnElement[str], Customer.phone_number)
            filters.append(phone_column.ilike(f"%{phone}%"))

        if not filters:
            # Return empty if no search criteria provided
            return [], 0

        where_clause = or_(*filters)
        statement = statement.where(where_clause)
        count_statement = count_statement.where(where_clause)

        created_at_column = cast(ColumnElement[Any], Customer.created_at)
        statement = (
            statement.order_by(created_at_column.desc()).offset(offset).limit(safe_page_size)
        )

        result = await self.session.execute(statement)
        total_result = await self.session.execute(count_statement)
        return result.scalars().all(), int(total_result.scalar_one())

    async def get_customer_count(self) -> int:
        """Get total customer count."""
        statement = select(func.count()).select_from(Customer)
        result = await self.session.execute(statement)
        return int(result.scalar_one())
