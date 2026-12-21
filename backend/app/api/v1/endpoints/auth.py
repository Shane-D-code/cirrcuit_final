from fastapi import APIRouter, Request, Response, status

from app.api.dependencies import AuthServiceDep, CurrentUser
from app.core.config import get_settings
from app.core.security import REFRESH_COOKIE_NAME
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserRead

router = APIRouter(prefix="/auth", tags=["authentication"])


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
def register(payload: RegisterRequest, service: AuthServiceDep) -> UserRead:
    user = service.register(payload)
    return UserRead.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and start a session",
)
def login(
    payload: LoginRequest, response: Response, service: AuthServiceDep
) -> TokenResponse:
    result = service.login(payload)
    set_refresh_cookie(response, result.refresh_token)
    return TokenResponse(
        access_token=result.access_token,
        expires_in=result.expires_in,
        user=UserRead.model_validate(result.user),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Rotate the refresh token and issue a new access token",
)
def refresh(
    request: Request, response: Response, service: AuthServiceDep
) -> TokenResponse:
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
