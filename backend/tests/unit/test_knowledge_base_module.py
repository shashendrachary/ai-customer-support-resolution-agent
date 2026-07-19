from collections.abc import AsyncIterator
from typing import Any, cast

import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.auth.models import User  # noqa: F401
from app.db.database import dispose_database
from app.db.session import get_session
from app.main import create_app
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


@pytest_asyncio.fixture()
async def knowledge_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated database for knowledge-base tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest_asyncio.fixture()
async def client(knowledge_engine: AsyncEngine) -> AsyncIterator[TestClient]:
    """Create a test client with database dependency override."""
    session_factory = async_sessionmaker(knowledge_engine, expire_on_commit=False)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app = create_app(make_sqlite_settings())
    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def create_article(
    client: TestClient,
    *,
    title: str = "Password reset",
    content: str = "Customers can reset passwords from account settings.",
    category: str = "account",
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Create an article through the API."""
    response = client.post(
        "/api/v1/articles",
        json={
            "title": title,
            "content": content,
            "category": category,
            "tags": tags or ["account", "password"],
        },
    )
    assert response.status_code == 201
    return cast(dict[str, Any], response.json())


def test_article_creation_generates_summary(client: TestClient) -> None:
    """Article creation should generate a summary when none is provided."""
    article = create_article(client)

    assert article["title"] == "Password reset"
    assert article["summary"] == "Customers can reset passwords from account settings."
    assert article["status"] == "draft"


def test_article_title_must_be_unique(client: TestClient) -> None:
    """Article creation should reject duplicate titles."""
    create_article(client)

    response = client.post(
        "/api/v1/articles",
        json={
            "title": "Password reset",
            "content": "Duplicate article",
            "category": "account",
        },
    )

    assert response.status_code == 409


def test_article_list_supports_filtering_and_pagination(client: TestClient) -> None:
    """Article listing should support filters and pagination."""
    create_article(client, title="Billing refund", category="billing", tags=["billing"])
    create_article(client, title="Shipping delay", category="shipping", tags=["shipping"])

    response = client.get("/api/v1/articles?category=billing&page=1&page_size=1")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["category"] == "billing"


def test_article_search_matches_content_and_tags(client: TestClient) -> None:
    """Article search should match content and tags."""
    create_article(
        client,
        title="Refund window",
        content="Refunds are available for thirty days.",
        category="billing",
        tags=["payments", "returns"],
    )
    create_article(
        client,
        title="Delivery tracking",
        content="Track packages from the shipment email.",
        category="shipping",
        tags=["logistics"],
    )

    response = client.get("/api/v1/articles/search?q=returns")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["title"] == "Refund window"


def test_invalid_status_transition_is_rejected(client: TestClient) -> None:
    """Published articles should not move directly back to draft."""
    article = create_article(client)
    publish_response = client.patch(
        f"/api/v1/articles/{article['id']}",
        json={"status": "published"},
    )
    assert publish_response.status_code == 200

    draft_response = client.patch(
        f"/api/v1/articles/{article['id']}",
        json={"status": "draft"},
    )

    assert draft_response.status_code == 409


def test_article_delete_removes_article(client: TestClient) -> None:
    """Article deletion should remove the record."""
    article = create_article(client)

    delete_response = client.delete(f"/api/v1/articles/{article['id']}")
    get_response = client.get(f"/api/v1/articles/{article['id']}")

    assert delete_response.status_code == 204
    assert get_response.status_code == 404
