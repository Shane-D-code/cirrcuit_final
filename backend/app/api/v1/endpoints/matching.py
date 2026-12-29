"""Phase 4: Explainable industrial material matching API (Modules A-H)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select

from app.api.dependencies import (
    AdminUser,
    CurrentUser,
    DbSession,
    require_roles,
)
from app.models.matching import MatchRun, MatchRunStatus, MatchScoringConfig
from app.models.user import User, UserRole
from app.modules.matching.config import create_scoring_config
from app.modules.matching.matching_service import MatchingService
from app.schemas.matching import (
    CostAssumptionProfileCreate,
    CostAssumptionProfileRead,
    DeliveryLocationCreate,
    DeliveryLocationRead,
    DeliveryLocationUpdate,
    MatchComparisonRead,
    MatchDecisionCreate,
    MatchDecisionRead,
    MatchResultRead,
    MatchRunCreate,
    MatchRunInvalidateRequest,
    MatchRunRead,
    NearbySupplyItem,
    ReEvaluationCheckItem,
    ScoringConfigCreate,
    ScoringConfigRead,
)

router = APIRouter(prefix="/matches", tags=["matches"])

WriteUser = Annotated[
    User, Depends(require_roles(UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR))
]


def get_matching_service(session: DbSession) -> MatchingService:
    return MatchingService(session)


MatchingServiceDep = Annotated[MatchingService, Depends(get_matching_service)]


def _run_response(service: MatchingService, run: MatchRun) -> MatchRunRead:
    results = service._repo.list_results_for_run(run.id)
    return MatchRunRead.model_validate(
        {
            **{
                field: getattr(run, field)
                for field in MatchRunRead.model_fields
                if hasattr(run, field) and field != "results"
            },
            "results": [
                service.serialise_result(result, perspective=run.perspective)
                for result in results
            ],
        }
    )


# ---------------------------------------------------------------------------
# Module H: delivery locations & nearby discovery
# ---------------------------------------------------------------------------


@router.get(
    "/delivery-locations",
    response_model=list[DeliveryLocationRead],
    summary="List delivery locations for the authenticated organisation",
)
def list_delivery_locations(
    actor: CurrentUser, service: MatchingServiceDep
) -> list[DeliveryLocationRead]:
    return [
        DeliveryLocationRead.model_validate(item)
        for item in service.list_delivery_locations(actor)
    ]


@router.post(
    "/delivery-locations",
    response_model=DeliveryLocationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a delivery location (audited, tenant-scoped)",
)
def create_delivery_location(
    payload: DeliveryLocationCreate, actor: WriteUser, service: MatchingServiceDep
) -> DeliveryLocationRead:
    return DeliveryLocationRead.model_validate(
        service.create_delivery_location(actor, payload)
    )


@router.patch(
    "/delivery-locations/{location_id}",
    response_model=DeliveryLocationRead,
    summary="Update a delivery location (audited, tenant-scoped)",
)
def update_delivery_location(
    location_id: uuid.UUID,
    payload: DeliveryLocationUpdate,
    actor: WriteUser,
    service: MatchingServiceDep,
) -> DeliveryLocationRead:
    return DeliveryLocationRead.model_validate(
        service.update_delivery_location(actor, location_id, payload)
    )


@router.get(
    "/nearby-supply",
    response_model=list[NearbySupplyItem],
    summary="Discover published supply listings within a PostGIS straight-line radius",
)
def nearby_supply(
    actor: CurrentUser,
    service: MatchingServiceDep,
    delivery_location_id: uuid.UUID,
    radius_km: float = Query(default=250, gt=0, le=20000),
    limit: int = Query(default=50, ge=1, le=100),
) -> list[NearbySupplyItem]:
    return [
        NearbySupplyItem.model_validate(item)
        for item in service.nearby_supply(
            actor,
            delivery_location_id=delivery_location_id,
            radius_km=radius_km,
            limit=limit,
        )
    ]


# ---------------------------------------------------------------------------
# Module D & C: cost assumptions and scoring configuration
# ---------------------------------------------------------------------------


@router.get(
    "/cost-assumption-profiles",
    response_model=list[CostAssumptionProfileRead],
    summary="List organisation cost assumption profiles",
)
def list_cost_profiles(
    actor: CurrentUser, service: MatchingServiceDep
) -> list[CostAssumptionProfileRead]:
    return [
        CostAssumptionProfileRead.model_validate(item)
        for item in service.list_cost_profiles(actor)
    ]


@router.post(
    "/cost-assumption-profiles",
    response_model=CostAssumptionProfileRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an organisation cost assumption profile (audited)",
)
def create_cost_profile(
    payload: CostAssumptionProfileCreate, actor: WriteUser, service: MatchingServiceDep
) -> CostAssumptionProfileRead:
    return CostAssumptionProfileRead.model_validate(
        service.create_cost_profile(actor, payload)
    )


@router.get(
    "/scoring-configs",
    response_model=list[ScoringConfigRead],
    summary="List immutable, documented scoring configurations",
)
def list_scoring_configs(
    actor: CurrentUser, service: MatchingServiceDep
) -> list[ScoringConfigRead]:
    del actor
    configs = list(
        service._session.scalars(
            select(MatchScoringConfig).order_by(MatchScoringConfig.created_at.desc())
        ).all()
    )
    return [ScoringConfigRead.model_validate(item) for item in configs]


@router.post(
    "/scoring-configs",
    response_model=ScoringConfigRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create and activate a new versioned scoring configuration (admin, audited)",
)
def create_scoring_config_endpoint(
    payload: ScoringConfigCreate,
    actor: AdminUser,
    session: DbSession,
) -> ScoringConfigRead:
    return ScoringConfigRead.model_validate(
        create_scoring_config(
            session,
            actor=actor,
            config_version=payload.config_version,
            description=payload.description,
            weights=payload.weights,
            assumptions=payload.assumptions,
        )
    )


# ---------------------------------------------------------------------------
# Modules A-F: run, history, re-evaluation, results, comparison
# ---------------------------------------------------------------------------


@router.post(
    "/run",
    response_model=MatchRunRead,
    status_code=status.HTTP_201_CREATED,
    summary="Execute a deterministic explainable matching run (audited)",
)
def run_match(
    payload: MatchRunCreate, actor: WriteUser, service: MatchingServiceDep
) -> MatchRunRead:
    return _run_response(service, service.run_match(actor, payload))


@router.get(
    "/runs",
    response_model=list[MatchRunRead],
    summary="List match runs for the authenticated organisation",
)
def list_runs(
    actor: CurrentUser,
    service: MatchingServiceDep,
    status_filter: Annotated[MatchRunStatus | None, Query(alias="status")] = None,
    perspective: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[MatchRunRead]:
    runs = service.list_runs(
        actor,
        status=status_filter.value if status_filter else None,
        perspective=perspective,
        limit=limit,
    )
    return [_run_response(service, run) for run in runs]


@router.get(
    "/runs/{run_id}",
    response_model=MatchRunRead,
    summary="Retrieve a match run and its explainable results",
)
def get_run(
    run_id: uuid.UUID, actor: CurrentUser, service: MatchingServiceDep
) -> MatchRunRead:
    return _run_response(service, service.get_run(actor, run_id))


@router.post(
    "/runs/{run_id}/invalidate",
    response_model=MatchRunRead,
    summary="Invalidate a match run with reason (audited)",
)
def invalidate_run(
    run_id: uuid.UUID,
    payload: MatchRunInvalidateRequest,
    actor: WriteUser,
    service: MatchingServiceDep,
) -> MatchRunRead:
    return _run_response(service, service.invalidate_run(actor, run_id, payload.reason))


@router.get(
    "/re-evaluation-check",
    response_model=list[ReEvaluationCheckItem],
    summary="Check which match runs are stale and need re-evaluation",
)
def re_evaluation_check(
    actor: CurrentUser, service: MatchingServiceDep
) -> list[ReEvaluationCheckItem]:
    return [
        ReEvaluationCheckItem.model_validate(item)
        for item in service.check_stale_runs(actor)
    ]


@router.post(
    "/re-evaluate",
    response_model=list[MatchRunRead],
    summary="Invalidate stale runs and create linked fresh runs (audited)",
)
def re_evaluate(actor: WriteUser, service: MatchingServiceDep) -> list[MatchRunRead]:
    return [
        _run_response(service, run) for run in service.re_evaluate_stale_runs(actor)
    ]


@router.get(
    "/recommended",
    response_model=list[MatchResultRead],
    summary="Recommended (eligible, ranked) matches from the latest or specified run",
)
def recommended_matches(
    actor: CurrentUser,
    service: MatchingServiceDep,
    run_id: uuid.UUID | None = None,
    min_score: float | None = Query(default=None, ge=0, le=100),
    limit: int = Query(default=50, ge=1, le=100),
) -> list[MatchResultRead]:
    run = service.get_run(actor, run_id) if run_id else None
    perspective = run.perspective if run else "BUYER"
    return [
        MatchResultRead.model_validate(
            service.serialise_result(item, perspective=perspective)
        )
        for item in service.list_recommended(
            actor, run_id=run_id, min_score=min_score, limit=limit
        )
    ]


@router.get(
    "/compare",
    response_model=MatchComparisonRead,
    summary="Side-by-side comparison of technically valid match results",
)
def compare_matches(
    actor: CurrentUser,
    service: MatchingServiceDep,
    result_ids: Annotated[list[uuid.UUID], Query(min_length=2, max_length=4)],
) -> MatchComparisonRead:
    results = service.compare_results(actor, result_ids)
    return MatchComparisonRead(
        results=[
            MatchResultRead.model_validate(
                service.serialise_result(item, perspective="BUYER")
            )
            for item in results
        ],
        compared_attributes=[
            "rank",
            "ranking_score",
            "ranking_components",
            "suitability_summary",
            "delivered_cost",
            "distance_estimate",
            "positive_reasons",
            "negative_reasons",
            "missing_information",
            "evidence_inspector",
        ],
    )


@router.get(
    "/results/{result_id}",
    response_model=MatchResultRead,
    summary="Detailed explainable match result",
)
def get_result(
    result_id: uuid.UUID, actor: CurrentUser, service: MatchingServiceDep
) -> MatchResultRead:
    result = service.get_result(actor, result_id)
    run = service.get_run(actor, result.match_run_id)
    return MatchResultRead.model_validate(
        service.serialise_result(result, perspective=run.perspective)
    )


@router.post(
    "/results/{result_id}/decisions",
    response_model=MatchDecisionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Save, dismiss or request a quote for a match (audited)",
)
def decide_on_match(
    result_id: uuid.UUID,
    payload: MatchDecisionCreate,
    actor: WriteUser,
    service: MatchingServiceDep,
) -> MatchDecisionRead:
    return MatchDecisionRead.model_validate(
        service.record_decision(actor, result_id, payload)
    )


@router.get(
    "/results/{result_id}/decisions",
    response_model=list[MatchDecisionRead],
    summary="Decision history for a match result",
)
def list_decisions(
    result_id: uuid.UUID, actor: CurrentUser, service: MatchingServiceDep
) -> list[MatchDecisionRead]:
    return [
        MatchDecisionRead.model_validate(item)
        for item in service.list_decisions(actor, result_id)
    ]
