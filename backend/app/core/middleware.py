import logging
import re
import time
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.core.config import get_settings
from app.core.exceptions import error_payload
from app.core.logging import request_id_context

logger = logging.getLogger("circuit.http")

_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

# Content Security Policy for the API / SPA. Locks down frame/object sources
# and inline script. The frontend is served from the same origin; Swagger UI is
# restricted in production (see deployment guide).
_CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "font-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none';"
)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Adds request correlation, access logging and baseline security headers."""

    def __init__(self, app, *, hsts: bool = False, csp: bool = False):  # type: ignore[no-untyped-def]
        super().__init__(app)
        self._hsts = hsts
        self._csp = csp

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        supplied_id = request.headers.get("X-Request-ID", "")
        request_id = (
            supplied_id
            if _REQUEST_ID_PATTERN.fullmatch(supplied_id)
            else uuid.uuid4().hex
        )
        token = request_id_context.set(request_id)
        request.state.request_id = request_id
        started = time.perf_counter()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception:
            logger.exception(
                "request_failed",
                extra={
                    "event": "request_failed",
                    "method": request.method,
                    "path": request.url.path,
                },
            )
            response = JSONResponse(
                status_code=500,
                content=error_payload(
                    "internal_error",
                    "An unexpected error occurred. Please try again later.",
                    request_id=request_id,
                ),
            )
            status_code = 500
        finally:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            client_ip = request.client.host if request.client else None
            logger.info(
                "request_completed",
                extra={
                    "event": "request_completed",
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                    "client_ip": client_ip,
                },
            )
            request_id_context.reset(token)

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )
        # Cache-control: never store authenticated/API responses.
        if request.url.path.startswith(get_settings().api_prefix):
            response.headers["Cache-Control"] = "private, no-store, no-transform"
        if self._hsts:
            response.headers["Strict-Transport-Security"] = (
                "max-age=63072000; includeSubDomains"
            )
        if self._csp:
            response.headers["Content-Security-Policy"] = _CSP_POLICY
        return response
