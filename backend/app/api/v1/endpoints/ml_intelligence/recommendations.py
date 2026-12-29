"""Resource recovery intelligence API endpoints (Phase 9D)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.ml_intelligence.schemas.prediction import (
    MaterialRecommendationRequest,
    MaterialRecommendationResult,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.recommendation_service import (
    RecommendationService,
)

router = APIRouter(prefix="/recommendations", tags=["ml-resource-recovery"])


def _service(session: DbSession) -> RecommendationService:
    ds = DatasetService(session)
    return RecommendationService(session, ds)


@router.post(
    "/material-to-application",
    status_code=status.HTTP_200_OK,
    summary="Get material-to-application recommendations",
)
def get_material_recommendations(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: MaterialRecommendationRequest,
    persist: bool = Query(default=False),
) -> MaterialRecommendationResult:
    service = _service(session)
    result = service.get_material_to_application_recommendations(
        organisation_id=current_user.organisation_id,
        material_profile_id=payload.material_profile_id,
        max_recommendations=payload.max_recommendations,
        persist=persist,
    )
    return MaterialRecommendationResult(**result)


@router.get(
    "/alternative-applications",
    status_code=status.HTTP_200_OK,
    summary="Get alternative applications for a material",
)
def get_alternative_applications(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_name: str,
) -> Any:
    service = _service(session)
    return service.get_alternative_applications(
        organisation_id=current_user.organisation_id,
        material_name=material_name,
    )


@router.get(
    "/opportunities",
    summary="List resource recovery opportunities",
)
def list_opportunities(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID | None = Query(default=None),  # noqa: B008
    opportunity_status: str | None = Query(default=None, max_length=32),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _service(session)
    opportunities = service.list_opportunities(
        organisation_id=current_user.organisation_id,
        material_profile_id=material_profile_id,
        opportunity_status=opportunity_status,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "opportunity_id": str(o.id),
            "source_facility_id": str(o.source_facility_id)
            if o.source_facility_id
            else None,
            "material_profile_id": str(o.material_profile_id),
            "material_concept_id": str(o.material_concept_id)
            if o.material_concept_id
            else None,
            "target_application_id": str(o.target_application_id)
            if o.target_application_id
            else None,
            "target_application_name": o.target_application_name,
            "target_industry": o.target_industry,
            "opportunity_status": o.opportunity_status,
            "technical_assessment": o.technical_assessment,
            "evidence_status": o.evidence_status,
            "regulatory_assessment": o.regulatory_assessment,
            "processing_requirements": o.processing_requirements,
            "estimated_quantity": o.estimated_quantity,
            "quantity_unit": o.quantity_unit,
            "geographic_scope": o.geographic_scope,
            "confidence_score": o.confidence_score,
            "limitations": o.limitations,
            "review_notes": o.review_notes,
            "reviewer_user_id": str(o.reviewer_user_id) if o.reviewer_user_id else None,
            "reviewed_at": o.reviewed_at.isoformat() if o.reviewed_at else None,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        }
        for o in opportunities
    ]


@router.get(
    "/opportunities/{opportunity_id}",
    summary="Get a resource recovery opportunity by ID",
)
def get_opportunity(
    *,
    current_user: CurrentUser,
    session: DbSession,
    opportunity_id: UUID,
) -> Any:
    service = _service(session)
    opportunity = service.get_opportunity(opportunity_id, current_user.organisation_id)
    if opportunity is None:
        raise NotFoundError("opportunity_not_found", "Opportunity not found.")
    return {
        "opportunity_id": str(opportunity.id),
        "source_facility_id": str(opportunity.source_facility_id)
        if opportunity.source_facility_id
        else None,
        "material_profile_id": str(opportunity.material_profile_id),
        "material_concept_id": str(opportunity.material_concept_id)
        if opportunity.material_concept_id
        else None,
        "target_application_id": str(opportunity.target_application_id)
        if opportunity.target_application_id
        else None,
        "target_application_name": opportunity.target_application_name,
        "target_industry": opportunity.target_industry,
        "opportunity_status": opportunity.opportunity_status,
        "technical_assessment": opportunity.technical_assessment,
        "evidence_status": opportunity.evidence_status,
        "regulatory_assessment": opportunity.regulatory_assessment,
        "processing_requirements": opportunity.processing_requirements,
        "estimated_quantity": opportunity.estimated_quantity,
        "quantity_unit": opportunity.quantity_unit,
        "geographic_scope": opportunity.geographic_scope,
        "confidence_score": opportunity.confidence_score,
        "limitations": opportunity.limitations,
        "review_notes": opportunity.review_notes,
        "reviewer_user_id": str(opportunity.reviewer_user_id)
        if opportunity.reviewer_user_id
        else None,
        "reviewed_at": opportunity.reviewed_at.isoformat()
        if opportunity.reviewed_at
        else None,
        "created_at": opportunity.created_at.isoformat()
        if opportunity.created_at
        else None,
    }


@router.post(
    "/opportunities/{opportunity_id}/review",
    status_code=status.HTTP_200_OK,
    summary="Review a resource recovery recommendation",
)
def review_recommendation(
    *,
    current_user: CurrentUser,
    session: DbSession,
    opportunity_id: UUID,
    review_status: str,
    outcome: str | None = None,
    review_notes: str | None = None,
    evidence_references: list[str] | None = None,
) -> Any:
    service = _service(session)
    opportunity = service.review_recommendation(
        opportunity_id=opportunity_id,
        organisation_id=current_user.organisation_id,
        review_status=review_status,
        reviewer_user_id=current_user.id,
        outcome=outcome,
        review_notes=review_notes,
        evidence_references=evidence_references,
    )
    if opportunity is None:
        raise NotFoundError("opportunity_not_found", "Opportunity not found.")
    return {
        "opportunity_id": str(opportunity.id),
        "opportunity_status": opportunity.opportunity_status,
        "reviewer_user_id": str(opportunity.reviewer_user_id)
        if opportunity.reviewer_user_id
        else None,
        "reviewed_at": opportunity.reviewed_at.isoformat()
        if opportunity.reviewed_at
        else None,
        "review_notes": opportunity.review_notes,
    }


@router.get(
    "/processing-requirements",
    summary="List processing requirements",
)
def list_processing_requirements(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_category: str | None = Query(default=None, max_length=128),
    processing_category: str | None = Query(default=None, max_length=64),
    review_status: str | None = Query(default=None, max_length=32),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _service(session)
    requirements = service.list_processing_requirements(
        organisation_id=current_user.organisation_id,
        material_category=material_category,
        processing_category=processing_category,
        review_status=review_status,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "requirement_id": str(r.id),
            "material_category": r.material_category,
            "target_application": r.target_application,
            "processing_category": r.processing_category,
            "technical_rationale": r.technical_rationale,
            "applicable_property_conditions": r.applicable_property_conditions,
            "source": r.source,
            "review_status": r.review_status,
            "limitations": r.limitations,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in requirements
    ]


@router.post(
    "/processing-requirements",
    status_code=status.HTTP_201_CREATED,
    summary="Add a processing requirement",
)
def add_processing_requirement(
    *,
    current_user: CurrentUser,
    session: DbSession,
    processing_category: str,
    technical_rationale: str | None = None,
    applicable_property_conditions: dict[str, Any] | None = None,
    source: str | None = None,
    target_application: str | None = None,
    material_category: str | None = None,
    limitations: str | None = None,
    review_status: str = Query(default="pending", max_length=32),
) -> Any:
    service = _service(session)
    req = service.add_processing_requirement(
        organisation_id=current_user.organisation_id,
        processing_category=processing_category,
        technical_rationale=technical_rationale,
        applicable_property_conditions=applicable_property_conditions,
        source=source,
        target_application=target_application,
        material_category=material_category,
        limitations=limitations,
        review_status=review_status,
    )
    return {
        "requirement_id": str(req.id),
        "processing_category": req.processing_category,
        "review_status": req.review_status,
        "created_at": req.created_at.isoformat() if req.created_at else None,
    }
