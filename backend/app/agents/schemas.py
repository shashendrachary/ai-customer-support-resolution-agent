"""Support agent request and response schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.agents.models import AgentRole, AgentStatus


class AgentCreate(BaseModel):
    """Agent creation payload."""

    employee_id: str = Field(min_length=1, max_length=64)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, min_length=1, max_length=32)
    department: str = Field(min_length=1, max_length=120)
    role: AgentRole = AgentRole.AGENT
    status: AgentStatus = AgentStatus.OFFLINE
    max_active_tickets: int = Field(default=5, ge=1, le=500)

    @field_validator("employee_id", "first_name", "last_name", "department")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Strip required text fields and reject blanks."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Value must not be blank.")
        return stripped

    @field_validator("phone")
    @classmethod
    def strip_optional_phone(cls, value: str | None) -> str | None:
        """Strip optional phone text."""
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class AgentUpdate(BaseModel):
    """Agent update payload."""

    employee_id: str | None = Field(default=None, min_length=1, max_length=64)
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=1, max_length=32)
    department: str | None = Field(default=None, min_length=1, max_length=120)
    role: AgentRole | None = None
    status: AgentStatus | None = None
    max_active_tickets: int | None = Field(default=None, ge=1, le=500)

    @field_validator("employee_id", "first_name", "last_name", "phone", "department")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        """Strip optional text fields and reject blanks."""
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Value must not be blank.")
        return stripped


class AgentRead(BaseModel):
    """Agent response payload."""

    id: UUID
    employee_id: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    department: str
    role: AgentRole
    status: AgentStatus
    max_active_tickets: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AgentListResponse(BaseModel):
    """Paginated agent response."""

    items: list[AgentRead]
    total: int
    page: int
    page_size: int
