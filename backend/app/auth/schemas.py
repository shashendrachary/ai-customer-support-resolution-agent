from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserRegister(BaseModel):
    """Registration request payload."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=72)

    @field_validator("password")
    @classmethod
    def validate_strong_password(cls, value: str) -> str:
        """Validate password complexity."""
        checks = [
            any(character.islower() for character in value),
            any(character.isupper() for character in value),
            any(character.isdigit() for character in value),
            any(not character.isalnum() for character in value),
        ]
        if not all(checks):
            raise ValueError(
                "Password must include uppercase, lowercase, number, and special character."
            )
        return value


class UserLogin(BaseModel):
    """Login request payload."""

    username_or_email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class TokenRefreshRequest(BaseModel):
    """Refresh token request payload."""

    refresh_token: str = Field(min_length=1)


class TokenPair(BaseModel):
    """Access and refresh token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    """Public user representation."""

    id: UUID
    email: EmailStr
    username: str
    is_active: bool
    is_verified: bool

    model_config = ConfigDict(from_attributes=True)


class AuthResponse(BaseModel):
    """Authentication response with user and tokens."""

    user: UserRead
    tokens: TokenPair


class LogoutResponse(BaseModel):
    """Logout response payload."""

    status: str = "ok"
