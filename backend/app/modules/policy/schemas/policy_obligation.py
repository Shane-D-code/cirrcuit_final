"""Pydantic v2 schemas for Milestone 8B: obligations, applicability rules,
compliance profiles and compliance assessments.

All write schemas use ``extra="forbid"``. OrganisationId is never accepted
from the client; it is always derived from ``current_user.organisation_id``.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


# ─────────────────────────────────────────────────────────────────────────────
# Policy Obligation schemas
# ─────────────────────────────────────────────────────────────────────────────


class PolicyObligationBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    obligation_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    obligation_category: Literal["STORAGE", "DISPOSAL", "TRANSPORT", "REPORTING", "PERMIT", "MONITORING", "RECORD_KEEPING", "TRAINING", "OTHER"] = Field(
        min_length=1, max_length=64
    )
    source_clause_id: UUID | None = None
    source_document_id: UUID | None = None
    source_document_version_id: UUID | None = None
    source_authority_id: UUID | None = None
    responsible_entity_type_id: UUID | None = None
    applicable_organisation_type: str | None = Field(default=None, max_length=64)
    applicable_facility_type: str | None = Field(default=None, max_length=64)
    industrial_activity_id: UUID | None = None
    material_category_id: UUID | None = None
    intended_application: str | None = Field(default=None, max_length=255)
    geographic_jurisdiction_id: UUID | None = None
    required_evidence_type_ids: list[UUID] = Field(default_factory=list)
    effective_date: date | None = None
    expiry_date: date | None = None
    supersedes_obligation_id: UUID | None = None
    severity_classification: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"] = Field(
        default="MEDIUM", max_length=32
    )
    verification_state: Literal["unverified", "verified"] = Field(
        default="unverified", max_length=32
    )
    approval_state: Literal["DRAFT", "EXTRACTION_PENDING", "UNDER_REVIEW", "APPROVED", "ACTIVE", "SUPERSEDED", "WITHDRAWN", "REJECTED", "EXPIRED"] = Field(
        default="DRAFT", max_length=32
    )
    version: int = Field(default=1, ge=1)
    organisation_id: UUID | None = None


class PolicyObligationCreate(PolicyObligationBase):
    """Schema for creating a policy obligation."""


class PolicyObligationUpdate(BaseModel):
    """Schema for updating a policy obligation."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    obligation_category: Literal["STORAGE", "DISPOSAL", "TRANSPORT", "REPORTING", "PERMIT", "MONITORING", "RECORD_KEEPING", "TRAINING", "OTHER"] | None = Field(
        default=None, min_length=1, max_length=64
    )
    source_clause_id: UUID | None = None
    source_document_id: UUID | None = None
    source_document_version_id: UUID | None = None
    source_authority_id: UUID | None = None
    responsible_entity_type_id: UUID | None = None
    applicable_organisation_type: str | None = Field(default=None, max_length=64)
    applicable_facility_type: str | None = Field(default=None, max_length=64)
    industrial_activity_id: UUID | None = None
    material_category_id: UUID | None = None
    intended_application: str | None = Field(default=None, max_length=255)
    geographic_jurisdiction_id: UUID | None = None
    required_evidence_type_ids: list[UUID] | None = None
    effective_date: date | None = None
    expiry_date: date | None = None
    supersedes_obligation_id: UUID | None = None
    severity_classification: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"] | None = Field(
        default=None, max_length=32
    )
    verification_state: Literal["unverified", "verified"] | None = Field(
        default=None, max_length=32
    )
    approval_state: Literal["DRAFT", "EXTRACTION_PENDING", "UNDER_REVIEW", "APPROVED", "ACTIVE", "SUPERSEDED", "WITHDRAWN", "REJECTED", "EXPIRED"] | None = Field(
        default=None, max_length=32
    )
    version: int | None = Field(default=None, ge=1)


