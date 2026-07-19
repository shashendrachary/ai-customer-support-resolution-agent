"""Schemas for the reusable LLM layer."""

from pydantic import BaseModel, Field


class LLMRequest(BaseModel):
    """Request payload for an LLM completion."""

    system_instructions: str = Field(default="You are a helpful support assistant.")
    customer_context: str | None = None
    ticket_context: str | None = None
    conversation_memory: str | None = None
    knowledge_base_context: str | None = None
    current_user_message: str = Field(min_length=1)


class LLMResponse(BaseModel):
    """Structured response returned by the LLM service."""

    content: str
    provider: str
    model: str
    fallback_used: bool = False
    error: str | None = None
