"""Policy obligation API endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.policy.schemas.policy_obligation import (
    ObligationReviewRequest,
    ObligationTransitionRequest,
    PolicyObligationCreate,
    PolicyObligationRead,
    PolicyObligationUpdate,
    serialize_obligation,
    serialize_obligation_review,
)
from app.modules.policy.services import PolicyObligationService

router = APIRouter(prefix="/policy/obligations", tags=["policy-obligations"])


def _service(session: DbSession) -> PolicyObligationService:
    return PolicyObligationService(session)


# ── CRUD ───────────────────────────────────────────────────────────────────


@router.post(
    "",
    response_model=PolicyObligationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a policy obligation (DRAFT state)",
)
def create_obligation(
    payload: PolicyObligationCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyObligationRead:
    service = _service(session)
    obligation = service.create_obligation(
        current_user=current_user,
        obligation_id=payload.obligation_id,
        title=payload.title,
        description=payload.description,
        obligation_category=payload.obligation_category,
        source_clause_id=payload.source_clause_id,
        source_document_id=payload.source_document_id,
        source_document_version_id=payload.source_document_version_id,
        source_authority_id=payload.source_authority_id,
        responsible_entity_type_id=payload.responsible_entity_type_id,
        applicable_organisation_type=payload.applicable_organisation_type,
        applicable_facility_type=payload.applicable_facility_type,
        industrial_activity_id=payload.industrial_activity_id,
        material_category_id=payload.material_category_id,
        intended_application=payload.intended_application,
        geographic_jurisdiction_id=payload.geographic_jurisdiction_id,
        required_evidence_type_ids=payload.required_evidence_type_ids,
        effective_date=payload.effective_date,
        expiry_date=payload.expiry_date,
        supersedes_obligation_id=payload.supersedes_obligation_id,
        severity_classification=payload.severity_classification,
    )
    return serialize_obligation(obligation)


@router.get(
    "",
    response_model=list[PolicyObligationRead],
    summary="List policy obligations",
)
def list_obligations(
    current_user: CurrentUser,
    session: DbSession,
    document_id: UUID | None = None,
    clause_id: UUID | None = None,
    obligation_category: str | None = None,
    approval_state: str | None = None,
    verification_state: str | None = None,
    material_category_id: UUID | None = None,
    industrial_activity_id: UUID | None = None,
    jurisdiction_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[PolicyObligationRead]:
    service = _service(session)
    obligations = service.list_obligations(
        organisation_id=current_user.organisation_id,
        document_id=document_id,
        clause_id=clause_id,
        obligation_category=obligation_category,
        approval_state=approval_state,
        verification_state=verification_state,
        material_category_id=material_category_id,
        industrial_activity_id=industrial_activity_id,
        jurisdiction_id=jurisdiction_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_obligation(o) for o in obligations]


@router.get(
    "/pending-review",
    response_model=list[PolicyObligationRead],
    summary="List obligations awaiting human review",
)
def list_pending_obligation_review(
    current_user: CurrentUser,
    session: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[PolicyObligationRead]:
    service = _service(session)
    obligations = service.list_pending_review(
        organisation_id=current_user.organisation_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_obligation(o) for o in obligations]


@router.get(
    "/{obligation_id}",
    response_model=PolicyObligationRead,
    summary="Get a policy obligation",
)
def get_obligation(
    obligation_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyObligationRead:
    service = _service(session)
    obligation = service.get_obligation(
        organisation_id=current_user.organisation_id,
        obligation_id=obligation_id,
    )
    if obligation is None:
        raise NotFoundError("obligation_not_found", "Policy obligation not found.")
    return serialize_obligation(obligation)


@router.patch(
    "/{obligation_id}",
    response_model=PolicyObligationRead,
    summary="Update a policy obligation (DRAFT / EXTRACTION_PENDING only)",
)
def update_obligation(
    obligation_id: UUID,
    payload: PolicyObligationUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyObligationRead:
    service = _service(session)
    updates = payload.model_dump(exclude_unset=True)
    obligation = service.update_obligation(
        current_user=current_user,
        obligation_id=obligation_id,
        updates=updates,
    )
    return serialize_obligation(obligation)


# ── Lifecycle transitions ──────────────────────────────────────────────────


@router.post(
    "/{obligation_id}/transition",
    response_model=PolicyObligationRead,
    summary="Transition an obligation lifecycle state",
)
def transition_obligation(
    obligation_id: UUID,
    payload: ObligationTransitionRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyObligationRead:
    service = _service(session)
    obligation = service.transition_state(
        current_user=current_user,
        obligation_id=obligation_id,
        new_state=payload.new_state,
        reason=payload.reason,
    )
    return serialize_obligation(obligation)


# ── Reviews ────────────────────────────────────────────────────────────────


@router.post(
    "/{obligation_id}/review",
    response_model=PolicyObligationRead,
    summary="Review an obligation (approve / reject / review_required)",
)
def review_obligation(
    obligation_id: UUID,
    payload: ObligationReviewRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyObligationRead:
    service = _service(session)
    obligation = service.review_obligation(
        current_user=current_user,
        obligation_id=obligation_id,
        decision=payload.decision,
        decision_reason=payload.decision_reason,
        new_state=payload.new_state,
        corrected_data=payload.corrected_data,
    )
    return serialize_obligation(obligation)


@router.get(
    "/{obligation_id}/reviews",
    response_model=list,
    summary="List review decisions for an obligation",
)
def list_obligation_reviews(
    obligation_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
):
    service = _service(session)
    obligation = service.get_obligation(
        organisation_id=current_user.organisation_id,
        obligation_id=obligation_id,
    )
    if obligation is None:
        raise NotFoundError("obligation_not_found", "Policy obligation not found.")
    return [serialize_obligation_review(r) for r in obligation.reviews]
