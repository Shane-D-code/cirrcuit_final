"""Phase 2: Organisation membership, invitation, verification, permit and evidence access grant schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.membership import MembershipStatus
from app.models.permit import PermitReviewStatus, PermitType

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"

# ---------------------------------------------------------------------------
# Membership
# ---------------------------------------------------------------------------


class MembershipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    organisation_id: UUID
    status: MembershipStatus
    role: str
    invited_by_user_id: UUID | None
    invited_at: datetime | None
    accepted_at: datetime | None
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime


class MembershipCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    organisation_id: UUID
    role: str = Field(default="VIEWER", max_length=32)
    status: MembershipStatus = Field(default=MembershipStatus.PENDING)
    expires_at: datetime | None = None


class MembershipUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: MembershipStatus | None = None
    role: str | None = Field(default=None, max_length=32)
    expires_at: datetime | None = None


class MembershipSwitch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organisation_id: UUID


# ---------------------------------------------------------------------------
# Invitation
# ---------------------------------------------------------------------------


class InvitationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    email: EmailStr
    role: str
    invited_by_user_id: UUID
    token: str
    expires_at: datetime
    accepted_at: datetime | None
    accepted_by_user_id: UUID | None
    created_at: datetime
    updated_at: datetime


class InvitationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    role: str = Field(default="VIEWER", max_length=32)
    expires_in_days: int = Field(default=7, ge=1, le=90)

    @field_validator("email", mode="before")
    @classmethod
    def strip_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class InvitationAccept(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=1)


# ---------------------------------------------------------------------------
# Organisation verification
# ---------------------------------------------------------------------------


class OrganisationVerificationSubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    legal_name: str | None = Field(default=None, max_length=255)
    registration_number: str | None = Field(default=None, max_length=100)
    organisation_type: str | None = Field(default=None, max_length=100)
    registered_address: str | None = None
    contact_email: EmailStr | None = None
    contact_phone: str | None = Field(default=None, max_length=50)
    verification_documents: list[dict] | None = None

    @field_validator(
        "legal_name",
        "registration_number",
        "organisation_type",
        "registered_address",
        "contact_phone",
        mode="before",
    )
    @classmethod
    def strip_strings(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class OrganisationVerificationReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verification_status: str = Field(max_length=32)
    rejection_reason: str | None = Field(default=None, max_length=1000)
    reviewer_notes: str | None = Field(default=None, max_length=1000)


class OrganisationVerificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    legal_name: str | None
    registration_number: str | None
    organisation_type: str | None
    registered_address: str | None
    contact_email: str | None
    contact_phone: str | None
    verification_status: str
    verification_documents: list[dict] | None
    submitted_by_user_id: UUID | None
    reviewer_user_id: UUID | None
    reviewed_at: datetime | None
    rejection_reason: str | None
    verification_history: list[dict] | None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Business types
# ---------------------------------------------------------------------------


class BusinessTypeRead(BaseModel):
    value: str
    label: str


BUSINESS_TYPES: list[BusinessTypeRead] = [
    BusinessTypeRead(value="WASTE_GENERATOR", label="Waste Generator"),
    BusinessTypeRead(value="BUYER", label="Buyer"),
    BusinessTypeRead(value="RECYCLER", label="Recycler"),
    BusinessTypeRead(value="TRANSPORTER", label="Transporter"),
]


# ---------------------------------------------------------------------------
# Permit
# ---------------------------------------------------------------------------


class PermitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    facility_id: UUID
    organisation_id: UUID
    permit_type: PermitType
    permit_reference: str
    issuing_authority: str
    issue_date: datetime
    expiry_date: datetime
    supporting_document_id: UUID | None
    review_status: PermitReviewStatus
    requirement_metadata: dict | None
    created_at: datetime
    updated_at: datetime


class PermitCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    facility_id: UUID
    permit_type: PermitType
    permit_reference: str = Field(min_length=1, max_length=255)
    issuing_authority: str = Field(min_length=1, max_length=255)
    issue_date: datetime
    expiry_date: datetime
    supporting_document_id: UUID | None = None
    review_status: PermitReviewStatus = Field(default=PermitReviewStatus.PENDING)
    requirement_metadata: dict | None = None


class PermitUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permit_type: PermitType | None = None
    permit_reference: str | None = Field(default=None, min_length=1, max_length=255)
    issuing_authority: str | None = Field(default=None, min_length=1, max_length=255)
    issue_date: datetime | None = None
    expiry_date: datetime | None = None
    supporting_document_id: UUID | None = None
    review_status: PermitReviewStatus | None = None
    requirement_metadata: dict | None = None


class PermitReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_status: PermitReviewStatus
    rejection_reason: str | None = Field(default=None, max_length=1000)


# ---------------------------------------------------------------------------
# Evidence access grant
# ---------------------------------------------------------------------------


class EvidenceAccessGrantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    grantee_organisation_id: UUID
    grantee_user_id: UUID | None
    transaction_id: UUID | None
    granted_by_user_id: UUID
    expires_at: datetime
    revoked_at: datetime | None
    created_at: datetime
    updated_at: datetime


class EvidenceAccessGrantCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: UUID
    grantee_organisation_id: UUID
    grantee_user_id: UUID | None = None
    transaction_id: UUID | None = None
    expires_in_days: int = Field(default=30, ge=1, le=365)


class EvidenceAccessGrantRevoke(BaseModel):
    model_config = ConfigDict(extra="forbid")


__all__ = [
    "BUSINESS_TYPES",
    "BusinessTypeRead",
    "EvidenceAccessGrantCreate",
    "EvidenceAccessGrantRead",
    "EvidenceAccessGrantRevoke",
    "InvitationAccept",
    "InvitationCreate",
    "InvitationRead",
    "MembershipCreate",
    "MembershipRead",
    "MembershipSwitch",
    "MembershipUpdate",
    "OrganisationVerificationRead",
    "OrganisationVerificationReview",
    "OrganisationVerificationSubmit",
    "PermitCreate",
    "PermitRead",
    "PermitReview",
    "PermitUpdate",
]
