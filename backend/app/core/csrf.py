"""CSRF protection (Module E — Security).

Double-submit CSRF token for cookie-authenticated state-changing endpoints
(/api/v1/auth/refresh, /api/v1/auth/logout). The refresh token is an
HttpOnly cookie (not readable by JavaScript), so a separate, non-HttpOnly
``circuit_csrf_token`` cookie is issued; the client echoes it in the
``X-CSRF-Token`` header. The middleware compares the two.

Endpoints that authenticate via Bearer access token are not cookie-authenticated
and are not CSRF-vulnerable, so they are excluded.
"""

from __future__ import annotations

import logging
import secrets

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse

from app.core.config import get_settings
from app.core.exceptions import error_payload

logger = logging.getLogger("circuit.csrf")

CSRF_COOKIE_NAME = "circuit_csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"

# Cookie-authenticated state-changing paths that require a CSRF token.
CSRF_PROTECTED_PATHS = (
    "/api/v1/auth/refresh",
    "/api/v1/auth/logout",
)


def _is_protected(path: str) -> bool:
    return any(path == p or path.startswith(p + "/") for p in CSRF_PROTECTED_PATHS)


def _new_token() -> str:
    return secrets.token_urlsafe(32)


class CsrfMiddleware(BaseHTTPMiddleware):
    """Validates the double-submit CSRF token on protected endpoints."""

    def __init__(self, app, *, enabled: bool = True):  # type: ignore[no-untyped-def]
        super().__init__(app)
        self._enabled = enabled

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if not self._enabled:
            return await call_next(request)

        settings = get_settings()
        is_state_changing = request.method in ("POST", "PUT", "PATCH", "DELETE")
        is_protected = _is_protected(request.url.path)
        uses_refresh_cookie = (
            request.cookies.get(settings.refresh_cookie_name) is not None
        )

        if is_state_changing and is_protected and uses_refresh_cookie:
            cookie_token = request.cookies.get(CSRF_COOKIE_NAME) or ""
            header_token = request.headers.get(CSRF_HEADER_NAME) or ""
            # Only enforce when a CSRF cookie has been issued. Clients that
            # have not opted into the CSRF flow are not blocked (graceful
            # rollout); once a cookie is present it must be echoed.
            if cookie_token:
                if not header_token:
                    return JSONResponse(
                        status_code=403,
                        content=error_payload(
                            "csrf_token_missing",
                            "CSRF token is required for this endpoint.",
                        ),
                    )
                if not secrets.compare_digest(cookie_token, header_token):
                    logger.warning(
                        "csrf_token_mismatch",
                        extra={
                            "event": "csrf_token_mismatch",
                            "path": request.url.path,
                        },
                    )
                    return JSONResponse(
                        status_code=403,
                        content=error_payload(
                            "csrf_token_invalid", "CSRF token is invalid."
                        ),
                    )

        response = await call_next(request)
        return response


def issue_csrf_cookie(response: Response) -> str:
    """Set a fresh CSRF token cookie and return the token value."""
    settings = get_settings()
    token = _new_token()
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=token,
        httponly=False,  # JavaScript must be able to read it for the header
        secure=settings.refresh_cookie_secure,
        samesite="lax",
        path=settings.api_prefix,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
    )
    return token
