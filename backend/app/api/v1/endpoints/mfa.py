"""MFA endpoints (Module E — Security)."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.api.dependencies import AdminUser, CurrentUser, MfaServiceDep
from app.core.config import get_settings
from app.schemas.mfa import (
    MfaDisable,
    MfaEnrolmentConfirm,
    MfaEnrolmentStart,
    MfaStatus,
    MfaVerify,
)

router = APIRouter(prefix="/mfa", tags=["mfa"])

settings = get_settings()


def _mfa_required(user) -> bool:
    return user.role.value in settings.mfa_required_role_list


@router.post(
    "/enrol/start",
    response_model=MfaEnrolmentStart,
    status_code=status.HTTP_200_OK,
    summary="Start MFA enrolment (returns secret, QR URI, recovery codes)",
)
def enrol_start(
    current_user: CurrentUser,
    service: MfaServiceDep,
) -> MfaEnrolmentStart:
    result = service.generate_enrolment(current_user.id)
    return MfaEnrolmentStart(**result)


@router.post(
    "/enrol/confirm",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Confirm MFA enrolment with a valid TOTP code",
)
def enrol_confirm(
    payload: MfaEnrolmentConfirm,
    current_user: CurrentUser,
    service: MfaServiceDep,
) -> None:
    service.confirm_enrolment(
        current_user.id,
        secret=payload.secret,
        code=payload.code,
        recovery_codes=payload.recovery_codes,
    )


@router.get(
    "/status",
    response_model=MfaStatus,
    summary="Return MFA status for the current user",
)
def mfa_status(
    current_user: CurrentUser,
    service: MfaServiceDep,
) -> MfaStatus:
    return MfaStatus(
        enabled=service.is_enabled(current_user.id),
        required=_mfa_required(current_user),
    )


@router.post(
    "/verify",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Verify a TOTP or recovery code (MFA challenge)",
)
def mfa_verify(
    payload: MfaVerify,
    current_user: CurrentUser,
    service: MfaServiceDep,
) -> None:
    if not service.is_enabled(current_user.id):
        return
    if not service.verify_code(current_user.id, code=payload.code):
        from app.core.exceptions import ValidationError

        raise ValidationError("mfa_invalid_code", "The verification code is invalid.")


@router.post(
    "/disable",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Disable MFA (requires a valid code)",
)
def mfa_disable(
    payload: MfaDisable,
    current_user: CurrentUser,
    service: MfaServiceDep,
) -> None:
    if not service.verify_code(current_user.id, code=payload.code):
        from app.core.exceptions import ValidationError

        raise ValidationError("mfa_invalid_code", "The verification code is invalid.")
    service.disable(actor_user_id=current_user.id)


# Admin-only: manage MFA for another user.


@router.get(
    "/users/{user_id}/status",
    response_model=MfaStatus,
    summary="Admin: return MFA status for a user",
)
def admin_mfa_status(
    user_id: str,
    current_user: AdminUser,
    service: MfaServiceDep,
) -> MfaStatus:
    from uuid import UUID

    try:
        target_id = UUID(user_id)
    except ValueError:
        from app.core.exceptions import ValidationError

        raise ValidationError("invalid_user_id", "Invalid user id.")
    return MfaStatus(
        enabled=service.is_enabled(target_id),
        required=_mfa_required(current_user),
    )


@router.post(
    "/users/{user_id}/disable",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Admin: disable MFA for a user (break-glass)",
)
def admin_mfa_disable(
    user_id: str,
    current_user: AdminUser,
    service: MfaServiceDep,
) -> None:
    from uuid import UUID

    try:
        target_id = UUID(user_id)
    except ValueError:
        from app.core.exceptions import ValidationError

        raise ValidationError("invalid_user_id", "Invalid user id.")
    service.disable(actor_user_id=current_user.id, target_user_id=target_id)
