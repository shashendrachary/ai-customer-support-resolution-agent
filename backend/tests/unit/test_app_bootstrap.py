from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app


def test_backend_app_bootstraps() -> None:
    app = create_app()

    assert isinstance(app, FastAPI)
    assert app.title == "Support Resolution Backend"


def test_versioned_routers_are_registered() -> None:
    """Application should expose all expected root and versioned route groups."""
    app = create_app()
    paths = set(app.openapi()["paths"])

    assert "/health" in paths
    assert "/api/v1/health" in paths
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/agents" in paths
    assert "/api/v1/customers" in paths
    assert "/api/v1/tickets/{ticket_id}/assign" in paths
    assert "/api/v1/conversations" in paths
    assert "/api/v1/articles" in paths


def test_app_startup() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200


def test_health_returns_ok() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_returns_ok() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_live_returns_ok() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
