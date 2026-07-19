"""Unit tests for the Groq LLM service."""

from types import ModuleType, SimpleNamespace
from unittest.mock import patch

from app.ai.llm.schemas import LLMRequest
from app.ai.llm.service import GroqLLMService


def test_generate_response_returns_assistant_message() -> None:
    """The service should return only the generated assistant message."""
    payload = {
        "choices": [
            SimpleNamespace(message=SimpleNamespace(content="Hello from Groq")),
        ]
    }

    service = GroqLLMService(
        settings=SimpleNamespace(
            groq_api_key="test", model_name="test-model", temperature=0.2, max_tokens=128
        )
    )

    fake_module = ModuleType("groq")
    fake_module.Groq = lambda api_key: SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kwargs: SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content="Hello from Groq"))]
                )
            )
        ),
        api_key=api_key,
    )

    with patch("app.ai.llm.service.importlib.import_module", return_value=fake_module):
        response = service.generate_response(LLMRequest(current_user_message="Hi"))

    assert response.content == "Hello from Groq"
    assert response.fallback_used is False
    assert response.provider == "groq"


def test_generate_response_returns_fallback_on_failure() -> None:
    """The service should return a structured fallback response on error."""
    service = GroqLLMService(
        settings=SimpleNamespace(
            groq_api_key="test", model_name="test-model", temperature=0.2, max_tokens=128
        )
    )

    def raising_import(*args: object, **kwargs: object) -> object:
        raise ImportError("sdk missing")

    with patch("app.ai.llm.service.importlib.import_module", side_effect=raising_import):
        response = service.generate_response(LLMRequest(current_user_message="Hi"))

    assert response.fallback_used is True
    assert "unable to generate" in response.content.lower()
    assert response.error is not None


def import_side_effect(name: str, *args: object, **kwargs: object) -> object:
    raise ImportError(name)
