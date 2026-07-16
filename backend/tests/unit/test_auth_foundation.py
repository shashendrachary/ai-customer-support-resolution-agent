import asyncio
from collections.abc import AsyncGenerator, Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auth.models import User
from app.auth.security import (
    TokenType,
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.core.config import Settings
from app.db.database import create_database_engine, dispose_database, init_database
from app.db.session import get_session
from app.main import create_app


@pytest.fixture()
def auth_app() -> Iterator[FastAPI]:
    """Create a test app with an isolated database session dependency."""
    settings = Settings(
        environment="test",
        database_url="sqlite+aiosqlite:///:memory:",
        database_echo=False,
        database_pool_size=1,
        jwt_secret_key="test-secret-key",
    )
    engine = create_database_engine(settings)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    asyncio.run(init_database(engine))

    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app = create_app(settings)
    app.dependency_overrides[get_session] = override_get_session

    try:
        yield app
    finally:
        app.dependency_overrides.clear()
        asyncio.run(dispose_database(engine))


@pytest.fixture()
def client(auth_app: FastAPI) -> Iterator[TestClient]:
    """Create a test client."""
    with TestClient(auth_app) as test_client:
        yield test_client


def test_password_hashing_and_verification() -> None:
    """Passwords should be hashed and verifiable."""
    password = "StrongPassword123!"
    hashed_password = hash_password(password)

    assert hashed_password != password
    assert verify_password(password, hashed_password) is True
    assert verify_password("WrongPassword123!", hashed_password) is False


def test_jwt_creation_and_verification() -> None:
    """JWT access tokens should validate and expose the subject."""
    user = User(
        email="token@example.com",
        username="token_user",
        hashed_password="not-used",
    )
    settings = Settings(environment="test", jwt_secret_key="test-secret-key")

    token = create_access_token(user.id, settings=settings)

    assert decode_token(token, expected_type=TokenType.ACCESS, settings=settings) == user.id


def test_registration(client: TestClient) -> None:
    """Registration should create a user and return tokens."""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "person@example.com",
            "username": "person",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "person@example.com"
    assert body["user"]["username"] == "person"
    assert body["tokens"]["token_type"] == "bearer"
    assert body["tokens"]["access_token"]
    assert body["tokens"]["refresh_token"]


def test_duplicate_registration_returns_conflict(client: TestClient) -> None:
    """Duplicate email or username should return 409."""
    payload = {
        "email": "duplicate@example.com",
        "username": "duplicate",
        "password": "StrongPassword123!",
    }

    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    response = client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 409


def test_login(client: TestClient) -> None:
    """Login should authenticate a registered user."""
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "username": "login_user",
            "password": "StrongPassword123!",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "username_or_email": "login@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200
    assert response.json()["tokens"]["access_token"]


def test_protected_me_endpoint(client: TestClient) -> None:
    """Protected endpoint should require and accept JWT bearer credentials."""
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "protected@example.com",
            "username": "protected_user",
            "password": "StrongPassword123!",
        },
    )
    access_token = register_response.json()["tokens"]["access_token"]

    unauthorized_response = client.get("/api/v1/auth/me")
    authorized_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert unauthorized_response.status_code == 401
    assert authorized_response.status_code == 200
    assert authorized_response.json()["email"] == "protected@example.com"
