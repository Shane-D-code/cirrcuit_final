"""Session service (Module E — Security — Session revocation).

Sessions are derived from the ``refresh_tokens`` table: each refresh-token
family is a session. Users can list their active sessions and revoke any of
them (or all of them), which invalidates the corresponding refresh tokens.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select

from app.core.exceptions import NotFoundError
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.services.audit_service import record_audit_event


class SessionInfo:
    def __init__(
        self,
        *,
        family_id: UUID,
        user_id: UUID,
        created_at: datetime,
        expires_at: datetime,
        revoked_at: datetime | None,
        last_used_at: datetime | None,
        is_active: bool,
    ) -> None:
        self.family_id = family_id
        self.user_id = user_id
        self.created_at = created_at
        self.expires_at = expires_at
        self.revoked_at = revoked_at
        self.last_used_at = last_used_at
        self.is_active = is_active

    def to_dict(self) -> dict[str, Any]:
        return {
            "family_id": str(self.family_id),
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "revoked_at": self.revoked_at.isoformat() if self.revoked_at else None,
            "last_used_at": self.last_used_at.isoformat()
            if self.last_used_at
            else None,
            "is_active": self.is_active,
        }


class SessionService:
    def __init__(self, session) -> None:
        self._session = session

    def list_sessions(self, user_id: UUID) -> list[SessionInfo]:
        stmt = (
            select(RefreshToken)
            .where(RefreshToken.user_id == user_id)
            .order_by(RefreshToken.created_at.desc())
        )
        rows = self._session.execute(stmt).scalars().all()
        now = datetime.now(UTC)
        return [
            SessionInfo(
                family_id=row.family_id,
                user_id=row.user_id,
                created_at=row.created_at,
                expires_at=row.expires_at,
                revoked_at=row.revoked_at,
                last_used_at=None,
                is_active=row.revoked_at is None and row.expires_at > now,
            )
            for row in rows
        ]

    def revoke_session(self, *, actor_user_id: UUID, family_id: UUID) -> None:
        stmt = select(RefreshToken).where(
            RefreshToken.family_id == family_id,
            RefreshToken.user_id == actor_user_id,
        )
        rows = self._session.execute(stmt).scalars().all()
        if not rows:
            raise NotFoundError("session_not_found", "Session not found.")
        now = datetime.now(UTC)
        for row in rows:
            if row.revoked_at is None:
                row.revoked_at = now
        self._session.flush()
        user = self._session.get(User, actor_user_id)
        record_audit_event(
            self._session,
            organisation_id=user.organisation_id if user else None,
            actor_user_id=actor_user_id,
            action="session.revoked",
            entity_type="refresh_token_family",
            entity_id=family_id,
        )

    def revoke_all_sessions(self, *, actor_user_id: UUID) -> int:
        stmt = select(RefreshToken).where(
            RefreshToken.user_id == actor_user_id,
            RefreshToken.revoked_at.is_(None),
        )
        rows = self._session.execute(stmt).scalars().all()
        now = datetime.now(UTC)
        for row in rows:
            row.revoked_at = now
        self._session.flush()
        user = self._session.get(User, actor_user_id)
        record_audit_event(
            self._session,
            organisation_id=user.organisation_id if user else None,
            actor_user_id=actor_user_id,
            action="session.revoked_all",
            entity_type="refresh_token_family",
        )
        return len(rows)


def get_session_service(session) -> SessionService:
    return SessionService(session)
