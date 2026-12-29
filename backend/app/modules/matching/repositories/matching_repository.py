"""Tenant-scoped repository for Phase 4 matching records."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.matching import (
    DeliveryLocation,
    MatchCostAssumptionProfile,
    MatchDecision,
    MatchResult,
    MatchRun,
    MatchRunStatus,
)


class MatchingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    # -- runs --

    def get_run(self, run_id: uuid.UUID, organisation_id: uuid.UUID) -> MatchRun | None:
        run = self._session.get(MatchRun, run_id)
        if run is None or run.organisation_id != organisation_id:
            return None
        return run

    def list_runs(
        self,
        organisation_id: uuid.UUID,
        *,
        status: str | None = None,
        perspective: str | None = None,
        limit: int = 50,
    ) -> list[MatchRun]:
        stmt = select(MatchRun).where(MatchRun.organisation_id == organisation_id)
        if status:
            stmt = stmt.where(MatchRun.status == status)
        if perspective:
            stmt = stmt.where(MatchRun.perspective == perspective)
        return list(
            self._session.scalars(
                stmt.order_by(MatchRun.created_at.desc()).limit(limit)
            ).all()
        )

    def list_results_for_run(self, run_id: uuid.UUID) -> list[MatchResult]:
        return list(
            self._session.scalars(
                select(MatchResult)
                .where(MatchResult.match_run_id == run_id)
                .order_by(MatchResult.rank.asc(), MatchResult.created_at.asc())
            ).all()
        )

    def get_result(
        self, result_id: uuid.UUID, organisation_id: uuid.UUID
    ) -> MatchResult | None:
        result = self._session.get(MatchResult, result_id)
        if result is None or result.organisation_id != organisation_id:
            return None
        return result

    def list_results(
        self,
        organisation_id: uuid.UUID,
        *,
        result_ids: list[uuid.UUID] | None = None,
        status: str | None = None,
        limit: int = 50,
    ) -> list[MatchResult]:
        stmt = select(MatchResult).where(MatchResult.organisation_id == organisation_id)
        if result_ids is not None:
            stmt = stmt.where(MatchResult.id.in_(result_ids))
        if status:
            stmt = stmt.where(MatchResult.eligibility_status == status)
        return list(
            self._session.scalars(
                stmt.order_by(
                    MatchResult.created_at.desc(), MatchResult.id.asc()
                ).limit(limit)
            ).all()
        )

    def list_stale_candidate_runs(self, organisation_id: uuid.UUID) -> list[MatchRun]:
        return list(
            self._session.scalars(
                select(MatchRun)
                .where(
                    MatchRun.organisation_id == organisation_id,
                    MatchRun.status.in_(
                        [MatchRunStatus.COMPLETED.value, MatchRunStatus.EXPIRED.value]
                    ),
                )
                .order_by(MatchRun.created_at.desc())
                .limit(50)
            ).all()
        )

    # -- decisions --

    def add_decision(self, decision: MatchDecision) -> MatchDecision:
        self._session.add(decision)
        self._session.flush()
        return decision

    def list_decisions(self, result_id: uuid.UUID) -> list[MatchDecision]:
        return list(
            self._session.scalars(
                select(MatchDecision)
                .where(MatchDecision.match_result_id == result_id)
                .order_by(MatchDecision.created_at.asc())
            ).all()
        )

    def latest_decision(self, result_id: uuid.UUID) -> MatchDecision | None:
        decisions = self.list_decisions(result_id)
        return decisions[-1] if decisions else None

    # -- delivery locations --

    def get_delivery_location(
        self, location_id: uuid.UUID, organisation_id: uuid.UUID
    ) -> DeliveryLocation | None:
        location = self._session.get(DeliveryLocation, location_id)
        if location is None or location.organisation_id != organisation_id:
            return None
        return location

    def list_delivery_locations(
        self, organisation_id: uuid.UUID
    ) -> list[DeliveryLocation]:
        return list(
            self._session.scalars(
                select(DeliveryLocation)
                .where(
                    DeliveryLocation.organisation_id == organisation_id,
                    DeliveryLocation.is_active.is_(True),
                )
                .order_by(DeliveryLocation.created_at.desc())
            ).all()
        )

    # -- cost assumption profiles --

    def get_cost_profile(
        self, profile_id: uuid.UUID, organisation_id: uuid.UUID
    ) -> MatchCostAssumptionProfile | None:
        profile = self._session.get(MatchCostAssumptionProfile, profile_id)
        if profile is None or profile.organisation_id != organisation_id:
            return None
        return profile

    def list_cost_profiles(
        self, organisation_id: uuid.UUID
    ) -> list[MatchCostAssumptionProfile]:
        return list(
            self._session.scalars(
                select(MatchCostAssumptionProfile)
                .where(
                    MatchCostAssumptionProfile.organisation_id == organisation_id,
                    MatchCostAssumptionProfile.is_active.is_(True),
                )
                .order_by(MatchCostAssumptionProfile.created_at.desc())
            ).all()
        )

    def to_dict(self, obj: Any) -> dict[str, Any]:
        from fastapi.encoders import jsonable_encoder

        return jsonable_encoder(obj)
