"""Customer API request/response schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CustomerCreate(BaseModel):
    """Customer creation payload."""

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, min_length=1, max_length=32)
    company: str | None = Field(default=None, min_length=1, max_length=200)


class CustomerUpdate(BaseModel):
    """Customer update payload."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    phone: str | None = Field(default=None, min_length=1, max_length=32)
    company: str | None = Field(default=None, min_length=1, max_length=200)


class CustomerRead(BaseModel):
    """Customer response payload."""

    id: UUID
    customer_number: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    company: str | None
    status: str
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

    name: str | None = Field(default=None, min_length=1, max_length=200)
    email: str | None = Field(default=None, min_length=1, max_length=320)
    phone: str | None = Field(default=None, min_length=1, max_length=32)
