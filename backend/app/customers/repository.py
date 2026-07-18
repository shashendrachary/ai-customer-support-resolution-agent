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

    async def create_customer(
        self,
        payload: CustomerCreate,
        *,
        customer_number: str,
    ) -> Customer:
        """Create a customer."""
        customer = Customer(
            customer_number=customer_number,
            first_name=payload.first_name,
            last_name=payload.last_name,
            email=str(payload.email).lower(),
            phone=payload.phone,
            company=payload.company,
            status=payload.status,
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
        email_column = cast(ColumnElement[str], Customer.email)
        statement = select(Customer).where(email_column == email.lower())
        result = await self.session.execute(statement)
        return result.scalars().first()

    async def get_customer_by_phone(self, phone: str) -> Customer | None:
        """Return a customer by phone."""
        phone_column = cast(ColumnElement[str], Customer.phone)
        statement = select(Customer).where(phone_column == phone)
        result = await self.session.execute(statement)
        return result.scalars().first()

    async def get_latest_customer_number(self) -> str | None:
        """Return the latest generated customer number."""
        customer_number_column = cast(ColumnElement[str], Customer.customer_number)
        statement = (
            select(Customer.customer_number)
            .where(customer_number_column.like("CUS-2026-%"))
            .order_by(customer_number_column.desc())
            .limit(1)
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def update_customer(self, customer_id: UUID, payload: CustomerUpdate) -> Customer | None:
        """Update a customer."""
        customer = await self.get_customer(customer_id)
        if not customer:
            return None

        updates = payload.model_dump(exclude_unset=True)
        if "email" in updates and updates["email"] is not None:
            updates["email"] = str(updates["email"]).lower()
        for field_name, value in updates.items():
            setattr(customer, field_name, value)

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
            company_column = cast(ColumnElement[str], Customer.company)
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
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        company: str | None = None,
        page: int,
        page_size: int,
    ) -> tuple[Sequence[Customer], int]:
        """Search for customers by CRM fields."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size

        statement = select(Customer)
        count_statement = select(func.count()).select_from(Customer)

        filters: list[ColumnElement[bool]] = []
        if first_name:
            first_name_column = cast(ColumnElement[str], Customer.first_name)
            filters.append(first_name_column.ilike(f"%{first_name}%"))
        if last_name:
            last_name_column = cast(ColumnElement[str], Customer.last_name)
            filters.append(last_name_column.ilike(f"%{last_name}%"))
        if email:
            email_column = cast(ColumnElement[str], Customer.email)
            filters.append(email_column.ilike(f"%{email}%"))
        if phone:
            phone_column = cast(ColumnElement[str], Customer.phone)
            filters.append(phone_column.ilike(f"%{phone}%"))
        if company:
            company_column = cast(ColumnElement[str], Customer.company)
            filters.append(company_column.ilike(f"%{company}%"))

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
