import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    password_needs_rehash,
    slugify,
    verify_password,
)
from app.models.organisation import Organisation
from app.models.refresh_token import RefreshToken
from app.models.user import User, UserRole
from app.repositories.organisation_repository import OrganisationRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.audit_service import record_audit_event


@dataclass(frozen=True, slots=True)
class AuthResult:
    access_token: str
    expires_in: int
    refresh_token: str
    user: User


class AuthService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._users = UserRepository(session)
        self._organisations = OrganisationRepository(session)
        self._refresh_tokens = RefreshTokenRepository(session)

    def register(self, payload: RegisterRequest) -> User:
        email = payload.email.lower()
        if self._users.email_exists(email):
            raise ConflictError(
                "email_already_registered",
                "An account with this email address already exists.",
            )

        base_slug = slugify(payload.organisation_name)
        try:
            organisation = self._organisations.add(
                Organisation(
                    name=payload.organisation_name,
                    slug=self._organisations.generate_unique_slug(base_slug),
                )
            )
            user = self._users.add(
                User(
                    organisation_id=organisation.id,
                    email=email,
                    full_name=payload.full_name,
                    password_hash=hash_password(payload.password),
                    role=UserRole.ADMIN,
                    is_active=True,
                    is_verified=False,
                )
            )
            record_audit_event(
                self._session,
                organisation_id=organisation.id,
                actor_user_id=user.id,
                action="auth.registered",
                entity_type="user",
                entity_id=user.id,
                metadata={"organisation_slug": organisation.slug},
            )
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise ConflictError(
                "registration_conflict",
                "The account or organisation could not be created because of a conflict.",
            ) from exc

        self._session.refresh(user)
        return user

    def login(self, payload: LoginRequest) -> AuthResult:
        user = self._users.get_by_email(payload.email.lower())
        if (
            user is None
            or not user.is_active
            or not verify_password(payload.password, user.password_hash)
        ):
            raise UnauthorizedError("invalid_credentials", "Invalid email or password.")

        organisation = self._organisations.get_by_id(user.organisation_id)
        if organisation is None or not organisation.is_active:
            raise ForbiddenError(
                "organisation_inactive",
                "The organisation associated with this account is inactive.",
            )

        now = datetime.now(UTC)
        if password_needs_rehash(user.password_hash):
            user.password_hash = hash_password(payload.password)
        user.last_login_at = now

        raw_refresh_token = generate_refresh_token()
        settings = get_settings()
        self._refresh_tokens.add(
            RefreshToken(
                user_id=user.id,
                family_id=uuid.uuid4(),
                token_hash=hash_refresh_token(raw_refresh_token),
                expires_at=now + timedelta(days=settings.refresh_token_expire_days),
            )
        )
        record_audit_event(
            self._session,
            organisation_id=user.organisation_id,
            actor_user_id=user.id,
            action="auth.login",
            entity_type="user",
            entity_id=user.id,
        )
        self._session.commit()
        self._session.refresh(user)

        access_token, expires_in = create_access_token(user)
        return AuthResult(
            access_token=access_token,
            expires_in=expires_in,
            refresh_token=raw_refresh_token,
            user=user,
        )

    def refresh(self, raw_refresh_token: str | None) -> AuthResult:
        if not raw_refresh_token:
            raise UnauthorizedError(
                "invalid_refresh_token",
                "Refresh token is missing or invalid. Please sign in again.",
            )

        now = datetime.now(UTC)
        token = self._refresh_tokens.get_by_hash_for_update(
            hash_refresh_token(raw_refresh_token)
        )
        if token is None:
            raise UnauthorizedError(
                "invalid_refresh_token",
                "Refresh token is missing or invalid. Please sign in again.",
            )

        user = self._users.get_by_id(token.user_id)

        if token.revoked_at is not None:
            self._refresh_tokens.revoke_family(token.family_id, now)
            if user is not None:
                record_audit_event(
                    self._session,
                    organisation_id=user.organisation_id,
                    actor_user_id=user.id,
                    action="auth.refresh_token_reuse_detected",
                    entity_type="refresh_token_family",
                    entity_id=token.family_id,
                )
            self._session.commit()
            raise UnauthorizedError(
                "refresh_token_reused",
                "This session has been revoked. Please sign in again.",
            )

        if token.expires_at <= now:
            self._refresh_tokens.revoke_family(token.family_id, now)
            self._session.commit()
            raise UnauthorizedError(
                "refresh_token_expired",
                "Your session has expired. Please sign in again.",
            )

        if user is None or not user.is_active:
            self._refresh_tokens.revoke_family(token.family_id, now)
            self._session.commit()
            raise UnauthorizedError(
                "session_invalid",
                "Your session is no longer valid. Please sign in again.",
            )

        organisation = self._organisations.get_by_id(user.organisation_id)
        if organisation is None or not organisation.is_active:
            self._refresh_tokens.revoke_family(token.family_id, now)
            self._session.commit()
            raise UnauthorizedError(
                "session_invalid",
                "Your session is no longer valid. Please sign in again.",
            )

        settings = get_settings()
        new_raw_refresh_token = generate_refresh_token()
        new_token = self._refresh_tokens.add(
            RefreshToken(
                user_id=user.id,
                family_id=token.family_id,
                token_hash=hash_refresh_token(new_raw_refresh_token),
                expires_at=now + timedelta(days=settings.refresh_token_expire_days),
            )
        )
        token.revoked_at = now
        token.replaced_by_id = new_token.id
        self._session.commit()
        self._session.refresh(user)

        access_token, expires_in = create_access_token(user)
        return AuthResult(
            access_token=access_token,
            expires_in=expires_in,
            refresh_token=new_raw_refresh_token,
            user=user,
        )

    def logout(self, raw_refresh_token: str | None) -> None:
        if not raw_refresh_token:
            return

        token = self._refresh_tokens.get_by_hash_for_update(
            hash_refresh_token(raw_refresh_token)
        )
        if token is None or token.revoked_at is not None:
            return

        now = datetime.now(UTC)
        self._refresh_tokens.revoke_family(token.family_id, now)
        user = self._users.get_by_id(token.user_id)
        if user is not None:
            record_audit_event(
                self._session,
                organisation_id=user.organisation_id,
                actor_user_id=user.id,
                action="auth.logout",
                entity_type="user",
                entity_id=user.id,
            )
        self._session.commit()
