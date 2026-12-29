"""Pydantic v2 schemas for Milestone 8D: Regulatory Change Intelligence.

Covers policy change events, impact classification, review workflow and
reassessment triggers.
"""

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


def _uuid_str(value: UUID | None) -> str | None:
    return str(value) if value is not None else None


# ─────────────────────────────────────────────────────────────────────────────
# Policy change event schemas
# ─────────────────────────────────────────────────────────────────────────────


class PolicyChangeEventBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    change_type: str = Field(
        description="new_document | amendment | supersession | repeal | changed_clause | changed_threshold | changed_effective_date | changed_exemption | changed_reference"
    )
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    source_document_id: UUID | None = None
    source_document_version_id: UUID | None = None
    previous_document_version_id: UUID | None = None
    affected_obligation_ids: list[UUID] = Field(default_factory=list)
    affected_rule_ids: list[UUID] = Field(default_factory=list)
    affected_profile_ids: list[UUID] = Field(default_factory=list)
    affected_organisation_ids: list[UUID] = Field(default_factory=list)
    affected_facility_ids: list[UUID] = Field(default_factory=list)
    affected_material_ids: list[UUID] = Field(default_factory=list)
    impact_classification: str = Field(default="REQUIRES_REVIEW", max_length=64)
    reassessment_required: bool = False
    ai_suggested: bool = False
    organisation_id: UUID | None = None


class PolicyChangeEventCreate(PolicyChangeEventBase):
    """Schema for creating a policy change event."""


class PolicyChangeEventUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    impact_classification: str | None = Field(default=None, max_length=64)
    reassessment_required: bool | None = None


class PolicyChangeEventRead(BaseModel):
    id: str
    change_type: str
    title: str
    description: str | None
    source_document_id: str | None
    source_document_version_id: str | None
    previous_document_version_id: str | None
    affected_obligation_ids: list[str]
    affected_rule_ids: list[str]
    affected_profile_ids: list[str]
    affected_organisation_ids: list[str]
    affected_facility_ids: list[str]
    affected_material_ids: list[str]
    impact_classification: str
    reassessment_required: bool
    reassessment_scheduled_at: str | None
    review_status: str
    reviewer_user_id: str | None
    reviewer_decision: str | None
    reviewer_notes: str | None
    ai_suggested: bool
    organisation_id: str | None
    created_at: str
    updated_at: str


def serialize_change_event(event: Any) -> PolicyChangeEventRead:
    return PolicyChangeEventRead(
        id=str(event.id),
        change_type=event.change_type,
        title=event.title,
        description=event.description,
        source_document_id=_uuid_str(event.source_document_id),
        source_document_version_id=_uuid_str(event.source_document_version_id),
        previous_document_version_id=_uuid_str(event.previous_document_version_id),
        affected_obligation_ids=[str(o) for o in (event.affected_obligation_ids or [])],
        affected_rule_ids=[str(r) for r in (event.affected_rule_ids or [])],
        affected_profile_ids=[str(p) for p in (event.affected_profile_ids or [])],
        affected_organisation_ids=[
            str(o) for o in (event.affected_organisation_ids or [])
        ],
        affected_facility_ids=[str(f) for f in (event.affected_facility_ids or [])],
        affected_material_ids=[str(m) for m in (event.affected_material_ids or [])],
        impact_classification=event.impact_classification,
        reassessment_required=event.reassessment_required,
        reassessment_scheduled_at=_iso(event.reassessment_scheduled_at),
        review_status=event.review_status,
        reviewer_user_id=_uuid_str(event.reviewer_user_id),
        reviewer_decision=event.reviewer_decision,
        reviewer_notes=event.reviewer_notes,
        ai_suggested=event.ai_suggested,
        organisation_id=_uuid_str(event.organisation_id),
        created_at=_iso(event.created_at) or "",
        updated_at=_iso(event.updated_at) or "",
    )


class ChangeEventReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(description="approved | rejected | review_required")
    decision_reason: str | None = Field(default=None, max_length=4000)
    reviewer_notes: str | None = Field(default=None, max_length=4000)


class ImpactClassificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    change_type: str
    affected_obligation_count: int = 0
    affected_rule_count: int = 0
    affected_profile_count: int = 0
    affected_organisation_count: int = 0
    ai_suggested: bool = False


class ImpactClassificationResponse(BaseModel):
    classification: str
    explanation: str


# ─────────────────────────────────────────────────────────────────────────────
# Reassessment trigger schemas
# ─────────────────────────────────────────────────────────────────────────────


class ReassessmentTriggerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID


class ReassessmentTriggerResponse(BaseModel):
    event_id: str
    should_reassess: bool
    triggers: list[str]
    impact_classification: str
    review_status: str
