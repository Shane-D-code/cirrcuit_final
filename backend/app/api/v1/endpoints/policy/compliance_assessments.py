"""Compliance assessment API endpoints."""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.policy.schemas.policy_obligation import (
    ApplicabilityEvaluationContext,
    ComplianceAssessmentCreate,
    ComplianceAssessmentRead,
    ComplianceAssessmentUpdate,
    ComplianceEvidenceCreate,
    ComplianceEvidenceRead,
    ComplianceEvidenceUpdate,
    ComplianceFindingRead,
    ComplianceReviewRequest,
    serialize_assessment,
    serialize_compliance_review,
    serialize_evidence,
    serialize_finding,
)
from app.modules.policy.services import ComplianceAssessmentService

router = APIRouter(
    prefix="/policy/compliance-assessments", tags=["policy-compliance-assessments"]
)


def _service(session: DbSession) -> ComplianceAssessmentService:
    return ComplianceAssessmentService(session)


# ── CRUD ───────────────────────────────────────────────────────────────────


@router.post(
    "",
    response_model=ComplianceAssessmentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a compliance assessment",
)
def create_assessment(
    payload: ComplianceAssessmentCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> ComplianceAssessmentRead:
    service = _service(session)
    assessment = service.create_assessment(
        current_user=current_user,
        assessment_id=payload.model_dump().get("assessment_id", ""),
        facility_id=payload.facility_id,
        material_category_id=payload.material_category_id,
        intended_application=payload.intended_application,
        geographic_jurisdiction_id=payload.geographic_jurisdiction_id,
        status=payload.status,
        decision_explanation=payload.decision_explanation,
    )
    return serialize_assessment(assessment)


@router.get(
    "",
    response_model=list[ComplianceAssessmentRead],
    summary="List compliance assessments",
)
def list_assessments(
    current_user: CurrentUser,
    session: DbSession,
    facility_id: UUID | None = None,
    material_category_id: UUID | None = None,
    status: str | None = None,
    jurisdiction_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ComplianceAssessmentRead]:
    service = _service(session)
    assessments = service.list_assessments(
        organisation_id=current_user.organisation_id,
        facility_id=facility_id,
        material_category_id=material_category_id,
        status=status,
        jurisdiction_id=jurisdiction_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_assessment(a) for a in assessments]


@router.get(
    "/{assessment_id}",
    response_model=ComplianceAssessmentRead,
    summary="Get a compliance assessment with findings",
)
def get_assessment(
    assessment_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> ComplianceAssessmentRead:
    service = _service(session)
    assessment = service.get_assessment(
        organisation_id=current_user.organisation_id,
        assessment_id=assessment_id,
    )
    if assessment is None:
        raise NotFoundError("assessment_not_found", "Compliance assessment not found.")
    return serialize_assessment(assessment)


@router.patch(
    "/{assessment_id}",
    response_model=ComplianceAssessmentRead,
    summary="Update a compliance assessment",
)
def update_assessment(
    assessment_id: UUID,
    payload: ComplianceAssessmentUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> ComplianceAssessmentRead:
    # Only status and decision_explanation are updatable via review.
    raise NotFoundError(
        "assessment_update_not_supported",
        "Use the review endpoint to change an assessment state.",
    )


# ── Run / reassess ─────────────────────────────────────────────────────────


@router.post(
    "/{assessment_id}/run",
    response_model=ComplianceAssessmentRead,
    summary="Run the deterministic assessment engine",
)
def run_assessment(
    assessment_id: UUID,
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> ComplianceAssessmentRead:
    service = _service(session)
    context = payload.get("context", {})
    # Parse effective_date if present.
    if context.get("effective_date"):
        context["effective_date"] = date.fromisoformat(context["effective_date"])
    assessment = service.run_assessment(
        current_user=current_user,
        assessment_id=assessment_id,
        context=context,
    )
    return serialize_assessment(assessment)


@router.post(
    "/{assessment_id}/reassess",
    response_model=ComplianceAssessmentRead,
    summary="Reassess a compliance assessment (new immutable snapshot)",
)
def reassess_assessment(
    assessment_id: UUID,
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> ComplianceAssessmentRead:
    service = _service(session)
    context = payload.get("context", {})
    if context.get("effective_date"):
        context["effective_date"] = date.fromisoformat(context["effective_date"])
    # Reassessment = run again (creates new findings, new snapshot).
    assessment = service.run_assessment(
        current_user=current_user,
        assessment_id=assessment_id,
        context=context,
    )
    return serialize_assessment(assessment)


@router.get(
    "/{assessment_id}/should-reassess",
    response_model=dict,
    summary="Check whether an assessment should be reassessed",
)
def should_reassess(
    assessment_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
):
    service = _service(session)
    return service.should_reassess(
        organisation_id=current_user.organisation_id,
        assessment_id=assessment_id,
    )


# ── Findings ───────────────────────────────────────────────────────────────


@router.get(
    "/{assessment_id}/findings",
    response_model=list[ComplianceFindingRead],
    summary="List findings for an assessment",
)
def list_findings(
    assessment_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
    applicability_result: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ComplianceFindingRead]:
    service = _service(session)
    assessment = service.get_assessment(
        organisation_id=current_user.organisation_id,
        assessment_id=assessment_id,
    )
    if assessment is None:
        raise NotFoundError("assessment_not_found", "Compliance assessment not found.")
    findings = service._findings.list_by_assessment(
        assessment_id=assessment_id,
        organisation_id=current_user.organisation_id,
        applicability_result=applicability_result,
        status=status,
        limit=limit,
        offset=offset,
    )
    return [serialize_finding(f) for f in findings]


# ── Evidence ───────────────────────────────────────────────────────────────


@router.post(
    "/findings/{finding_id}/evidence",
    response_model=ComplianceEvidenceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add evidence to a compliance finding",
)
def add_evidence(
    finding_id: UUID,
    payload: ComplianceEvidenceCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> ComplianceEvidenceRead:
    service = _service(session)
    expiry_date = None
    if payload.expiry_date:
        expiry_date = payload.expiry_date
    evidence = service.add_evidence(
        current_user=current_user,
        finding_id=finding_id,
        evidence_record_id=payload.evidence_record_id,
        verification_state=payload.verification_state,
        expiry_date=expiry_date,
        rejection_reason=payload.rejection_reason,
    )
    return serialize_evidence(evidence)


@router.get(
    "/findings/{finding_id}/evidence",
    response_model=list[ComplianceEvidenceRead],
    summary="List evidence for a finding",
)
def list_evidence(
    finding_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
    verification_state: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ComplianceEvidenceRead]:
    service = _service(session)
    # Access via repository directly (scoped at finding level below).
    evidence_list = service._evidence.list_by_finding(
        finding_id=finding_id,
        verification_state=verification_state,
        limit=limit,
        offset=offset,
    )
    return [serialize_evidence(e) for e in evidence_list]


@router.patch(
    "/evidence/{evidence_id}",
    response_model=ComplianceEvidenceRead,
    summary="Verify or reject evidence (reviewer only)",
)
def verify_evidence(
    evidence_id: UUID,
    payload: ComplianceEvidenceUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> ComplianceEvidenceRead:
    evidence = ComplianceAssessmentService(session).verify_evidence(
        current_user=current_user,
        evidence_id=evidence_id,
        verification_state=payload.verification_state or "reviewed",
        rejection_reason=payload.rejection_reason,
    )
    return serialize_evidence(evidence)


# ── Reviews ────────────────────────────────────────────────────────────────


@router.post(
    "/{assessment_id}/review",
    response_model=ComplianceAssessmentRead,
    summary="Review an assessment (approve / reject / review_required)",
)
def review_assessment(
    assessment_id: UUID,
    payload: ComplianceReviewRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> ComplianceAssessmentRead:
    service = _service(session)
    assessment = service.review_assessment(
        current_user=current_user,
        assessment_id=assessment_id,
        decision=payload.decision,
        decision_reason=payload.decision_reason,
        new_state=payload.new_state,
    )
    return serialize_assessment(assessment)


@router.get(
    "/{assessment_id}/reviews",
    response_model=list,
    summary="List review decisions for an assessment",
)
def list_assessment_reviews(
    assessment_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
):
    service = _service(session)
    return [
        serialize_compliance_review(r)
        for r in service.list_reviews(
            organisation_id=current_user.organisation_id,
            assessment_id=assessment_id,
        )
    ]


# ── Multi-obligation evaluation ────────────────────────────────────────────


@router.post(
    "/evaluate-obligations",
    response_model=list,
    summary="Evaluate multiple obligations against a context",
)
def evaluate_obligations_endpoint(
    obligations: list[dict[str, Any]],
    context: ApplicabilityEvaluationContext,
    current_user: CurrentUser,
    session: DbSession,
):
    """Evaluate obligations. ``obligations`` is a list of {obligation_id, rule_ids}."""
    from app.modules.policy.applicability_engine import evaluate_obligations
    from app.modules.policy.repositories import (
        ApplicabilityRuleRepository,
        PolicyObligationRepository,
    )

    obligations_repo = PolicyObligationRepository(session)
    rules_repo = ApplicabilityRuleRepository(session)

    pairs: list[tuple] = []
    for item in obligations:
        oid = UUID(item["obligation_id"])
        obligation = obligations_repo.get_by_id(
            obligation_id=oid, organisation_id=current_user.organisation_id
        )
        if obligation is None:
            raise NotFoundError("obligation_not_found", f"Obligation {oid} not found.")
        rule_ids = [UUID(r) for r in item.get("rule_ids", [])]
        rule_list = []
        for rid in rule_ids:
            rule = rules_repo.get_by_id(
                rule_id=rid, organisation_id=current_user.organisation_id
            )
            if rule is not None:
                rule_list.append(rule)
        pairs.append((oid, rule_list))

    ctx = context.model_dump(exclude_unset=True)
    return evaluate_obligations(pairs, ctx)
