"""Applicability rule API endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.policy.schemas.policy_obligation import (
    ApplicabilityConditionCreate,
    ApplicabilityConditionRead,
    ApplicabilityEvaluationContext,
    ApplicabilityRuleCreate,
    ApplicabilityRuleRead,
    ApplicabilityRuleUpdate,
    RuleReviewRequest,
    serialize_condition,
    serialize_rule,
    serialize_rule_review,
)
from app.modules.policy.services import ApplicabilityRuleService

router = APIRouter(
    prefix="/policy/applicability-rules", tags=["policy-applicability-rules"]
)


def _service(session: DbSession) -> ApplicabilityRuleService:
    return ApplicabilityRuleService(session)


# ── CRUD ───────────────────────────────────────────────────────────────────


@router.post(
    "",
    response_model=ApplicabilityRuleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an applicability rule (DRAFT state)",
)
def create_rule(
    payload: ApplicabilityRuleCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicabilityRuleRead:
    service = _service(session)
    rule = service.create_rule(
        current_user=current_user,
        rule_id=payload.rule_id,
        title=payload.title,
        description=payload.description,
        obligation_id=payload.obligation_id,
        source_clause_ids=payload.source_clause_ids,
        rule_logic=payload.rule_logic,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
        is_active=payload.is_active,
        test_cases=payload.test_cases,
    )
    return serialize_rule(rule)


@router.get(
    "",
    response_model=list[ApplicabilityRuleRead],
    summary="List applicability rules",
)
def list_rules(
    current_user: CurrentUser,
    session: DbSession,
    obligation_id: UUID | None = None,
    is_active: bool | None = None,
    review_status: str | None = None,
    approval_state: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ApplicabilityRuleRead]:
    service = _service(session)
    rules = service.list_rules(
        organisation_id=current_user.organisation_id,
        obligation_id=obligation_id,
        is_active=is_active,
        review_status=review_status,
        approval_state=approval_state,
        limit=limit,
        offset=offset,
    )
    return [serialize_rule(r) for r in rules]


@router.get(
    "/pending-review",
    response_model=list[ApplicabilityRuleRead],
    summary="List rules awaiting human review",
)
def list_pending_rule_review(
    current_user: CurrentUser,
    session: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ApplicabilityRuleRead]:
    service = _service(session)
    rules = service.list_pending_review(
        organisation_id=current_user.organisation_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_rule(r) for r in rules]


@router.get(
    "/{rule_id}",
    response_model=ApplicabilityRuleRead,
    summary="Get an applicability rule with its conditions",
)
def get_rule(
    rule_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicabilityRuleRead:
    service = _service(session)
    rule = service.get_rule(
        organisation_id=current_user.organisation_id,
        rule_id=rule_id,
    )
    if rule is None:
        raise NotFoundError("rule_not_found", "Applicability rule not found.")
    return serialize_rule(rule)


@router.patch(
    "/{rule_id}",
    response_model=ApplicabilityRuleRead,
    summary="Update an applicability rule (DRAFT / EXTRACTION_PENDING only)",
)
def update_rule(
    rule_id: UUID,
    payload: ApplicabilityRuleUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicabilityRuleRead:
    service = _service(session)
    updates = payload.model_dump(exclude_unset=True)
    rule = service.update_rule(
        current_user=current_user,
        rule_id=rule_id,
        updates=updates,
    )
    return serialize_rule(rule)


# ── Conditions ─────────────────────────────────────────────────────────────


@router.post(
    "/{rule_id}/conditions",
    response_model=ApplicabilityRuleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Replace all conditions of a rule (DRAFT / EXTRACTION_PENDING only)",
)
def replace_conditions(
    rule_id: UUID,
    payload: list[ApplicabilityConditionCreate],
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicabilityRuleRead:
    service = _service(session)
    conditions = [
        {
            "condition_group": c.condition_group,
            "group_logic": c.group_logic,
            "condition_type": c.condition_type,
            "operator": c.operator,
            "value": c.value,
            "negation": c.negation,
            "is_required": c.is_required,
            "sort_order": c.sort_order,
        }
        for c in payload
    ]
    rule = service.replace_conditions(
        current_user=current_user,
        rule_id=rule_id,
        conditions=conditions,
    )
    return serialize_rule(rule)


@router.get(
    "/{rule_id}/conditions",
    response_model=list[ApplicabilityConditionRead],
    summary="List conditions of an applicability rule",
)
def list_conditions(
    rule_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> list[ApplicabilityConditionRead]:
    service = _service(session)
    rule = service.get_rule(
        organisation_id=current_user.organisation_id,
        rule_id=rule_id,
    )
    if rule is None:
        raise NotFoundError("rule_not_found", "Applicability rule not found.")
    return [serialize_condition(c) for c in (rule.conditions or [])]


# ── Evaluation ─────────────────────────────────────────────────────────────


@router.post(
    "/{rule_id}/evaluate",
    response_model=dict,
    summary="Evaluate a rule deterministically against a context",
)
def evaluate_rule_endpoint(
    rule_id: UUID,
    context: ApplicabilityEvaluationContext,
    current_user: CurrentUser,
    session: DbSession,
):
    service = _service(session)
    result = service.evaluate_rule(
        organisation_id=current_user.organisation_id,
        rule_id=rule_id,
        context=context.model_dump(exclude_unset=True),
    )
    return result


# ── Lifecycle transitions ──────────────────────────────────────────────────


@router.post(
    "/{rule_id}/transition",
    response_model=ApplicabilityRuleRead,
    summary="Transition an applicability rule lifecycle state",
)
def transition_rule(
    rule_id: UUID,
    payload: RuleReviewRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicabilityRuleRead:
    service = _service(session)
    rule = service.transition_state(
        current_user=current_user,
        rule_id=rule_id,
        new_state=payload.new_state,
        reason=payload.decision_reason,
    )
    return serialize_rule(rule)


# ── Reviews ────────────────────────────────────────────────────────────────


@router.post(
    "/{rule_id}/review",
    response_model=ApplicabilityRuleRead,
    summary="Review an applicability rule (approve / reject / review_required)",
)
def review_rule(
    rule_id: UUID,
    payload: RuleReviewRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicabilityRuleRead:
    service = _service(session)
    rule = service.review_rule(
        current_user=current_user,
        rule_id=rule_id,
        decision=payload.decision,
        decision_reason=payload.decision_reason,
        new_state=payload.new_state,
        corrected_data=payload.corrected_data,
    )
    return serialize_rule(rule)


@router.get(
    "/{rule_id}/reviews",
    response_model=list,
    summary="List review decisions for a rule",
)
def list_rule_reviews(
    rule_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
):
    service = _service(session)
    rule = service.get_rule(
        organisation_id=current_user.organisation_id,
        rule_id=rule_id,
    )
    if rule is None:
        raise NotFoundError("rule_not_found", "Applicability rule not found.")
    return [serialize_rule_review(r) for r in rule.reviews]
