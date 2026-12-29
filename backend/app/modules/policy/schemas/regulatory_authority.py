"""Pydantic schemas for the policy module.

Contracts map 1:1 to model columns so API responses are directly traceable to
the database. ``extra="forbid"`` is used on all write schemas to reject
unknown fields.
"""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


# ── Reference constants ───────────────────────────────────────────────────

DOCUMENT_TYPE_VALUES = (
    "ACT",
    "RULE",
    "GAZETTE_NOTIFICATION",
    "AMENDMENT",
    "GOVERNMENT_ORDER",
    "DIRECTION",
    "CIRCULAR",
    "REGULATORY_GUIDELINE",
    "TECHNICAL_STANDARD",
    "DRAFT_NOTIFICATION",
    "CONSENT_PERMIT_REQUIREMENT",
    "OFFICIAL_ADMINISTRATIVE_PUBLICATION",
)

VERIFICATION_STATUSES = ("unverified", "verified")

REVIEW_STATUSES = (
    "pending",
    "completed",
    "review_required",
    "approved",
    "rejected",
    "superseded",
    "withdrawn",
)

CLAUSE_TYPE_VALUES = (
    "OBLIGATION",
    "PROHIBITION",
    "PERMISSION",
    "EXCEPTION",
    "EXEMPTION",
    "DEFINITION",
    "CONDITION",
)

REVIEW_DECISION_VALUES = ("approved", "rejected", "review_required")

# ── Regulatory authority schemas ──────────────────────────────────────────


class RegulatoryAuthorityBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    jurisdiction: str | None = Field(default=None, max_length=100)
    authority_type: str | None = Field(default=None, max_length=64)
    source_tier: str | None = Field(default=None, max_length=64)
    verification_status: Literal["unverified", "verified"] = Field(
        default="unverified", max_length=32
    )
    contact_metadata: dict[str, Any] = Field(default_factory=dict)
    organisation_id: UUID | None = None


class RegulatoryAuthorityCreate(RegulatoryAuthorityBase):
    """Schema for creating a regulatory authority."""


class RegulatoryAuthorityUpdate(BaseModel):
    """Schema for updating a regulatory authority."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    jurisdiction: str | None = Field(default=None, max_length=100)
    authority_type: str | None = Field(default=None, max_length=64)
    source_tier: str | None = Field(default=None, max_length=64)
    verification_status: Literal["unverified", "verified"] | None = Field(
        default=None, max_length=32
    )
    contact_metadata: dict[str, Any] | None = None
    organisation_id: UUID | None = None


class RegulatoryAuthorityRead(BaseModel):
    id: str
    name: str
    jurisdiction: str | None
    authority_type: str | None
    source_tier: str | None
    verification_status: str
    contact_metadata: dict[str, Any]
    organisation_id: str | None
    is_global_reference: bool
    created_at: str
    updated_at: str


def serialize_authority(authority: Any) -> RegulatoryAuthorityRead:
    return RegulatoryAuthorityRead(
        id=str(authority.id),
        name=authority.name,
        jurisdiction=authority.jurisdiction,
        authority_type=authority.authority_type,
        source_tier=authority.source_tier,
        verification_status=authority.verification_status,
        contact_metadata=authority.contact_metadata or {},
        organisation_id=(
            str(authority.organisation_id) if authority.organisation_id else None
        ),
        is_global_reference=authority.is_global_reference,
        created_at=_iso(authority.created_at) or "",
        updated_at=_iso(authority.updated_at) or "",
    )
