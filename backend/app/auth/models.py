from uuid import UUID

from sqlalchemy import Column, String, UniqueConstraint
from sqlmodel import Field, SQLModel

from app.db.base import BaseSQLModel
from app.db.mixins import CreatedAtMixin, UpdatedAtMixin, UUIDPrimaryKeyMixin


class UserRole(BaseSQLModel, table=True):
    """Association table between users and roles."""

    __tablename__ = "user_roles"

    user_id: UUID = Field(foreign_key="users.id", primary_key=True)
    role_id: UUID = Field(foreign_key="roles.id", primary_key=True)


class RolePermission(BaseSQLModel, table=True):
    """Association table between roles and permissions."""

    __tablename__ = "role_permissions"

    role_id: UUID = Field(foreign_key="roles.id", primary_key=True)
    permission_id: UUID = Field(foreign_key="permissions.id", primary_key=True)


class User(UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, BaseSQLModel, table=True):
    """Application user account."""

    __tablename__ = "users"

    email: str = Field(
        sa_column=Column(String(320), nullable=False, unique=True, index=True),
    )
    username: str = Field(
        sa_column=Column(String(64), nullable=False, unique=True, index=True),
    )
    hashed_password: str = Field(sa_column=Column(String(255), nullable=False))
    is_active: bool = Field(default=True, nullable=False)
    is_verified: bool = Field(default=False, nullable=False)


class Role(UUIDPrimaryKeyMixin, BaseSQLModel, table=True):
    """Authorization role."""

    __tablename__ = "roles"

    name: str = Field(sa_column=Column(String(100), nullable=False, unique=True, index=True))
    description: str | None = Field(default=None, sa_column=Column(String(255), nullable=True))


class Permission(UUIDPrimaryKeyMixin, BaseSQLModel, table=True):
    """Fine-grained authorization permission."""

    __tablename__ = "permissions"
    __table_args__ = (UniqueConstraint("name", name="uq_permissions_name"),)

    name: str = Field(sa_column=Column(String(120), nullable=False, index=True))
    description: str | None = Field(default=None, sa_column=Column(String(255), nullable=True))


class TokenPayload(SQLModel):
    """Validated JWT payload."""

    subject: str
    token_type: str
