"""Pydantic schemas for policy documents."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


class PolicyDocumentBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=512)
    issuing_authority_id: UUID | None = None
    document_type: Literal[
        "ACT", "RULE", "GAZETTE_NOTIFICATION", "AMENDMENT",
        "GOVERNMENT_ORDER", "DIRECTION", "CIRCULAR", "REGULATORY_GUIDELINE",
        "TECHNICAL_STANDARD", "DRAFT_NOTIFICATION", "CONSENT_PERMIT_REQUIREMENT",
        "OFFICIAL_ADMINISTRATIVE_PUBLICATION",
    ] = Field(min_length=1, max_length=64)
    jurisdiction: str | None = Field(default=None, max_length=100)
    publication_date: date | None = None
    effective_date: date | None = None
    source_url: str | None = None
    sha256_checksum: str | None = Field(default=None, max_length=64)
    storage_key: str | None = Field(default=None, max_length=512)
    verification_status: Literal["unverified", "verified"] = Field(
        default="unverified", max_length=32
    )
    review_status: str = Field(default="pending", max_length=32)
    supersedes_document_id: UUID | None = None
    organisation_id: UUID | None = None


class PolicyDocumentCreate(PolicyDocumentBase):
    """Schema for creating a policy document."""


class PolicyDocumentUpdate(BaseModel):
    """Schema for updating a policy document."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=512)
    issuing_authority_id: UUID | None = None
    document_type: Literal[
        "ACT", "RULE", "GAZETTE_NOTIFICATION", "AMENDMENT",
        "GOVERNMENT_ORDER", "DIRECTION", "CIRCULAR", "REGULATORY_GUIDELINE",
        "TECHNICAL_STANDARD", "DRAFT_NOTIFICATION", "CONSENT_PERMIT_REQUIREMENT",
        "OFFICIAL_ADMINISTRATIVE_PUBLICATION",
    ] | None = Field(default=None, min_length=1, max_length=64)
    jurisdiction: str | None = Field(default=None, max_length=100)
    publication_date: date | None = None
    effective_date: date | None = None
    source_url: str | None = None
    sha256_checksum: str | None = Field(default=None, max_length=64)
    storage_key: str | None = Field(default=None, max_length=512)
    verification_status: Literal["unverified", "verified"] | None = Field(
        default=None, max_length=32
    )
    review_status: str | None = Field(default=None, max_length=32)
    supersedes_document_id: UUID | None = None


class PolicyDocumentRead(BaseModel):
    id: str
    document_id: str
    title: str
    issuing_authority_id: str | None
    document_type: str
    jurisdiction: str | None
    publication_date: str | None
    effective_date: str | None
    source_url: str | None
    sha256_checksum: str | None
    storage_key: str | None
    verification_status: str
    review_status: str
    supersedes_document_id: str | None
    organisation_id: str | None
    is_global_reference: bool
    created_at: str
    updated_at: str


def serialize_document(document: Any) -> PolicyDocumentRead:
    return PolicyDocumentRead(
        id=str(document.id),
        document_id=document.document_id,
        title=document.title,
        issuing_authority_id=(
            str(document.issuing_authority_id)
            if document.issuing_authority_id
            else None
        ),
        document_type=document.document_type,
        jurisdiction=document.jurisdiction,
        publication_date=_iso(document.publication_date),
        effective_date=_iso(document.effective_date),
        source_url=document.source_url,
        sha256_checksum=document.sha256_checksum,
        storage_key=document.storage_key,
        verification_status=document.verification_status,
        review_status=document.review_status,
        supersedes_document_id=(
            str(document.supersedes_document_id)
            if document.supersedes_document_id
            else None
        ),
        organisation_id=(
            str(document.organisation_id) if document.organisation_id else None
        ),
        is_global_reference=document.is_global_reference,
        created_at=_iso(document.created_at) or "",
        updated_at=_iso(document.updated_at) or "",
    )


class PolicyDocumentVersionRead(BaseModel):
    id: str
    document_id: str
    version_number: int
    snapshot_data: dict[str, Any]
    effective_period_start: str | None
    effective_period_end: str | None
    change_summary: str | None
    created_at: str


class PolicyAmendmentRead(BaseModel):
    id: str
    amends_document_id: str
    amended_document_id: str
    amendment_type: str
    changed_clauses_summary: str | None
    legal_significance: str | None
    reviewer_user_id: str | None
    created_at: str


class PolicyIngestionHistoryRead(BaseModel):
    id: str
    document_id: str | None
    source_url: str
    retrieval_timestamp: str
    http_status: int | None
    hash_before: str | None
    hash_after: str | None
    success: bool
    error_message: str | None
    created_at: str
