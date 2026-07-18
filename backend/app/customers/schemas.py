"""Customer API request and response schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.customers.models import CustomerStatus


class CustomerCreate(BaseModel):
    """Customer creation payload."""

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, min_length=1, max_length=32)
    company: str | None = Field(default=None, min_length=1, max_length=200)
    status: CustomerStatus = CustomerStatus.ACTIVE

    @field_validator("first_name", "last_name")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Strip required text fields and reject blanks."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Value must not be blank.")
        return stripped

    @field_validator("phone", "company")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        """Strip optional text fields."""
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class CustomerUpdate(BaseModel):
    """Customer update payload."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=1, max_length=32)
    company: str | None = Field(default=None, min_length=1, max_length=200)
    status: CustomerStatus | None = None

    @field_validator("first_name", "last_name", "phone", "company")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        """Strip optional text fields and reject blanks."""
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Value must not be blank.")
        return stripped


class CustomerRead(BaseModel):
    """Customer response payload."""

    id: UUID
    customer_number: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    company: str | None
    status: CustomerStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CustomerListResponse(BaseModel):
    """Paginated customer list response."""

    items: list[CustomerRead]
    total: int
    page: int
    page_size: int


class CustomerSearchRequest(BaseModel):
    """Customer search request."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, min_length=1, max_length=320)
    phone: str | None = Field(default=None, min_length=1, max_length=32)
    company: str | None = Field(default=None, min_length=1, max_length=200)