class PolicyObligationRead(BaseModel):
    id: str
    obligation_id: str
    title: str
    description: str | None
    obligation_category: str
    source_clause_id: str | None
    source_document_id: str | None
    source_document_version_id: str | None
    source_authority_id: str | None
    responsible_entity_type_id: str | None
    applicable_organisation_type: str | None
    applicable_facility_type: str | None
    industrial_activity_id: str | None
    material_category_id: str | None
    intended_application: str | None
    geographic_jurisdiction_id: str | None
    required_evidence_type_ids: list[str]
    effective_date: str | None
    expiry_date: str | None
    supersedes_obligation_id: str | None
    severity_classification: str
    verification_state: str
    approval_state: str
    version: int
    organisation_id: str | None
    is_global_reference: bool
    is_active: bool
    is_approved: bool
    created_at: str
    updated_at: str


def _uuid_str(value: UUID | None) -> str | None:
    return str(value) if value is not None else None


def serialize_obligation(obligation: Any) -> PolicyObligationRead:
    return PolicyObligationRead(
        id=str(obligation.id),
        obligation_id=obligation.obligation_id,
        title=obligation.title,
        description=obligation.description,
        obligation_category=obligation.obligation_category,
        source_clause_id=_uuid_str(obligation.source_clause_id),
        source_document_id=_uuid_str(obligation.source_document_id),
        source_document_version_id=_uuid_str(obligation.source_document_version_id),
        source_authority_id=_uuid_str(obligation.source_authority_id),
        responsible_entity_type_id=_uuid_str(obligation.responsible_entity_type_id),
        applicable_organisation_type=obligation.applicable_organisation_type,
        applicable_facility_type=obligation.applicable_facility_type,
        industrial_activity_id=_uuid_str(obligation.industrial_activity_id),
        material_category_id=_uuid_str(obligation.material_category_id),
        intended_application=obligation.intended_application,
        geographic_jurisdiction_id=_uuid_str(obligation.geographic_jurisdiction_id),
        required_evidence_type_ids=[
            str(eid) for eid in (obligation.required_evidence_type_ids or [])
        ],
        effective_date=_iso(obligation.effective_date),
        expiry_date=_iso(obligation.expiry_date),
        supersedes_obligation_id=_uuid_str(obligation.supersedes_obligation_id),
        severity_classification=obligation.severity_classification,
        verification_state=obligation.verification_state,
        approval_state=obligation.approval_state,
        version=obligation.version,
        organisation_id=_uuid_str(obligation.organisation_id),
        is_global_reference=obligation.is_global_reference,
        is_active=obligation.is_active,
        is_approved=obligation.is_approved,
        created_at=_iso(obligation.created_at) or "",
        updated_at=_iso(obligation.updated_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Obligation lifecycle transition schemas
# ─────────────────────────────────────────────────────────────────────────────


class ObligationTransitionRequest(BaseModel):
    """Request to transition an obligation to a new lifecycle state."""

    model_config = ConfigDict(extra="forbid")

    new_state: str = Field(
        description="Target approval_state: DRAFT | EXTRACTION_PENDING | UNDER_REVIEW | APPROVED | ACTIVE | SUPERSEDED | WITHDRAWN | EXPIRED | REJECTED"
    )
    reason: str | None = Field(default=None, max_length=4000)


class ObligationReviewRequest(BaseModel):
    """Request to record a reviewer decision on an obligation."""

    model_config = ConfigDict(extra="forbid")

    decision: str = Field(description="approved | rejected | review_required")
    decision_reason: str | None = Field(default=None, max_length=4000)
    new_state: str | None = Field(default=None, max_length=32)
    corrected_data: dict[str, Any] | None = None


class ObligationReviewRead(BaseModel):
    id: str
    obligation_id: str
    reviewer_user_id: str
    decision: str
    decision_reason: str | None
    previous_state: str | None
    new_state: str | None
    original_data_snapshot: dict[str, Any]
    corrected_data: dict[str, Any] | None
    created_at: str


def serialize_obligation_review(review: Any) -> ObligationReviewRead:
    return ObligationReviewRead(
        id=str(review.id),
        obligation_id=str(review.obligation_id),
        reviewer_user_id=str(review.reviewer_user_id),
        decision=review.decision,
        decision_reason=review.decision_reason,
        previous_state=review.previous_state,
        new_state=review.new_state,
        original_data_snapshot=review.original_data_snapshot or {},
        corrected_data=review.corrected_data,
        created_at=_iso(review.created_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Applicability rule schemas
# ─────────────────────────────────────────────────────────────────────────────


class ApplicabilityConditionBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    condition_group: int = Field(default=1, ge=1)
    group_logic: str = Field(default="AND", max_length=16)
    condition_type: str = Field(min_length=1, max_length=64)
    operator: str = Field(min_length=1, max_length=32)
    value: list[Any] = Field(default_factory=list)
    negation: bool = False
    is_required: bool = True
    sort_order: int = Field(default=0, ge=0)


class ApplicabilityConditionCreate(ApplicabilityConditionBase):
    """Schema for creating an applicability condition."""


class ApplicabilityConditionRead(BaseModel):
    id: str
    rule_id: str
    condition_group: int
    group_logic: str
    condition_type: str
    operator: str
    value: list[Any]
    negation: bool
    is_required: bool
    sort_order: int
    created_at: str
    updated_at: str


def serialize_condition(condition: Any) -> ApplicabilityConditionRead:
    return ApplicabilityConditionRead(
        id=str(condition.id),
        rule_id=str(condition.rule_id),
        condition_group=condition.condition_group,
        group_logic=condition.group_logic,
        condition_type=condition.condition_type,
        operator=condition.operator,
        value=condition.value or [],
        negation=condition.negation,
        is_required=condition.is_required,
        sort_order=condition.sort_order,
        created_at=_iso(condition.created_at) or "",
        updated_at=_iso(condition.updated_at) or "",
    )


class ApplicabilityRuleBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    obligation_id: UUID | None = None
    source_clause_ids: list[UUID] = Field(default_factory=list)
    version: int = Field(default=1, ge=1)
    rule_logic: str = Field(default="AND", max_length=16)
    effective_from: date | None = None
    effective_to: date | None = None
    is_active: bool = False
    review_status: str = Field(default="pending", max_length=32)
    approval_state: str = Field(default="DRAFT", max_length=32)
    test_cases: list[dict[str, Any]] = Field(default_factory=list)
    organisation_id: UUID | None = None


class ApplicabilityRuleCreate(ApplicabilityRuleBase):
    """Schema for creating an applicability rule."""


class ApplicabilityRuleUpdate(BaseModel):
    """Schema for updating an applicability rule."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    obligation_id: UUID | None = None
    source_clause_ids: list[UUID] | None = None
    rule_logic: str | None = Field(default=None, max_length=16)
    effective_from: date | None = None
    effective_to: date | None = None
    is_active: bool | None = None
    review_status: str | None = Field(default=None, max_length=32)
    approval_state: str | None = Field(default=None, max_length=32)
    test_cases: list[dict[str, Any]] | None = None


class ApplicabilityRuleRead(BaseModel):
    id: str
    rule_id: str
    title: str
    description: str | None
    obligation_id: str | None
    source_clause_ids: list[str]
    version: int
    rule_logic: str
    effective_from: str | None
    effective_to: str | None
    is_active: bool
    review_status: str
    approval_state: str
    test_cases: list[dict[str, Any]]
    organisation_id: str | None
    is_global_reference: bool
    conditions: list[ApplicabilityConditionRead]
    created_at: str
    updated_at: str


def serialize_rule(rule: Any) -> ApplicabilityRuleRead:
    return ApplicabilityRuleRead(
        id=str(rule.id),
        rule_id=rule.rule_id,
        title=rule.title,
        description=rule.description,
        obligation_id=_uuid_str(rule.obligation_id),
        source_clause_ids=[str(cid) for cid in (rule.source_clause_ids or [])],
        version=rule.version,
        rule_logic=rule.rule_logic,
        effective_from=_iso(rule.effective_from),
        effective_to=_iso(rule.effective_to),
        is_active=rule.is_active,
        review_status=rule.review_status,
        approval_state=rule.approval_state,
        test_cases=rule.test_cases or [],
        organisation_id=_uuid_str(rule.organisation_id),
        is_global_reference=rule.is_global_reference,
        conditions=[serialize_condition(c) for c in (rule.conditions or [])],
        created_at=_iso(rule.created_at) or "",
        updated_at=_iso(rule.updated_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Rule review schemas
# ─────────────────────────────────────────────────────────────────────────────


class RuleReviewRequest(BaseModel):
    """Request to record a reviewer decision on an applicability rule."""

    model_config = ConfigDict(extra="forbid")

    decision: str = Field(description="approved | rejected | review_required")
    decision_reason: str | None = Field(default=None, max_length=4000)
    new_state: str | None = Field(default=None, max_length=32)
    corrected_data: dict[str, Any] | None = None


class RuleReviewRead(BaseModel):
    id: str
    rule_id: str
    reviewer_user_id: str
    decision: str
    decision_reason: str | None
    previous_state: str | None
    new_state: str | None
    original_data_snapshot: dict[str, Any]
    corrected_data: dict[str, Any] | None
    created_at: str


def serialize_rule_review(review: Any) -> RuleReviewRead:
    return RuleReviewRead(
        id=str(review.id),
        rule_id=str(review.rule_id),
        reviewer_user_id=str(review.reviewer_user_id),
        decision=review.decision,
        decision_reason=review.decision_reason,
        previous_state=review.previous_state,
        new_state=review.new_state,
        original_data_snapshot=review.original_data_snapshot or {},
        corrected_data=review.corrected_data,
        created_at=_iso(review.created_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Organisation compliance profile schemas
# ─────────────────────────────────────────────────────────────────────────────


class OrganisationComplianceProfileBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile_id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    geographic_jurisdiction_id: UUID | None = None
    industrial_activity_ids: list[UUID] = Field(default_factory=list)
    material_category_ids: list[UUID] = Field(default_factory=list)
    intended_application_ids: list[UUID] = Field(default_factory=list)
    applicable_obligation_ids: list[UUID] = Field(default_factory=list)


class OrganisationComplianceProfileCreate(OrganisationComplianceProfileBase):
    """Schema for creating an organisation compliance profile."""


class OrganisationComplianceProfileUpdate(BaseModel):
    """Schema for updating an organisation compliance profile."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    geographic_jurisdiction_id: UUID | None = None
    industrial_activity_ids: list[UUID] | None = None
    material_category_ids: list[UUID] | None = None
    intended_application_ids: list[UUID] | None = None
    applicable_obligation_ids: list[UUID] | None = None


class OrganisationComplianceProfileRead(BaseModel):
    id: str
    profile_id: str
    name: str
    description: str | None
    geographic_jurisdiction_id: str | None
    industrial_activity_ids: list[str]
    material_category_ids: list[str]
    intended_application_ids: list[str]
    applicable_obligation_ids: list[str]
    organisation_id: str
    created_at: str
    updated_at: str


def serialize_org_profile(profile: Any) -> OrganisationComplianceProfileRead:
    return OrganisationComplianceProfileRead(
        id=str(profile.id),
        profile_id=profile.profile_id,
        name=profile.name,
        description=profile.description,
        geographic_jurisdiction_id=_uuid_str(profile.geographic_jurisdiction_id),
        industrial_activity_ids=[
            str(a) for a in (profile.industrial_activity_ids or [])
        ],
        material_category_ids=[str(a) for a in (profile.material_category_ids or [])],
        intended_application_ids=[
            str(a) for a in (profile.intended_application_ids or [])
        ],
        applicable_obligation_ids=[
            str(a) for a in (profile.applicable_obligation_ids or [])
        ],
        organisation_id=str(profile.organisation_id),
        created_at=_iso(profile.created_at) or "",
        updated_at=_iso(profile.updated_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Facility compliance profile schemas
# ─────────────────────────────────────────────────────────────────────────────


class FacilityComplianceProfileBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile_id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    facility_id: UUID
    geographic_jurisdiction_id: UUID | None = None
    industrial_activity_ids: list[UUID] = Field(default_factory=list)
    material_category_ids: list[UUID] = Field(default_factory=list)
    intended_application_ids: list[UUID] = Field(default_factory=list)
    applicable_obligation_ids: list[UUID] = Field(default_factory=list)
    permits: list[dict[str, Any]] = Field(default_factory=list)
    capacity_quantity_attributes: dict[str, Any] = Field(default_factory=dict)


class FacilityComplianceProfileCreate(FacilityComplianceProfileBase):
    """Schema for creating a facility compliance profile."""


class FacilityComplianceProfileUpdate(BaseModel):
    """Schema for updating a facility compliance profile."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    geographic_jurisdiction_id: UUID | None = None
    industrial_activity_ids: list[UUID] | None = None
    material_category_ids: list[UUID] | None = None
    intended_application_ids: list[UUID] | None = None
    applicable_obligation_ids: list[UUID] | None = None
    permits: list[dict[str, Any]] | None = None
    capacity_quantity_attributes: dict[str, Any] | None = None


class FacilityComplianceProfileRead(BaseModel):
    id: str
    profile_id: str
    name: str
    description: str | None
    facility_id: str
    geographic_jurisdiction_id: str | None
    industrial_activity_ids: list[str]
    material_category_ids: list[str]
    intended_application_ids: list[str]
    applicable_obligation_ids: list[str]
    permits: list[dict[str, Any]]
    capacity_quantity_attributes: dict[str, Any]
    organisation_id: str
    created_at: str
    updated_at: str


def serialize_facility_profile(profile: Any) -> FacilityComplianceProfileRead:
    return FacilityComplianceProfileRead(
        id=str(profile.id),
        profile_id=profile.profile_id,
        name=profile.name,
        description=profile.description,
        facility_id=str(profile.facility_id),
        geographic_jurisdiction_id=_uuid_str(profile.geographic_jurisdiction_id),
        industrial_activity_ids=[
            str(a) for a in (profile.industrial_activity_ids or [])
        ],
        material_category_ids=[str(a) for a in (profile.material_category_ids or [])],
        intended_application_ids=[
            str(a) for a in (profile.intended_application_ids or [])
        ],
        applicable_obligation_ids=[
            str(a) for a in (profile.applicable_obligation_ids or [])
        ],
        permits=profile.permits or [],
        capacity_quantity_attributes=profile.capacity_quantity_attributes or {},
        organisation_id=str(profile.organisation_id),
        created_at=_iso(profile.created_at) or "",
        updated_at=_iso(profile.updated_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Compliance assessment schemas
# ─────────────────────────────────────────────────────────────────────────────


class ComplianceAssessmentBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessment_id: str = Field(min_length=1, max_length=64)
    facility_id: UUID | None = None
    material_category_id: UUID | None = None
    intended_application: str | None = Field(default=None, max_length=255)
    geographic_jurisdiction_id: UUID | None = None
    assessment_engine_version: str = Field(default="1.0.0", max_length=64)
    status: str = Field(default="NOT_ASSESSED", max_length=32)
    applicable_obligation_ids: list[UUID] = Field(default_factory=list)
    non_applicable_obligation_ids: list[UUID] = Field(default_factory=list)
    non_applicable_explanations: dict[str, str] = Field(default_factory=dict)
    missing_evidence_ids: list[UUID] = Field(default_factory=list)
    failed_requirement_ids: list[UUID] = Field(default_factory=list)
    evidence_reference_ids: list[UUID] = Field(default_factory=list)
    source_version_ids: list[UUID] = Field(default_factory=list)
    clause_version_ids: list[UUID] = Field(default_factory=list)
    obligation_version_ids: list[UUID] = Field(default_factory=list)
    rule_version_ids: list[UUID] = Field(default_factory=list)
    decision_explanation: str | None = None
    assessed_at: datetime | None = None


class ComplianceAssessmentCreate(ComplianceAssessmentBase):
    """Schema for creating a compliance assessment."""


class ComplianceAssessmentUpdate(BaseModel):
    """Schema for updating a compliance assessment."""

    model_config = ConfigDict(extra="forbid")

    status: str | None = Field(default=None, max_length=32)
    decision_explanation: str | None = None
    assessed_at: datetime | None = None


class ComplianceAssessmentRead(BaseModel):
    id: str
    assessment_id: str
    facility_id: str | None
    material_category_id: str | None
    intended_application: str | None
    geographic_jurisdiction_id: str | None
    assessment_engine_version: str
    status: str
    applicable_obligation_ids: list[str]
    non_applicable_obligation_ids: list[str]
    non_applicable_explanations: dict[str, str]
    missing_evidence_ids: list[str]
    failed_requirement_ids: list[str]
    evidence_reference_ids: list[str]
    source_version_ids: list[str]
    clause_version_ids: list[str]
    obligation_version_ids: list[str]
    rule_version_ids: list[str]
    decision_explanation: str | None
    assessed_at: str | None
    assessed_by_user_id: str | None
    organisation_id: str
    is_terminal: bool
    created_at: str
    updated_at: str


def serialize_assessment(assessment: Any) -> ComplianceAssessmentRead:
    return ComplianceAssessmentRead(
        id=str(assessment.id),
        assessment_id=assessment.assessment_id,
        facility_id=_uuid_str(assessment.facility_id),
        material_category_id=_uuid_str(assessment.material_category_id),
        intended_application=assessment.intended_application,
        geographic_jurisdiction_id=_uuid_str(assessment.geographic_jurisdiction_id),
        assessment_engine_version=assessment.assessment_engine_version,
        status=assessment.status,
        applicable_obligation_ids=[
            str(a) for a in (assessment.applicable_obligation_ids or [])
        ],
        non_applicable_obligation_ids=[
            str(a) for a in (assessment.non_applicable_obligation_ids or [])
        ],
        non_applicable_explanations=assessment.non_applicable_explanations or {},
        missing_evidence_ids=[str(a) for a in (assessment.missing_evidence_ids or [])],
        failed_requirement_ids=[
            str(a) for a in (assessment.failed_requirement_ids or [])
        ],
        evidence_reference_ids=[
            str(a) for a in (assessment.evidence_reference_ids or [])
        ],
        source_version_ids=[str(a) for a in (assessment.source_version_ids or [])],
        clause_version_ids=[str(a) for a in (assessment.clause_version_ids or [])],
        obligation_version_ids=[
            str(a) for a in (assessment.obligation_version_ids or [])
        ],
        rule_version_ids=[str(a) for a in (assessment.rule_version_ids or [])],
        decision_explanation=assessment.decision_explanation,
        assessed_at=_iso(assessment.assessed_at),
        assessed_by_user_id=_uuid_str(assessment.assessed_by_user_id),
        organisation_id=str(assessment.organisation_id),
        is_terminal=assessment.is_terminal,
        created_at=_iso(assessment.created_at) or "",
        updated_at=_iso(assessment.updated_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Compliance finding schemas
# ─────────────────────────────────────────────────────────────────────────────


class ComplianceFindingRead(BaseModel):
    id: str
    assessment_id: str
    obligation_id: str
    obligation_version_id: str | None
    clause_id: str | None
    clause_version_id: str | None
    source_document_id: str | None
    source_document_version_id: str | None
    applicability_result: str
    applicability_explanation: str | None
    required_evidence_type_ids: list[str]
    submitted_evidence_ids: list[str]
    verification_state: str
    status: str
    failure_reason: str | None
    reviewer_comment: str | None
    created_at: str
    updated_at: str


def serialize_finding(finding: Any) -> ComplianceFindingRead:
    return ComplianceFindingRead(
        id=str(finding.id),
        assessment_id=str(finding.assessment_id),
        obligation_id=str(finding.obligation_id),
        obligation_version_id=_uuid_str(finding.obligation_version_id),
        clause_id=_uuid_str(finding.clause_id),
        clause_version_id=_uuid_str(finding.clause_version_id),
        source_document_id=_uuid_str(finding.source_document_id),
        source_document_version_id=_uuid_str(finding.source_document_version_id),
        applicability_result=finding.applicability_result,
        applicability_explanation=finding.applicability_explanation,
        required_evidence_type_ids=[
            str(e) for e in (finding.required_evidence_type_ids or [])
        ],
        submitted_evidence_ids=[str(e) for e in (finding.submitted_evidence_ids or [])],
        verification_state=finding.verification_state,
        status=finding.status,
        failure_reason=finding.failure_reason,
        reviewer_comment=finding.reviewer_comment,
        created_at=_iso(finding.created_at) or "",
        updated_at=_iso(finding.updated_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Compliance evidence schemas
# ─────────────────────────────────────────────────────────────────────────────


class ComplianceEvidenceBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_record_id: UUID | None = None
    verification_state: str = Field(default="uploaded", max_length=32)
    expiry_date: date | None = None
    rejection_reason: str | None = Field(default=None, max_length=4000)
    verified_by_user_id: UUID | None = None


class ComplianceEvidenceCreate(ComplianceEvidenceBase):
    """Schema for creating compliance evidence."""


class ComplianceEvidenceUpdate(BaseModel):
    """Schema for updating compliance evidence (reviewer verification)."""

    model_config = ConfigDict(extra="forbid")

    verification_state: str | None = Field(default=None, max_length=32)
    expiry_date: date | None = None
    rejection_reason: str | None = Field(default=None, max_length=4000)


class ComplianceEvidenceRead(BaseModel):
    id: str
    finding_id: str
    evidence_record_id: str | None
    verification_state: str
    expiry_date: str | None
    rejection_reason: str | None
    verified_by_user_id: str | None
    verified_at: str | None
    created_at: str
    updated_at: str


def serialize_evidence(evidence: Any) -> ComplianceEvidenceRead:
    return ComplianceEvidenceRead(
        id=str(evidence.id),
        finding_id=str(evidence.finding_id),
        evidence_record_id=_uuid_str(evidence.evidence_record_id),
        verification_state=evidence.verification_state,
        expiry_date=_iso(evidence.expiry_date),
        rejection_reason=evidence.rejection_reason,
        verified_by_user_id=_uuid_str(evidence.verified_by_user_id),
        verified_at=_iso(evidence.verified_at),
        created_at=_iso(evidence.created_at) or "",
        updated_at=_iso(evidence.updated_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Compliance review schemas
# ─────────────────────────────────────────────────────────────────────────────


class ComplianceReviewRequest(BaseModel):
    """Request to record a reviewer decision on a compliance assessment."""

    model_config = ConfigDict(extra="forbid")

    decision: str = Field(description="approved | rejected | review_required")
    decision_reason: str | None = Field(default=None, max_length=4000)
    new_state: str | None = Field(default=None, max_length=32)


class ComplianceReviewRead(BaseModel):
    id: str
    assessment_id: str
    reviewer_user_id: str
    decision: str
    decision_reason: str | None
    previous_state: str | None
    new_state: str | None
    created_at: str


def serialize_compliance_review(review: Any) -> ComplianceReviewRead:
    return ComplianceReviewRead(
        id=str(review.id),
        assessment_id=str(review.assessment_id),
        reviewer_user_id=str(review.reviewer_user_id),
        decision=review.decision,
        decision_reason=review.decision_reason,
        previous_state=review.previous_state,
        new_state=review.new_state,
        created_at=_iso(review.created_at) or "",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Applicability evaluation request/response
# ─────────────────────────────────────────────────────────────────────────────


class ApplicabilityEvaluationContext(BaseModel):
    """Context for evaluating whether obligations apply to an org/facility."""

    model_config = ConfigDict(extra="forbid")

    organisation_id: UUID
    organisation_type: str | None = None
    organisation_verification_status: str | None = None
    facility_id: UUID | None = None
    facility_type: str | None = None
    facility_location_state: str | None = None
    facility_location_country: str | None = None
    industrial_activity: str | None = None
    material_category: str | None = None
    intended_application: str | None = None
    quantity: float | None = None
    regulatory_jurisdiction: str | None = None
    permit_statuses: list[dict[str, Any]] = Field(default_factory=list)
    effective_date: date | None = None


class ApplicabilityEvaluationResult(BaseModel):
    obligation_id: str
    obligation_title: str | None
    result: str  # APPLICABLE | NOT_APPLICABLE | INDETERMINATE
    explanation: str | None
    rule_id: str | None
    rule_version: int | None
    conditions_evaluated: list[dict[str, Any]]


class ApplicabilityEvaluationResponse(BaseModel):
    results: list[ApplicabilityEvaluationResult]
