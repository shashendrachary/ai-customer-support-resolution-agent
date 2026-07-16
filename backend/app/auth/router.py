from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.dependencies import get_auth_service, get_current_user
from app.auth.models import User
from app.auth.schemas import (
    AuthResponse,
    LogoutResponse,
    TokenPair,
    TokenRefreshRequest,
    UserLogin,
    UserRead,
    UserRegister,
)
from app.auth.security import TokenValidationError
from app.auth.service import (
    AuthenticationError,
    AuthService,
    DuplicateUserError,
    InactiveUserError,
    UserNotFoundError,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a user",
)
async def register(
    payload: UserRegister,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthResponse:
    """Register a user account."""
    try:
        return await auth_service.register_user(payload)
    except DuplicateUserError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post("/login", response_model=AuthResponse, summary="Login")
async def login(
    payload: UserLogin,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthResponse:
    """Authenticate a user and issue JWT credentials."""
    try:
        return await auth_service.authenticate_user(payload.username_or_email, payload.password)
    except (AuthenticationError, InactiveUserError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.post("/refresh", response_model=TokenPair, summary="Refresh tokens")
async def refresh(
    payload: TokenRefreshRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenPair:
    """Issue a new token pair from a valid refresh token."""
    try:
        return await auth_service.refresh_tokens(payload.refresh_token)
    except TokenValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InactiveUserError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/logout", response_model=LogoutResponse, summary="Logout")
async def logout(current_user: Annotated[User, Depends(get_current_user)]) -> LogoutResponse:
    """Return a stateless logout acknowledgement.

    Token revocation storage is intentionally not implemented in this foundation.
    Clients should discard local access and refresh tokens.
    """
    return LogoutResponse()


@router.get("/me", response_model=UserRead, summary="Get current user")
async def me(current_user: Annotated[User, Depends(get_current_user)]) -> UserRead:
    """Return the current authenticated user."""
    return UserRead.model_validate(current_user)
