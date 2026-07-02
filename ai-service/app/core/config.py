from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Support Resolution AI Service"
    environment: str = "local"
    log_level: str = "INFO"
    redis_url: str = "redis://localhost:6379/1"
    qdrant_url: str = "http://localhost:6333"
    llm_provider: str = "nvidia_nemotron"
    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_model_name: str = "nvidia/llama-3.1-nemotron-70b-instruct"
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
