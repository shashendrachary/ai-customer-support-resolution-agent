from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app


def test_backend_app_bootstraps() -> None:
    app = create_app()

    assert isinstance(app, FastAPI)
    assert app.title == "Support Resolution Backend"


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
