from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.auth.security import TokenType, TokenValidationError, decode_token
from app.auth.service import AuthService
from app.db.session import get_session

bearer_scheme = HTTPBearer(
    scheme_name="JWT Bearer",
    description="JWT access token authentication.",
)


def get_auth_service(session: Annotated[AsyncSession, Depends(get_session)]) -> AuthService:
    """Provide the authentication service."""
    return AuthService(session)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    """Return the current authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = decode_token(credentials.credentials, expected_type=TokenType.ACCESS)
    except TokenValidationError as exc:
        raise credentials_exception from exc

    user = await auth_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User is inactive.")
    return user


def require_role(role_name: str) -> Callable[[User, AuthService], object]:
    """Create a dependency requiring a role."""

    async def role_dependency(
        current_user: Annotated[User, Depends(get_current_user)],
        auth_service: Annotated[AuthService, Depends(get_auth_service)],
    ) -> User:
        if not await auth_service.user_has_role(current_user, role_name):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role.")
        return current_user

    return role_dependency


def require_permission(permission_name: str) -> Callable[[User, AuthService], object]:
    """Create a dependency requiring a permission."""

    async def permission_dependency(
        current_user: Annotated[User, Depends(get_current_user)],
        auth_service: Annotated[AuthService, Depends(get_auth_service)],
    ) -> User:
        if not await auth_service.user_has_permission(current_user, permission_name):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permission.",
            )
        return current_user

    return permission_dependency
