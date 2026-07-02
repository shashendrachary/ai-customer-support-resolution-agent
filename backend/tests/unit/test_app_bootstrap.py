from fastapi import FastAPI

from app.main import app


def test_backend_app_bootstraps() -> None:
    assert isinstance(app, FastAPI)
    assert app.title == "Support Resolution Backend"

