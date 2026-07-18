"""Support agent SQLModel models."""

from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Column, Enum, Integer, String
from sqlmodel import Field, Relationship

from app.db.base import BaseSQLModel
from app.db.mixins import CreatedAtMixin, UpdatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.domain.models import SupportTicket


class AgentRole(StrEnum):
    """Support agent role."""

    ADMIN = "admin"
    SUPERVISOR = "supervisor"
    AGENT = "agent"


class AgentStatus(StrEnum):
    """Support agent availability status."""

    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"
    ON_LEAVE = "on_leave"


class SupportAgent(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Support agent CRM entity."""

    __tablename__ = "support_agents"

    employee_id: str = Field(sa_column=Column(String(64), nullable=False, unique=True, index=True))
    first_name: str = Field(sa_column=Column(String(100), nullable=False, index=True))
    last_name: str = Field(sa_column=Column(String(100), nullable=False, index=True))
    email: str = Field(sa_column=Column(String(320), nullable=False, unique=True, index=True))
    phone: str | None = Field(
        default=None,
        sa_column=Column(String(32), nullable=True, unique=True, index=True),
    )
    department: str = Field(sa_column=Column(String(120), nullable=False, index=True))
    role: AgentRole = Field(
        default=AgentRole.AGENT,
        sa_column=Column(Enum(AgentRole, name="agent_role"), nullable=False, index=True),
    )
    status: AgentStatus = Field(
        default=AgentStatus.OFFLINE,
        sa_column=Column(Enum(AgentStatus, name="agent_status"), nullable=False, index=True),
    )
    max_active_tickets: int = Field(
        default=5,
        sa_column=Column(Integer, nullable=False),
    )

    tickets: list["SupportTicket"] = Relationship(back_populates="assigned_agent")
