"""Pydantic schemas for policy extractions and reviews."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


class PolicyExtractionBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: UUID
    extraction_result_id: UUID | None = None
    extraction_version_id: UUID | None = None
    extractor_version: str = Field(min_length=1, max_length=64)
    extraction_version: str = Field(min_length=1, max_length=64)
    review_status: str = Field(default="pending", max_length=32)
    candidate_data: dict[str, Any] = Field(default_factory=dict)
    confidence_score: float | None = None
    provenance: dict[str, Any] = Field(default_factory=dict)
    organisation_id: UUID | None = None


class PolicyExtractionCreate(PolicyExtractionBase):
    """Schema for creating a policy extraction."""


class PolicyExtractionUpdate(BaseModel):
    """Schema for updating a policy extraction (reviewer corrections)."""

    model_config = ConfigDict(extra="forbid")

    candidate_data: dict[str, Any] | None = None
    confidence_score: float | None = None
    provenance: dict[str, Any] | None = None
    review_status: str | None = Field(default=None, max_length=32)


class PolicyExtractionRead(BaseModel):
    id: str
    document_id: str
    extraction_result_id: str | None
    extraction_version_id: str | None
    extractor_version: str
    extraction_version: str
    review_status: str
    candidate_data: dict[str, Any]
    confidence_score: float | None
    provenance: dict[str, Any]
    reviewer_user_id: str | None
    review_decision_at: str | None
    correction_reason: str | None
    corrected_data: dict[str, Any] | None
    organisation_id: str | None
    created_at: str
    updated_at: str


def serialize_extraction(extraction: Any) -> PolicyExtractionRead:
    return PolicyExtractionRead(
        id=str(extraction.id),
        document_id=str(extraction.document_id),
        extraction_result_id=(
            str(extraction.extraction_result_id)
            if extraction.extraction_result_id
            else None
        ),
        extraction_version_id=(
            str(extraction.extraction_version_id)
            if extraction.extraction_version_id
            else None
        ),
        extractor_version=extraction.extractor_version,
        extraction_version=extraction.extraction_version,
        review_status=extraction.review_status,
        candidate_data=extraction.candidate_data or {},
        confidence_score=extraction.confidence_score,
        provenance=extraction.provenance or {},
        reviewer_user_id=(
            str(extraction.reviewer_user_id) if extraction.reviewer_user_id else None
        ),
        review_decision_at=_iso(extraction.review_decision_at),
        correction_reason=extraction.correction_reason,
        corrected_data=extraction.corrected_data,
        organisation_id=(
            str(extraction.organisation_id) if extraction.organisation_id else None
        ),
        created_at=_iso(extraction.created_at) or "",
        updated_at=_iso(extraction.updated_at) or "",
    )


# ── Extraction review schemas ─────────────────────────────────────────────


class ExtractionReviewCreate(BaseModel):
    """Schema for submitting a reviewer decision on an extraction."""

    model_config = ConfigDict(extra="forbid")

    decision: str = Field(
        description="Review decision: approved | rejected | review_required"
    )
    decision_reason: str | None = Field(default=None, max_length=4000)
    corrected_data: dict[str, Any] | None = None


class ExtractionReviewRead(BaseModel):
    id: str
    extraction_id: str
    reviewer_user_id: str
    decision: str
    decision_reason: str | None
    original_data_snapshot: dict[str, Any]
    corrected_data: dict[str, Any] | None
    created_at: str


def serialize_review(review: Any) -> ExtractionReviewRead:
    return ExtractionReviewRead(
        id=str(review.id),
        extraction_id=str(review.extraction_id),
        reviewer_user_id=str(review.reviewer_user_id),
        decision=review.decision,
        decision_reason=review.decision_reason,
        original_data_snapshot=review.original_data_snapshot or {},
        corrected_data=review.corrected_data,
        created_at=_iso(review.created_at) or "",
    )
