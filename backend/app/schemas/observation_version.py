from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ObservationReviewStatus(StrEnum):
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    PENDING_REVIEW = "PENDING_REVIEW"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"


class ObservationVersionCreate(BaseModel):
    """Schema for creating an observation version."""

    model_config = ConfigDict(extra="forbid")

    observation_id: UUID
    version_number: int
    raw_value: str = Field(min_length=1)
    numeric_value: float | None = None
    raw_unit: str | None = None
    canonical_unit: str | None = None
    measurement_basis: str | None = None
    measurement_method: str | None = None
    test_standard: str | None = None
    sample_identifier: str | None = None
    sample_date: str | None = None  # ISO 8601 date string
    measurement_date: str | None = None  # ISO 8601 date string
    observed_at: str  # ISO 8601 datetime string
    source_type: str | None = None
    evidence_id: UUID | None = None
    extraction_version_id: UUID | None = None
    organisation_id: UUID
    facility_reference: str | None = None
    review_status: ObservationReviewStatus = ObservationReviewStatus.UNVERIFIED
    confidence_score: float | None = None
    correction_reason: str | None = None
    corrected_by_user_id: UUID | None = None


class ObservationVersionUpdate(BaseModel):
    """Schema for updating an observation version."""

    model_config = ConfigDict(extra="forbid")

    version_number: int | None = None
    raw_value: str | None = None
    numeric_value: float | None = None
    raw_unit: str | None = None
    canonical_unit: str | None = None
    measurement_basis: str | None = None
    measurement_method: str | None = None
    test_standard: str | None = None
    sample_identifier: str | None = None
    sample_date: str | None = None
    measurement_date: str | None = None
    observed_at: str | None = None
    source_type: str | None = None
    evidence_id: UUID | None = None
    extraction_version_id: UUID | None = None
    organisation_id: UUID | None = None
    facility_reference: str | None = None
    review_status: ObservationReviewStatus | None = None
    confidence_score: float | None = None
    correction_reason: str | None = None
    corrected_by_user_id: UUID | None = None


class ObservationVersionRead(BaseModel):
    """Schema for reading an observation version."""

    id: str
    observation_id: str
    version_number: int
    raw_value: str
    numeric_value: float | None
    raw_unit: str | None
    canonical_unit: str | None
    measurement_basis: str | None
    measurement_method: str | None
    test_standard: str | None
    sample_identifier: str | None
    sample_date: str | None
    measurement_date: str | None
    observed_at: str
    source_type: str | None
    evidence_id: str | None
    extraction_version_id: str | None
    organisation_id: str
    facility_reference: str | None
    review_status: ObservationReviewStatus
    confidence_score: float | None
    correction_reason: str | None
    corrected_by_user_id: str | None
    created_at: str


class ObservationVersionSummary(BaseModel):
    """Summary schema for observation version listing."""

    id: str
    version_number: int
    raw_value: str
    review_status: ObservationReviewStatus
    corrected_by_user_id: str | None
