from uuid import uuid4

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.logging import request_id_context


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach a request ID to every request, response, and log context."""

    def __init__(self, app: ASGIApp, header_name: str = "X-Request-ID") -> None:
        super().__init__(app)
        self.header_name = header_name

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        """Process a request with request ID context."""
        request_id = request.headers.get(self.header_name, str(uuid4()))
        token = request_id_context.set(request_id)
        structlog.contextvars.bind_contextvars(request_id=request_id)

        try:
            response = await call_next(request)
        finally:
            request_id_context.reset(token)
            structlog.contextvars.clear_contextvars()

        response.headers[self.header_name] = request_id
        return response
