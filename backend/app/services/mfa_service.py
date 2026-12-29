"""MFA (TOTP) service (Module E — Security).

Time-based one-time password enrolment and verification for administrators.
The TOTP secret is encrypted at rest (FIELD_ENCRYPTION_KEY) and recovery codes
are stored so users can regain access if they lose their device.

MFA is enforced for roles in settings.mfa_required_role_list (default ADMIN).
"""

from __future__ import annotations

import base64
import logging
import os
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import pyotp
from sqlalchemy import select

from app.core.config import get_settings
from app.core.encryption import decrypt_value, encrypt_value
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.security_models import MfaSecret
from app.models.user import User
from app.services.audit_service import record_audit_event

logger = logging.getLogger("circuit.mfa")


def mfa_required_for_user(user: User) -> bool:
    """True if MFA is mandatory for the user's role."""
    return user.role.value in get_settings().mfa_required_role_list


class MfaService:
    def __init__(self, session) -> None:
        self._session = session

    # -- enrolment -----------------------------------------------------------

    def generate_enrolment(self, user_id: UUID) -> dict[str, Any]:
        """Create a TOTP secret and return provisioning URI + recovery codes.

        The secret is transient (not persisted) until confirm_enrolment()
        verifies a valid code, proving the user scanned the QR code.
        """
        user = self._session.get(User, user_id)
        if user is None:
            raise NotFoundError("user_not_found", "User not found.")

        secret = pyotp.random_base32()
        issuer = get_settings().mfa_issuer
        totp = pyotp.TOTP(secret, issuer=issuer)
        provisioning_uri = totp.provisioning_uri(name=user.email, issuer_name=issuer)

        recovery_codes = [
            base64.b64encode(os.urandom(6)).decode("ascii") for _ in range(8)
        ]

        return {
            "secret": secret,
            "provisioning_uri": provisioning_uri,
            "recovery_codes": recovery_codes,
        }

    def confirm_enrolment(
        self, user_id: UUID, *, secret: str, code: str, recovery_codes: list[str]
    ) -> MfaSecret:
        """Verify a TOTP code against ``secret`` and persist enrolment."""
        totp = pyotp.TOTP(secret)
        if not totp.verify(code, valid_window=1):
            raise ValidationError(
                "mfa_invalid_code", "The verification code is invalid."
            )

        now = datetime.now(UTC)
        mfa = self._get_mfa(user_id)
        if mfa is not None and mfa.is_enabled:
            raise ConflictError("mfa_already_enabled", "MFA is already enabled.")

        user = self._session.get(User, user_id)
        if mfa is None:
            mfa = MfaSecret(
                user_id=user_id,
                encrypted_secret=encrypt_value(secret),
                recovery_codes=list(recovery_codes),
                is_enabled=True,
                verified_at=now,
            )
            self._session.add(mfa)
        else:
            mfa.encrypted_secret = encrypt_value(secret)
            mfa.recovery_codes = list(recovery_codes)
            mfa.is_enabled = True
            mfa.verified_at = now
        self._session.flush()
        self._session.commit()
        record_audit_event(
            self._session,
            organisation_id=user.organisation_id,
            actor_user_id=user_id,
            action="mfa.enabled",
            entity_type="user",
            entity_id=user_id,
        )
        return mfa

    # -- verification --------------------------------------------------------

    def verify_code(self, user_id: UUID, *, code: str) -> bool:
        """Verify a TOTP or single-use recovery code for ``user_id``."""
        mfa = self._get_mfa(user_id)
        if mfa is None or not mfa.is_enabled:
            return False
        secret = decrypt_value(mfa.encrypted_secret)
        if secret is None:
            return False
        totp = pyotp.TOTP(secret)
        if totp.verify(code, valid_window=1):
            return True
        if code in mfa.recovery_codes:
            mfa.recovery_codes = [c for c in mfa.recovery_codes if c != code]
            self._session.flush()
            return True
        return False

    def is_enabled(self, user_id: UUID) -> bool:
        mfa = self._get_mfa(user_id)
        return bool(mfa is not None and mfa.is_enabled)

    def disable(self, actor_user_id: UUID, target_user_id: UUID | None = None) -> None:
        target_id = target_user_id or actor_user_id
        mfa = self._get_mfa(target_id)
        if mfa is None:
            return
        mfa.is_enabled = False
        self._session.flush()
        user = self._session.get(User, target_id)
        record_audit_event(
            self._session,
            organisation_id=user.organisation_id if user else None,
            actor_user_id=actor_user_id,
            action="mfa.disabled",
            entity_type="user",
            entity_id=target_id,
        )

    # -- internal ------------------------------------------------------------

    def _get_mfa(self, user_id: UUID) -> MfaSecret | None:
        stmt = select(MfaSecret).where(MfaSecret.user_id == user_id)
        return self._session.execute(stmt).scalar_one_or_none()


def get_mfa_service(session) -> MfaService:
    return MfaService(session)
