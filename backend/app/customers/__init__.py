"""Customer management module."""

from app.customers.models import Customer, CustomerStatus
from app.customers.router import router

__all__ = [
    "Customer",
    "CustomerStatus",
    "router",
]
