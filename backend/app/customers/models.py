"""Customer module model exports.

The canonical SQLModel table mappings live in the domain layer.
This module exports the customer-specific models and enums behind a customer-module boundary.
"""

from app.domain.models import Customer, CustomerStatus

__all__ = [
    "Customer",
    "CustomerStatus",
]
