"""Regulatory change intelligence API endpoints (Milestone 8D)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.policy.schemas.policy_change import (
    ChangeEventReviewRequest,
    ImpactClassificationRequest,
    ImpactClassificationResponse,
    PolicyChangeEventCreate,
    PolicyChangeEventRead,
    PolicyChangeEventUpdate,
    ReassessmentTriggerResponse,
    serialize_change_event,
)
from app.modules.policy.services import ChangeIntelligenceService

router = APIRouter(
    prefix="/policy/change-intelligence", tags=["policy-change-intelligence"]
)


def _service(session: DbSession) -> ChangeIntelligenceService:
    return ChangeIntelligenceService(session)


# ── Change event CRUD ────────────────────────────────────────────────────


@router.post(
    "",
    response_model=PolicyChangeEventRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a regulatory change event",
)
def create_change_event(
    payload: PolicyChangeEventCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyChangeEventRead:
    service = _service(session)
    event = service.create_change_event(
        current_user=current_user,
        change_type=payload.change_type,
        title=payload.title,
        description=payload.description,
        source_document_id=payload.source_document_id,
        source_document_version_id=payload.source_document_version_id,
        previous_document_version_id=payload.previous_document_version_id,
        affected_obligation_ids=payload.affected_obligation_ids,
        affected_rule_ids=payload.affected_rule_ids,
        affected_profile_ids=payload.affected_profile_ids,
        affected_organisation_ids=payload.affected_organisation_ids,
        affected_facility_ids=payload.affected_facility_ids,
        affected_material_ids=payload.affected_material_ids,
        impact_classification=payload.impact_classification,
        reassessment_required=payload.reassessment_required,
        ai_suggested=payload.ai_suggested,
    )
    return serialize_change_event(event)


@router.get(
    "",
    response_model=list[PolicyChangeEventRead],
    summary="List change events",
)
def list_change_events(
    current_user: CurrentUser,
    session: DbSession,
    change_type: str | None = None,
    impact_classification: str | None = None,
    review_status: str | None = None,
    ai_suggested: bool | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[PolicyChangeEventRead]:
    service = _service(session)
    events = service.list_events(
        organisation_id=current_user.organisation_id,
        change_type=change_type,
        impact_classification=impact_classification,
        review_status=review_status,
        ai_suggested=ai_suggested,
        limit=limit,
        offset=offset,
    )
    return [serialize_change_event(e) for e in events]


@router.get(
    "/{event_id}",
    response_model=PolicyChangeEventRead,
    summary="Get a change event",
)
def get_change_event(
    event_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyChangeEventRead:
    service = _service(session)
    event = service.get_event(
        organisation_id=current_user.organisation_id,
        event_id=event_id,
    )
    if event is None:
        raise NotFoundError("change_event_not_found", "Change event not found.")
    return serialize_change_event(event)


@router.patch(
    "/{event_id}",
    response_model=PolicyChangeEventRead,
    summary="Update a change event",
)
def update_change_event(
    event_id: UUID,
    payload: PolicyChangeEventUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyChangeEventRead:
    service = _service(session)
    event = service.get_event(
        organisation_id=current_user.organisation_id,
        event_id=event_id,
    )
    if event is None:
        raise NotFoundError("change_event_not_found", "Change event not found.")
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if hasattr(event, field) and getattr(event, field) != value:
            setattr(event, field, value)
    from app.services.audit_service import record_audit_event

    record_audit_event(
        session,
        organisation_id=current_user.organisation_id,
        actor_user_id=current_user.id,
        action="policy.change_event_updated",
        entity_type="policy_change_event",
        entity_id=event.id,
        metadata={"changed_fields": list(updates.keys())},
    )
    session.commit()
    session.refresh(event)
    return serialize_change_event(event)


# ── Review workflow ─────────────────────────────────────────────────────


@router.post(
    "/{event_id}/review",
    response_model=PolicyChangeEventRead,
    summary="Review a change event (approve / reject / review_required)",
)
def review_change_event(
    event_id: UUID,
    payload: ChangeEventReviewRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyChangeEventRead:
    service = _service(session)
    event = service.review_event(
        current_user=current_user,
        event_id=event_id,
        decision=payload.decision,
        decision_reason=payload.decision_reason,
        reviewer_notes=payload.reviewer_notes,
    )
    return serialize_change_event(event)


# ── Impact classification ───────────────────────────────────────────────


@router.post(
    "/classify-impact",
    response_model=ImpactClassificationResponse,
    summary="Classify the impact of a regulatory change",
)
def classify_impact(
    payload: ImpactClassificationRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> ImpactClassificationResponse:
    service = _service(session)
    classification = service.classify_impact(
        change_type=payload.change_type,
        affected_obligation_count=payload.affected_obligation_count,
        affected_rule_count=payload.affected_rule_count,
        affected_profile_count=payload.affected_profile_count,
        affected_organisation_count=payload.affected_organisation_count,
        ai_suggested=payload.ai_suggested,
    )
    explanations = {
        "CONFIRMED_IMPACT": "Verified change affects obligations, rules or compliance profiles.",
        "POTENTIAL_IMPACT": "AI-suggested change with affected entities; requires human review.",
        "REQUIRES_REVIEW": "Change requires human review before impact can be determined.",
        "NO_IDENTIFIED_IMPACT": "No affected entities identified.",
    }
    return ImpactClassificationResponse(
        classification=classification,
        explanation=explanations.get(classification, ""),
    )


# ── Reassessment triggers ───────────────────────────────────────────────


@router.post(
    "/{event_id}/should-reassess",
    response_model=ReassessmentTriggerResponse,
    summary="Check whether a change event should trigger reassessment",
)
def should_reassess(
    event_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> ReassessmentTriggerResponse:
    service = _service(session)
    result = service.should_trigger_reassessment(
        event_id=event_id,
        organisation_id=current_user.organisation_id,
    )
    return ReassessmentTriggerResponse(
        event_id=str(event_id),
        should_reassess=result["should_reassess"],
        triggers=result["triggers"],
        impact_classification=result["impact_classification"],
        review_status=result["review_status"],
    )
