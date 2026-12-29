"""Pydantic schemas for the material-application compatibility & suitability engine.

Defines request/response contracts for industrial applications, technical
requirements, and evidence-based suitability assessments.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# ── Industrial Application Schemas ──────────────────────────────────────────


class IndustrialApplicationBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    application_code: str = Field(min_length=1, max_length=64)
    preferred_name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    industrial_sector: str | None = Field(default=None, max_length=100)
    scope: str = Field(default="ORGANISATION", min_length=1, max_length=64)
    organisation_id: UUID | None = None
    ontology_version: str = Field(default="1.0", min_length=1, max_length=64)
    is_active: bool = True


class IndustrialApplicationCreate(IndustrialApplicationBase):
    """Schema for creating an industrial application."""


class IndustrialApplicationUpdate(BaseModel):
    """Schema for updating an industrial application."""

    model_config = ConfigDict(extra="forbid")

    preferred_name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    industrial_sector: str | None = Field(default=None, max_length=100)
    scope: str | None = Field(default=None, min_length=1, max_length=64)
    ontology_version: str | None = Field(default=None, min_length=1, max_length=64)
    is_active: bool | None = None


class IndustrialApplicationRead(BaseModel):
    """Schema for reading an industrial application."""

    id: str
    application_code: str
    preferred_name: str
    description: str | None
    industrial_sector: str | None
    scope: str
    organisation_id: str | None
    is_active: bool
    ontology_version: str
    created_at: str
    updated_at: str


# ── Application Requirement Schemas ─────────────────────────────────────────


class ApplicationRequirementBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirement_code: str = Field(min_length=1, max_length=64)
    preferred_name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    requirement_type: str = Field(default="OTHER", min_length=1, max_length=64)
    property_definition_id: UUID | None = None
    # Optional structured link to a governed standard clause. When set, the
    # requirement is traceable to standard -> edition -> clause.
    standard_clause_id: UUID | None = None
    required_value: str | None = None
    required_unit: str | None = Field(default=None, max_length=64)
    min_value: float | None = None
    max_value: float | None = None
    is_mandatory: bool = True
    test_method: str | None = Field(default=None, max_length=255)
    test_standard: str | None = Field(default=None, max_length=255)
    measurement_basis: str | None = Field(default=None, max_length=50)
    conditions_description: str | None = None
    notes: str | None = None


class ApplicationRequirementCreate(ApplicationRequirementBase):
    """Schema for creating an application requirement."""


class ApplicationRequirementUpdate(BaseModel):
    """Schema for updating an application requirement."""

    model_config = ConfigDict(extra="forbid")

    preferred_name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    requirement_type: str | None = Field(default=None, min_length=1, max_length=64)
    property_definition_id: UUID | None = None
    required_value: str | None = None
    required_unit: str | None = Field(default=None, max_length=64)
    min_value: float | None = None
    max_value: float | None = None
    is_mandatory: bool | None = None
    test_method: str | None = Field(default=None, max_length=255)
    test_standard: str | None = Field(default=None, max_length=255)
    measurement_basis: str | None = Field(default=None, max_length=50)
    conditions_description: str | None = None
    notes: str | None = None


class ApplicationRequirementRead(BaseModel):
    """Schema for reading an application requirement."""

    id: str
    application_id: str
    requirement_code: str
    preferred_name: str
    description: str | None
    requirement_type: str
    property_definition_id: str | None
    # Optional structured link to a governed standard clause.
    standard_clause_id: str | None = None
    required_value: str | None
    required_unit: str | None
    min_value: float | None
    max_value: float | None
    is_mandatory: bool
    test_method: str | None
    test_standard: str | None
    measurement_basis: str | None
    conditions_description: str | None
    notes: str | None
    created_at: str
    updated_at: str


# ── Suitability Assessment Schemas ──────────────────────────────────────────


class MaterialApplicationSuitabilityBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_profile_id: UUID
    application_id: UUID


class MaterialApplicationSuitabilityCreate(MaterialApplicationSuitabilityBase):
    """Schema for creating a suitability assessment."""


class MaterialApplicationSuitabilityUpdate(BaseModel):
    """Schema for updating a suitability assessment (status only)."""

    model_config = ConfigDict(extra="forbid")

    assessment_status: str = Field(
        min_length=1, max_length=64, description="DRAFT | COMPLETED | REQUIRES_REVIEW"
    )


class MaterialApplicationSuitabilityRead(BaseModel):
    """Schema for reading a suitability assessment."""

    id: str
    material_profile_id: str
    application_id: str
    organisation_id: str
    assessment_status: str
    overall_outcome: str | None
    overall_score: float | None
    summary: str | None
    recommendation: str | None
    further_testing_required: str | None
    assessed_at: str
    assessed_by_user_id: str | None
    created_at: str
    updated_at: str


# ── Requirement Assessment Schemas ──────────────────────────────────────────


class ApplicationRequirementAssessmentRead(BaseModel):
    """Schema for reading a per-requirement assessment."""

    id: str
    suitability_id: str
    requirement_id: str
    requirement_code: str | None
    requirement_name: str | None
    requirement_type: str | None
    # Structured link to the governed standard clause (standard -> edition -> clause).
    standard_clause_id: str | None = None
    standard_id: str | None = None
    standard_edition: str | None = None
    standard_clause: str | None = None
    outcome: str
    comparability_grade: str | None
    observation_id: str | None
    evidence_record_id: str | None
    measured_value: str | None
    measured_unit: str | None
    conversion_factor: float | None
    conditions_match: bool | None
    conditions_description: str | None
    rationale: str | None
    uncertainty_notes: str | None
    further_testing_required: str | None
    review_status: str
    reviewed_by_user_id: str | None
    reviewed_at: str | None
    created_at: str
    updated_at: str


# ── Suitability Assessment Request / Response ───────────────────────────────


class SuitabilityAssessmentRequest(BaseModel):
    """Request to evaluate a material profile against an application."""

    model_config = ConfigDict(extra="forbid")

    material_profile_id: UUID
    application_id: UUID


class SuitabilityAssessmentResponse(BaseModel):
    """Full suitability assessment response including per-requirement details."""

    assessment: MaterialApplicationSuitabilityRead
    requirement_assessments: list[ApplicationRequirementAssessmentRead]


# ── Multi-application comparison ────────────────────────────────────────────


class MultiApplicationComparisonRequest(BaseModel):
    """Request to evaluate one material profile against multiple applications."""

    model_config = ConfigDict(extra="forbid")

    material_profile_id: UUID
    application_ids: list[UUID] = Field(min_length=1, max_length=20)


class MultiApplicationComparisonApplicationResult(BaseModel):
    """Per-application result within a multi-application comparison."""

    assessment: MaterialApplicationSuitabilityRead
    requirement_assessments: list[ApplicationRequirementAssessmentRead]


class MultiApplicationComparisonResponse(BaseModel):
    """Full multi-application comparison response."""

    material_profile_id: str
    results: list[MultiApplicationComparisonApplicationResult]


# ── Helper serialisation functions ──────────────────────────────────────────


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def serialize_application(app: Any) -> IndustrialApplicationRead:
    return IndustrialApplicationRead(
        id=str(app.id),
        application_code=app.application_code,
        preferred_name=app.preferred_name,
        description=app.description,
        industrial_sector=app.industrial_sector,
        scope=app.scope,
        organisation_id=str(app.organisation_id) if app.organisation_id else None,
        is_active=bool(app.is_active),
        ontology_version=app.ontology_version,
        created_at=_iso(app.created_at) or "",
        updated_at=_iso(app.updated_at) or "",
    )


def serialize_requirement(req: Any) -> ApplicationRequirementRead:
    return ApplicationRequirementRead(
        id=str(req.id),
        application_id=str(req.application_id),
        requirement_code=req.requirement_code,
        preferred_name=req.preferred_name,
        description=req.description,
        requirement_type=req.requirement_type,
        property_definition_id=(
            str(req.property_definition_id) if req.property_definition_id else None
        ),
        standard_clause_id=(
            str(req.standard_clause_id) if req.standard_clause_id else None
        ),
        required_value=req.required_value,
        required_unit=req.required_unit,
        min_value=req.min_value,
        max_value=req.max_value,
        is_mandatory=bool(req.is_mandatory),
        test_method=req.test_method,
        test_standard=req.test_standard,
        measurement_basis=req.measurement_basis,
        conditions_description=req.conditions_description,
        notes=req.notes,
        created_at=_iso(req.created_at) or "",
        updated_at=_iso(req.updated_at) or "",
    )


def serialize_suitability(assessment: Any) -> MaterialApplicationSuitabilityRead:
    return MaterialApplicationSuitabilityRead(
        id=str(assessment.id),
        material_profile_id=str(assessment.material_profile_id),
        application_id=str(assessment.application_id),
        organisation_id=str(assessment.organisation_id),
        assessment_status=assessment.assessment_status,
        overall_outcome=assessment.overall_outcome,
        overall_score=assessment.overall_score,
        summary=assessment.summary,
        recommendation=assessment.recommendation,
        further_testing_required=assessment.further_testing_required,
        assessed_at=_iso(assessment.assessed_at) or "",
        assessed_by_user_id=(
            str(assessment.assessed_by_user_id)
            if assessment.assessed_by_user_id
            else None
        ),
        created_at=_iso(assessment.created_at) or "",
        updated_at=_iso(assessment.updated_at) or "",
    )


def serialize_requirement_assessment(
    ra: Any,
    requirement: Any | None = None,
    standard_detail: dict[str, str | None] | None = None,
) -> ApplicationRequirementAssessmentRead:
    return ApplicationRequirementAssessmentRead(
        id=str(ra.id),
        suitability_id=str(ra.suitability_id),
        requirement_id=str(ra.requirement_id),
        requirement_code=requirement.requirement_code if requirement else None,
        requirement_name=requirement.preferred_name if requirement else None,
        requirement_type=requirement.requirement_type if requirement else None,
        standard_clause_id=(
            str(requirement.standard_clause_id)
            if requirement is not None and requirement.standard_clause_id
            else None
        ),
        standard_id=standard_detail.get("standard_id") if standard_detail else None,
        standard_edition=standard_detail.get("edition") if standard_detail else None,
        standard_clause=standard_detail.get("clause") if standard_detail else None,
        outcome=ra.outcome,
        comparability_grade=ra.comparability_grade,
        observation_id=str(ra.observation_id) if ra.observation_id else None,
        evidence_record_id=str(ra.evidence_record_id)
        if ra.evidence_record_id
        else None,
        measured_value=ra.measured_value,
        measured_unit=ra.measured_unit,
        conversion_factor=ra.conversion_factor,
        conditions_match=ra.conditions_match,
        conditions_description=ra.conditions_description,
        rationale=ra.rationale,
        uncertainty_notes=ra.uncertainty_notes,
        further_testing_required=ra.further_testing_required,
        review_status=ra.review_status,
        reviewed_by_user_id=str(ra.reviewed_by_user_id)
        if ra.reviewed_by_user_id
        else None,
        reviewed_at=_iso(ra.reviewed_at),
        created_at=_iso(ra.created_at) or "",
        updated_at=_iso(ra.updated_at) or "",
    )
