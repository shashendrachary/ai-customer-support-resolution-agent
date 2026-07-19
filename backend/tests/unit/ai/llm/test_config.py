"""Unit tests for the LLM configuration module."""

import os
from unittest.mock import patch

from app.ai.llm.config import LLMSettings, get_llm_settings


def test_llm_settings_load_environment_values() -> None:
    """Environment variables should populate the LLM settings model."""
    with patch.dict(
        os.environ,
        {
            "LLM_PROVIDER": "groq",
            "GROQ_API_KEY": "test-key",
            "MODEL_NAME": "llama-3.1-8b-instant",
            "TEMPERATURE": "0.7",
            "MAX_TOKENS": "256",
        },
        clear=False,
    ):
        settings = LLMSettings()

    assert settings.llm_provider == "groq"
    assert settings.groq_api_key == "test-key"
    assert settings.model_name == "llama-3.1-8b-instant"
    assert settings.temperature == 0.7
    assert settings.max_tokens == 256


def test_get_llm_settings_returns_cached_settings() -> None:
    """The settings accessor should return a cached settings instance."""
    get_llm_settings.cache_clear()
    with patch.dict(os.environ, {}, clear=False):
        first = get_llm_settings()
        second = get_llm_settings()

    assert first is second
