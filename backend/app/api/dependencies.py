from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User, UserRole
from app.services.auth_service import AuthService
from app.services.organisation_service import OrganisationService
from app.services.user_service import UserService

bearer_scheme = HTTPBearer(
    auto_error=False,
    bearerFormat="JWT",
    scheme_name="BearerAuth",
    description="Short-lived JWT access token issued by /api/v1/auth/login or /refresh.",
)

DbSession = Annotated[Session, Depends(get_db)]


def get_auth_service(session: DbSession) -> AuthService:
    return AuthService(session)


def get_user_service(session: DbSession) -> UserService:
    return UserService(session)


def get_organisation_service(session: DbSession) -> OrganisationService:
    return OrganisationService(session)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: DbSession,
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError(
            "authentication_required",
            "Authentication credentials were not provided.",
        )

    try:
        claims = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("token_expired", "Access token has expired.") from exc
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise UnauthorizedError("invalid_token", "Access token is invalid.") from exc

    user = session.get(User, claims.user_id)
    if (
        user is None
        or not user.is_active
        or user.organisation_id != claims.organisation_id
    ):
        raise UnauthorizedError("invalid_token", "Access token is invalid.")

    organisation = user.organisation
    if organisation is None or not organisation.is_active:
        raise UnauthorizedError("invalid_token", "Access token is invalid.")

    return user


def require_roles(*allowed_roles: UserRole):
    def dependency(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to perform this action.",
            )
        return current_user

    return dependency


CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_roles(UserRole.ADMIN))]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
OrganisationServiceDep = Annotated[
    OrganisationService, Depends(get_organisation_service)
]
