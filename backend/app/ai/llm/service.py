"""Groq-backed LLM service for reusable support prompting."""

import importlib
from typing import Any

from app.ai.llm.config import get_llm_settings
from app.ai.llm.prompt_builder import PromptBuilder
from app.ai.llm.schemas import LLMRequest, LLMResponse
from app.core.logging import get_logger

logger = get_logger(__name__)


class GroqLLMService:
    """Thin service wrapper around the official Groq Python SDK."""

    def __init__(self, settings: Any | None = None, prompt_builder: PromptBuilder | None = None) -> None:
        """Initialize the service with environment-backed settings."""
        self._settings = settings or get_llm_settings()
        self._prompt_builder = prompt_builder or PromptBuilder()
        self._client: Any | None = None

    def initialize_client(self) -> Any:
        """Initialize the Groq client lazily from environment configuration."""
        if self._client is not None:
            return self._client

        try:
            module = importlib.import_module("groq")
            Groq = getattr(module, "Groq")
        except ImportError as exc:
            logger.exception("groq_sdk_import_failed", error=str(exc))
            raise RuntimeError("The groq SDK is not installed.") from exc

        if not self._settings.groq_api_key:
            raise RuntimeError("GROQ_API_KEY is not configured.")

        self._client = Groq(api_key=self._settings.groq_api_key)
        return self._client

    def generate_response(self, request: LLMRequest) -> LLMResponse:
        """Generate a chat completion response and return only the assistant message."""
        try:
            client = self.initialize_client()
            messages = self._prompt_builder.build_prompt(request)
            response = client.chat.completions.create(
                model=self._settings.model_name,
                messages=messages,
                temperature=self._settings.temperature,
                max_tokens=self._settings.max_tokens,
            )
            content = response.choices[0].message.content or ""
            return LLMResponse(
                content=content.strip(),
                provider="groq",
                model=self._settings.model_name,
                fallback_used=False,
            )
        except Exception as exc:  # pragma: no cover - defensive fallback path
            logger.exception("groq_generation_failed", error=str(exc))
            return LLMResponse(
                content="I’m sorry, I’m unable to generate a response right now.",
                provider="groq",
                model=self._settings.model_name,
                fallback_used=True,
                error=str(exc),
            )
