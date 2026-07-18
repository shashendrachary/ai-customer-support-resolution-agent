"""Customer module dependency injection."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.customers.service import CustomerService
from app.db.session import get_session


def get_customer_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CustomerService:
    """Provide the customer service."""
    return CustomerService(session)
