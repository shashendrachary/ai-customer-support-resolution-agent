"""Configuration for the reusable LLM layer."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMSettings(BaseSettings):
    """LLM settings loaded from environment variables."""

    llm_provider: str = Field(default="groq")
    groq_api_key: str | None = Field(default=None)
    model_name: str = Field(default="llama-3.1-8b-instant")
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, ge=1, le=4096)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_llm_settings() -> LLMSettings:
    """Return cached LLM settings."""
    return LLMSettings()
