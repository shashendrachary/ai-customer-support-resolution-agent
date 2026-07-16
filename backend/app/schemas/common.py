from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Machine-readable error details."""

    code: str
    message: str
    request_id: str | None = None
    details: dict[str, object] | list[object] | None = None


class ErrorResponse(BaseModel):
    """Standard error response envelope."""

    error: ErrorDetail


class SuccessResponse[DataT](BaseModel):
    """Standard success response envelope for future APIs."""

    data: DataT
    request_id: str | None = None


class HealthResponse(BaseModel):
    """Health endpoint response."""

    status: str = Field(default="ok", examples=["ok"])
