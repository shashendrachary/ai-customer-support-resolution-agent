"""AI orchestrator API schemas."""

from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class AIProcessRequest(BaseModel):
    """AI orchestration request payload."""

    conversation_id: UUID
    ticket_id: UUID
    customer_id: UUID
    message: str = Field(min_length=1)
    metadata: dict[str, str | int | float | bool | None] = Field(default_factory=dict)

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        """Strip message text and reject blanks."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Message must not be blank.")
        return stripped


class AIProcessResponse(BaseModel):
    """AI orchestration response payload."""

    response: str
    intent: str
    confidence: float = Field(ge=0.0, le=1.0)
    requires_human: bool
    processing_time: float
    workflow_path: list[str]
    tools_used: list[str]
    conversation_id: UUID
    error: str | None = None

    @property
    def escalation_required(self) -> bool:
        """Return backward-compatible escalation flag."""
        return self.requires_human
