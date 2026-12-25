from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import request_id_context


class AppError(Exception):
    """Base class for expected application errors returned through the API envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Any | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        self.headers = headers


class UnauthorizedError(AppError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(
            status_code=401,
            code=code,
            message=message,
            headers={"WWW-Authenticate": "Bearer"},
        )


class ForbiddenError(AppError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(status_code=403, code=code, message=message)


class NotFoundError(AppError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(status_code=404, code=code, message=message)


class ConflictError(AppError):
    def __init__(self, code: str, message: str, details: Any | None = None) -> None:
        super().__init__(status_code=409, code=code, message=message, details=details)


class ValidationError(AppError):
    def __init__(self, code: str, message: str, details: Any | None = None) -> None:
        super().__init__(status_code=422, code=code, message=message, details=details)


def error_payload(
    code: str,
    message: str,
    details: Any | None = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": request_id,
        }
    }


_HTTP_ERROR_CODES = {
    400: ("bad_request", "The request could not be processed."),
    401: ("authentication_required", "Authentication is required."),
    403: ("forbidden", "You do not have permission to perform this action."),
    404: ("not_found", "The requested resource was not found."),
    405: ("method_not_allowed", "The HTTP method is not allowed for this resource."),
    409: ("conflict", "The request conflicts with the current state of the resource."),
    413: ("payload_too_large", "The request payload is too large."),
    415: ("unsupported_media_type", "The request media type is not supported."),
    422: ("validation_error", "Request validation failed."),
    429: ("rate_limited", "Too many requests. Please try again later."),
    503: ("service_unavailable", "The service is temporarily unavailable."),
}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(
                exc.code,
                exc.message,
                exc.details,
                request_id_context.get(),
            ),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Only expose location, message and type. Input values are intentionally omitted so
        # passwords and other sensitive fields can never be reflected back to the client.
        details = [
            {
                "loc": [str(part) for part in error.get("loc", ())],
                "message": error.get("msg", "Invalid value."),
                "type": error.get("type", "value_error"),
            }
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=error_payload(
                "validation_error",
                "Request validation failed.",
                details,
                request_id=request_id_context.get(),
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code, default_message = _HTTP_ERROR_CODES.get(
            exc.status_code,
            ("http_error", "The request could not be completed."),
        )
        message = default_message
        if isinstance(exc.detail, str) and exc.status_code not in _HTTP_ERROR_CODES:
            message = exc.detail
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(code, message, request_id=request_id_context.get()),
            headers=exc.headers,
        )
