from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR

from app.core.logging import get_logger, request_id_context
from app.schemas.common import ErrorDetail, ErrorResponse

logger = get_logger(__name__)


def _error_payload(
    *,
    code: str,
    message: str,
    details: dict[str, object] | list[object] | None = None,
) -> dict[str, object]:
    """Build a standard error response payload."""
    response = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            request_id=request_id_context.get(),
            details=details,
        )
    )
    return response.model_dump(exclude_none=True)


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    """Handle HTTP exceptions using the standard error schema."""
    logger.warning(
        "http_exception",
        path=str(request.url.path),
        status_code=exc.status_code,
        detail=exc.detail,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(code="http_error", message=str(exc.detail)),
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle request validation errors using the standard error schema."""
    logger.warning(
        "validation_exception",
        path=str(request.url.path),
        errors=exc.errors(),
    )
    return JSONResponse(
        status_code=422,
        content=_error_payload(
            code="validation_error",
            message="Request validation failed.",
            details=list(exc.errors()),
        ),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle uncaught exceptions without leaking implementation details."""
    logger.exception("unhandled_exception", path=str(request.url.path), exc_info=True)
    return JSONResponse(
        status_code=HTTP_500_INTERNAL_SERVER_ERROR,
        content=_error_payload(
            code="internal_server_error",
            message="An unexpected error occurred.",
        ),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers."""
    app.add_exception_handler(StarletteHTTPException, cast(Any, http_exception_handler))
    app.add_exception_handler(RequestValidationError, cast(Any, validation_exception_handler))
    app.add_exception_handler(Exception, unhandled_exception_handler)
