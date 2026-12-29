from fastapi import APIRouter, Request, Response, status

from app.api.dependencies import AuthServiceDep, CurrentUser
from app.core.config import get_settings
from app.core.csrf import issue_csrf_cookie
from app.core.rate_limit import get_rate_limiter
from app.core.security import REFRESH_COOKIE_NAME
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserRead

router = APIRouter(prefix="/auth", tags=["authentication"])

_rate_limiter = get_rate_limiter()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _rate_limit(
    request: Request,
    *,
    scope: str,
    limit: int,
) -> None:
    """Reject the request with 429 when the rate limit is exceeded."""
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return
    key = f"{scope}:{_client_ip(request)}"
    result = _rate_limiter.check(key=key, limit=limit, window_seconds=60)
    if not result.allowed:
        from app.core.exceptions import AppError

        raise AppError(
            status_code=429,
            code="rate_limited",
            message="Too many requests. Please try again later.",
            headers={"Retry-After": str(result.retry_after or 60)},
        )


def _refresh_cookie_path() -> str:
    return f"{get_settings().api_prefix}/auth"


def set_refresh_cookie(response: Response, raw_refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_refresh_token,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite="lax",
        max_age=settings.refresh_cookie_max_age,
        path=_refresh_cookie_path(),
    )


def clear_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite="lax",
        path=_refresh_cookie_path(),
    )


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new organisation administrator",
)
def register(
    request: Request, payload: RegisterRequest, service: AuthServiceDep
) -> UserRead:
    _rate_limit(
        request, scope="register", limit=get_settings().rate_limit_register_per_minute
    )
    user = service.register(payload)
    return UserRead.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and start a session",
)
def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    service: AuthServiceDep,
) -> TokenResponse:
    _rate_limit(
        request, scope="login", limit=get_settings().rate_limit_login_per_minute
    )
    result = service.login(payload)
    set_refresh_cookie(response, result.refresh_token)
    return TokenResponse(
        access_token=result.access_token,
        expires_in=result.expires_in,
        user=UserRead.model_validate(result.user),
    )


@router.get(
    "/csrf-token",
    summary="Issue a CSRF token for cookie-authenticated endpoints",
)
def csrf_token(response: Response) -> dict[str, str]:
    token = issue_csrf_cookie(response)
    return {"csrf_token": token}


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Rotate the refresh token and issue a new access token",
)
def refresh(
    request: Request,
    response: Response,
    service: AuthServiceDep,
) -> TokenResponse:
    _rate_limit(
        request, scope="refresh", limit=get_settings().rate_limit_refresh_per_minute
    )
    raw_refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    result = service.refresh(raw_refresh_token)
    set_refresh_cookie(response, result.refresh_token)
    return TokenResponse(
        access_token=result.access_token,
        expires_in=result.expires_in,
        user=UserRead.model_validate(result.user),
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke the current refresh-token family and clear the cookie",
)
def logout(request: Request, response: Response, service: AuthServiceDep) -> Response:
    raw_refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    service.logout(raw_refresh_token)
    clear_refresh_cookie(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get(
    "/me",
    response_model=UserRead,
    summary="Return the authenticated user",
)
def read_current_user(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)
