from datetime import UTC, datetime
from typing import cast
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import or_, select

from app.auth.models import Permission, Role, RolePermission, User, UserRole
from app.auth.schemas import AuthResponse, TokenPair, UserRead, UserRegister
from app.auth.security import (
    TokenType,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.core.config import Settings, get_settings


class DuplicateUserError(Exception):
    """Raised when a user email or username already exists."""


class AuthenticationError(Exception):
    """Raised when user authentication fails."""


class UserNotFoundError(Exception):
    """Raised when a user cannot be found."""


class InactiveUserError(Exception):
    """Raised when a user is inactive."""


class AuthorizationError(Exception):
    """Raised when authorization requirements are not satisfied."""


class AuthService:
    """Authentication and authorization service."""

    def __init__(self, session: AsyncSession, settings: Settings | None = None) -> None:
        """Initialize the service."""
        self.session = session
        self.settings = settings or get_settings()

    async def register_user(self, payload: UserRegister) -> AuthResponse:
        """Register a new user and return token credentials."""
        existing_user = await self.get_user_by_email_or_username(
            email=payload.email,
            username=payload.username,
        )
        if existing_user:
            raise DuplicateUserError("A user with this email or username already exists.")

        user = User(
            email=str(payload.email).lower(),
            username=payload.username,
            hashed_password=hash_password(payload.password),
        )
        self.session.add(user)

        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise DuplicateUserError("A user with this email or username already exists.") from exc

        await self.session.refresh(user)
        return self._build_auth_response(user)

    async def authenticate_user(self, username_or_email: str, password: str) -> AuthResponse:
        """Authenticate a user with username/email and password."""
        user = await self.get_user_by_login(username_or_email)
        if not user or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid username/email or password.")
        if not user.is_active:
            raise InactiveUserError("User account is inactive.")
        return self._build_auth_response(user)

    async def refresh_tokens(self, refresh_token: str) -> TokenPair:
        """Create a new token pair from a valid refresh token."""
        user_id = decode_token(
            refresh_token,
            expected_type=TokenType.REFRESH,
            settings=self.settings,
        )
        user = await self.get_user_by_id(user_id)
        if not user:
            raise UserNotFoundError("User not found.")
        if not user.is_active:
            raise InactiveUserError("User account is inactive.")
        return self._build_token_pair(user)

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        """Return a user by ID."""
        return await self.session.get(User, user_id)

    async def get_user_by_login(self, username_or_email: str) -> User | None:
        """Return a user by username or email."""
        normalized_login = username_or_email.lower()
        statement = select(User).where(
            or_(
                User.email == normalized_login,
                User.username == username_or_email,
            )
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_user_by_email_or_username(self, *, email: str, username: str) -> User | None:
        """Return a user matching an email or username."""
        statement = select(User).where(
            or_(
                User.email == str(email).lower(),
                User.username == username,
            )
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def user_has_role(self, user: User, role_name: str) -> bool:
        """Return whether a user has a role."""
        statement = (
            select(Role.id)
            .join(UserRole, cast(ColumnElement[bool], UserRole.role_id == Role.id))
            .where(UserRole.user_id == user.id, Role.name == role_name)
        )
        result = await self.session.execute(statement)
        return result.first() is not None

    async def user_has_permission(self, user: User, permission_name: str) -> bool:
        """Return whether a user has a permission through any role."""
        statement = (
            select(Permission.id)
            .join(
                RolePermission,
                cast(ColumnElement[bool], RolePermission.permission_id == Permission.id),
            )
            .join(
                UserRole,
                cast(ColumnElement[bool], UserRole.role_id == RolePermission.role_id),
            )
            .where(UserRole.user_id == user.id, Permission.name == permission_name)
        )
        result = await self.session.execute(statement)
        return result.first() is not None

    async def soft_deactivate_user(self, user: User) -> User:
        """Deactivate a user account."""
        user.is_active = False
        user.updated_at = datetime.now(UTC)
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    def _build_auth_response(self, user: User) -> AuthResponse:
        """Build an authentication response."""
        return AuthResponse(user=UserRead.model_validate(user), tokens=self._build_token_pair(user))

    def _build_token_pair(self, user: User) -> TokenPair:
        """Build access and refresh tokens for a user."""
        return TokenPair(
            access_token=create_access_token(user.id, self.settings),
            refresh_token=create_refresh_token(user.id, self.settings),
        )
