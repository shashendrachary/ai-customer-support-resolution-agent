from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any, cast
from uuid import UUID

from jose import JWTError, jwt  # type: ignore[import-untyped]
from passlib.context import CryptContext  # type: ignore[import-untyped]

from app.core.config import Settings, get_settings

password_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__truncate_error=True,
)


class TokenType(StrEnum):
    """Supported JWT token types."""

    ACCESS = "access"
    REFRESH = "refresh"


class TokenValidationError(Exception):
    """Raised when JWT validation fails."""


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt."""
    return cast(str, password_context.hash(password))


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return cast(bool, password_context.verify(password, hashed_password))


def create_token(
    *,
    subject: UUID | str,
    token_type: TokenType,
    expires_delta: timedelta,
    settings: Settings | None = None,
) -> str:
    """Create a signed JWT."""
    app_settings = settings or get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": token_type.value,
        "iat": now,
        "exp": now + expires_delta,
    }
    return cast(
        str,
        jwt.encode(
            payload,
            app_settings.jwt_secret_key,
            algorithm=app_settings.jwt_algorithm,
        ),
    )


def create_access_token(subject: UUID | str, settings: Settings | None = None) -> str:
    """Create a JWT access token."""
    app_settings = settings or get_settings()
    return create_token(
        subject=subject,
        token_type=TokenType.ACCESS,
        expires_delta=timedelta(minutes=app_settings.jwt_access_token_expire_minutes),
        settings=app_settings,
    )


def create_refresh_token(subject: UUID | str, settings: Settings | None = None) -> str:
    """Create a JWT refresh token."""
    app_settings = settings or get_settings()
    return create_token(
        subject=subject,
        token_type=TokenType.REFRESH,
        expires_delta=timedelta(days=app_settings.jwt_refresh_token_expire_days),
        settings=app_settings,
    )


def decode_token(
    token: str,
    *,
    expected_type: TokenType,
    settings: Settings | None = None,
) -> UUID:
    """Validate a JWT and return its subject."""
    app_settings = settings or get_settings()
    try:
        payload = jwt.decode(
            token,
            app_settings.jwt_secret_key,
            algorithms=[app_settings.jwt_algorithm],
        )
        subject = payload.get("sub")
        token_type = payload.get("type")
        if not subject or token_type != expected_type.value:
            raise TokenValidationError("Invalid token payload.")
        return UUID(str(subject))
    except (JWTError, ValueError) as exc:
        raise TokenValidationError("Invalid token.") from exc
