from fastapi import FastAPI

from app.main import app


def test_ai_service_app_bootstraps() -> None:
    assert isinstance(app, FastAPI)
    assert app.title == "Support Resolution AI Service"

