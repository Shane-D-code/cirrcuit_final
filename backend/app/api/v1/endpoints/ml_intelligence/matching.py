"""Predictive matching endpoints (Phase 9E)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, status

from app.api.dependencies import CurrentUser, DbSession
from app.modules.ml_intelligence.schemas.prediction import (
    MatchRankingRequest,
    MatchRankingResult,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.predictive_matching_service import (
    PredictiveMatchingService,
)

router = APIRouter(prefix="/matching", tags=["ml-intelligence-matching"])


def _service(session: DbSession) -> PredictiveMatchingService:
    ds = DatasetService(session)
    return PredictiveMatchingService(session, ds)


@router.post(
    "/rank",
    status_code=status.HTTP_200_OK,
    summary="Rank match opportunities with deterministic eligibility first",
)
def rank_match_opportunities(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: MatchRankingRequest,
) -> MatchRankingResult:
    service = _service(session)
    result = service.rank_match_opportunities(
        organisation_id=current_user.organisation_id,
        candidate_matches=payload.candidate_matches,
        use_ml_ranking=payload.use_ml_ranking,
    )
    return MatchRankingResult(**result)


@router.get(
    "/supply-demand-opportunities",
    status_code=status.HTTP_200_OK,
    summary="Identify supply-demand opportunities",
)
def identify_supply_demand_opportunities(
    *,
    current_user: CurrentUser,
    session: DbSession,
) -> Any:
    service = _service(session)
    return service.identify_supply_demand_opportunities(
        organisation_id=current_user.organisation_id,
    )
