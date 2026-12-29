"""MFA request/response schemas (Module E — Security)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class MfaEnrolmentStart(BaseModel):
    """Response for starting MFA enrolment."""

    secret: str
    provisioning_uri: str
    recovery_codes: list[str]


class MfaEnrolmentConfirm(BaseModel):
    """Request to confirm MFA enrolment with a TOTP code."""

    secret: str
    code: str = Field(min_length=6, max_length=8)
    recovery_codes: list[str]


class MfaVerify(BaseModel):
    """Request to verify a TOTP or recovery code."""

    code: str = Field(min_length=6, max_length=8)


class MfaStatus(BaseModel):
    """MFA status for a user."""

    enabled: bool
    required: bool = False


class MfaDisable(BaseModel):
    """Request to disable MFA."""

    code: str = Field(min_length=6, max_length=8)
