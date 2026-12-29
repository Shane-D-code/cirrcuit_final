"""Phase 4 orchestrator: explainable supply-demand matching (Modules A-H).

Deterministic pipeline:
  Module A commercial/administrative eligibility -> Module B shared suitability
  engine + standards/evidence verification -> Module H PostGIS straight-line
  distance -> Module D delivered-cost components -> Module C ranking of eligible
  candidates only -> Module E explainable result snapshots -> Module F immutable
  run/history with change-triggered re-evaluation.

No LLM participates in technical eligibility or ranking.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.listing import DemandListing, ListingStatus, SupplyListing
from app.models.matching import (
    DeliveryLocation,
    EligibilityStatus,
    MatchCostAssumptionProfile,
    MatchDecision,
    MatchDecisionType,
    MatchPerspective,
    MatchResult,
    MatchRun,
    MatchRunStatus,
)
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.models.user import User
from app.modules.knowledge_graph.models.facility import Facility
from app.modules.matching.config import (
    MATCH_VERSION,
    availability_ttl_hours,
    get_active_scoring_config,
    get_scoring_config_by_version,
)
from app.modules.matching.cost import (
    estimate_delivered_cost,
    normalise_cost_assumptions,
)
from app.modules.matching.eligibility import evaluate_commercial_eligibility
from app.modules.matching.explanations import (
    VISIBILITY_BUYER_ONLY,
    redact_evidence_inspector_for_seller,
    redact_suitability_summary_for_seller,
    tag_reasons,
    visible_reasons,
)
from app.modules.matching.geospatial import (
    build_distance_estimate,
    compute_straight_line_km,
    find_nearby_supply_listings,
)
from app.modules.matching.ranking import RankingInput, rank_eligible_candidates
from app.modules.matching.repositories.matching_repository import MatchingRepository
from app.modules.matching.suitability_adapter import (
    build_suitability_summary,
    evaluate_candidate_suitability,
)
from app.schemas.listing import (
    DemandListingPublic,
    DemandListingRestricted,
    SupplyListingPublic,
)
from app.schemas.matching import (
    CostAssumptionProfileCreate,
    DeliveryLocationCreate,
    DeliveryLocationUpdate,
    MatchDecisionCreate,
    MatchRunCreate,
)
from app.services.audit_service import record_audit_event

MAX_CANDIDATES_PER_RUN = 100


def _sha256(payload: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()


def _jsonable(payload: Any) -> Any:
    """Make an arbitrary structure JSON-serialisable (Decimal -> str)."""

    return json.loads(json.dumps(payload, default=str))


class MatchingService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = MatchingRepository(session)

    # ------------------------------------------------------------------
    # Module H: delivery locations and nearby discovery
    # ------------------------------------------------------------------

    def create_delivery_location(
        self, actor: User, payload: DeliveryLocationCreate
    ) -> DeliveryLocation:
        location = DeliveryLocation(
            organisation_id=actor.organisation_id,
            **payload.model_dump(),
        )
        self._session.add(location)
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="match.delivery_location_created",
            entity_type="delivery_location",
            entity_id=location.id,
            metadata={
                "name": payload.name,
                "has_coordinates": location.has_coordinates,
            },
        )
        self._session.commit()
        self._session.refresh(location)
        return location

    def update_delivery_location(
        self, actor: User, location_id: uuid.UUID, payload: DeliveryLocationUpdate
    ) -> DeliveryLocation:
        location = self._repo.get_delivery_location(location_id, actor.organisation_id)
        if location is None:
            raise NotFoundError(
                "delivery_location_not_found", "Delivery location not found."
            )
        changes = payload.model_dump(exclude_unset=True)
        lat = changes.get("latitude", location.latitude)
        lon = changes.get("longitude", location.longitude)
        if (lat is None) != (lon is None):
            raise ValidationError(
                "invalid_coordinates",
                "latitude and longitude must be provided together.",
            )
        for key, value in changes.items():
            setattr(location, key, value)
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="match.delivery_location_updated",
            entity_type="delivery_location",
            entity_id=location.id,
            metadata={"fields": sorted(changes.keys())},
        )
        self._session.commit()
        self._session.refresh(location)
        return location

    def list_delivery_locations(self, actor: User) -> list[DeliveryLocation]:
        return self._repo.list_delivery_locations(actor.organisation_id)

    def nearby_supply(
        self,
        actor: User,
        *,
        delivery_location_id: uuid.UUID,
        radius_km: float,
        limit: int,
    ) -> list[dict[str, Any]]:
        location = self._repo.get_delivery_location(
            delivery_location_id, actor.organisation_id
        )
        if location is None:
            raise NotFoundError(
                "delivery_location_not_found", "Delivery location not found."
            )
        if not location.has_coordinates:
            raise ValidationError(
                "missing_coordinates",
                "Delivery location must have latitude and longitude for nearby discovery.",
            )
        pairs = find_nearby_supply_listings(
            self._session,
            latitude=location.latitude,
            longitude=location.longitude,
            radius_km=radius_km,
            limit=limit,
        )
        return [
            {
                "supply_listing": SupplyListingPublic.model_validate(
                    listing
                ).model_dump(mode="json"),
                "distance_km": distance_km,
                "distance_estimate": build_distance_estimate(
                    to_delivery_location_id=location.id,
                    to_latitude=location.latitude,
                    to_longitude=location.longitude,
                    distance_km=distance_km,
                    perspective="BUYER",
                ),
            }
            for listing, distance_km in pairs
        ]

    # ------------------------------------------------------------------
    # Module D: organisation cost assumption profiles
    # ------------------------------------------------------------------

    def create_cost_profile(
        self, actor: User, payload: CostAssumptionProfileCreate
    ) -> MatchCostAssumptionProfile:
        data = payload.model_dump()
        name = data.pop("name")
        notes = data.pop("notes")
        profile = MatchCostAssumptionProfile(
            organisation_id=actor.organisation_id,
            name=name,
            notes=notes,
            created_by_user_id=actor.id,
            **data,
        )
        self._session.add(profile)
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="match.cost_assumption_profile_created",
            entity_type="match_cost_assumption_profile",
            entity_id=profile.id,
            metadata={"name": name, "currency": payload.currency},
        )
        self._session.commit()
        self._session.refresh(profile)
        return profile

    def list_cost_profiles(self, actor: User) -> list[MatchCostAssumptionProfile]:
        return self._repo.list_cost_profiles(actor.organisation_id)

    def _resolve_cost_assumptions(
        self, actor: User, payload: MatchRunCreate
    ) -> dict[str, Any] | None:
        if payload.cost_assumptions is not None:
            return {
                **payload.cost_assumptions.model_dump(),
                "profile_id": None,
                "source": "RUN_INLINE_ASSUMPTIONS",
            }
        if payload.cost_assumption_profile_id is not None:
            profile = self._repo.get_cost_profile(
                payload.cost_assumption_profile_id, actor.organisation_id
            )
            if profile is None:
                raise NotFoundError(
                    "cost_assumption_profile_not_found",
                    "Cost assumption profile not found for this organisation.",
                )
            return {
                "currency": profile.currency,
                "freight_rate_per_tonne_km": profile.freight_rate_per_tonne_km,
                "handling_cost_per_tonne": profile.handling_cost_per_tonne,
                "tax_rate_percent": profile.tax_rate_percent,
                "supplier_contribution_per_tonne": profile.supplier_contribution_per_tonne,
                "supplier_contribution_confirmed": False,
                "profile_id": profile.id,
                "source": "ORGANISATION_COST_PROFILE",
            }
        return None

    # ------------------------------------------------------------------
    # Candidate discovery and distance
    # ------------------------------------------------------------------

    def _candidate_pairs(
        self, actor: User, payload: MatchRunCreate
    ) -> list[tuple[SupplyListing, DemandListing]]:
        if payload.perspective == MatchPerspective.BUYER:
            demand = self._session.get(DemandListing, payload.demand_listing_id)
            if demand is None or demand.organisation_id != actor.organisation_id:
                raise ForbiddenError(
                    "insufficient_permissions",
                    "Buyer matching requires a demand listing owned by your organisation.",
                )
            if payload.supply_listing_id is not None:
                supply = self._session.get(SupplyListing, payload.supply_listing_id)
                if supply is None:
                    raise NotFoundError(
                        "supply_listing_not_found", "Supply listing not found."
                    )
                return [(supply, demand)]
            supplies = list(
                self._session.scalars(
                    select(SupplyListing)
                    .where(
                        SupplyListing.material_concept_id == demand.material_concept_id,
                        SupplyListing.status == ListingStatus.PUBLISHED.value,
                    )
                    .order_by(SupplyListing.id.asc())
                    .limit(MAX_CANDIDATES_PER_RUN)
                ).all()
            )
            return [(supply, demand) for supply in supplies]

        supply = self._session.get(SupplyListing, payload.supply_listing_id)
        if supply is None or supply.organisation_id != actor.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "Seller matching requires a supply listing owned by your organisation.",
            )
        if payload.demand_listing_id is not None:
            demand = self._session.get(DemandListing, payload.demand_listing_id)
            if demand is None:
                raise NotFoundError(
                    "demand_listing_not_found", "Demand listing not found."
                )
            return [(supply, demand)]
        demands = list(
            self._session.scalars(
                select(DemandListing)
                .where(
                    DemandListing.material_concept_id == supply.material_concept_id,
                    DemandListing.status == ListingStatus.PUBLISHED.value,
                )
                .order_by(DemandListing.id.asc())
                .limit(MAX_CANDIDATES_PER_RUN)
            ).all()
        )
        return [(supply, demand) for demand in demands]

    def _distance_for_candidate(
        self,
        *,
        supply: SupplyListing,
        demand: DemandListing,
        perspective: str,
    ) -> tuple[dict[str, Any], float | None]:
        if perspective == MatchPerspective.SELLER.value:
            return (
                build_distance_estimate(
                    from_facility_id=supply.facility_id, perspective=perspective
                ),
                None,
            )
        facility = self._session.get(Facility, supply.facility_id)
        location = (
            self._repo.get_delivery_location(
                demand.delivery_location_id, demand.organisation_id
            )
            if demand.delivery_location_id is not None
            else None
        )
        distance_km: float | None = None
        if (
            facility is not None
            and facility.latitude is not None
            and facility.longitude is not None
            and location is not None
            and location.has_coordinates
        ):
            distance_km = compute_straight_line_km(
                self._session,
                from_latitude=facility.latitude,
                from_longitude=facility.longitude,
                to_latitude=location.latitude,
                to_longitude=location.longitude,
            )
        estimate = build_distance_estimate(
            from_facility_id=supply.facility_id,
            from_latitude=facility.latitude if facility else None,
            from_longitude=facility.longitude if facility else None,
            to_delivery_location_id=location.id if location else None,
            to_latitude=location.latitude if location else None,
            to_longitude=location.longitude if location else None,
            distance_km=distance_km,
            perspective=perspective,
        )
        return estimate, distance_km

    def _snapshots(
        self, supply: SupplyListing, demand: DemandListing, perspective: str
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        profile = self._session.get(MaterialProfile, supply.material_profile_id)
        concept = self._session.get(MaterialConcept, supply.material_concept_id)
        material_snapshot = {
            "id": str(profile.id) if profile else str(supply.material_profile_id),
            "profile_name": profile.profile_name if profile else None,
            "profile_status": profile.profile_status if profile else None,
            "material_concept_id": str(supply.material_concept_id),
            "concept_code": concept.canonical_code if concept else None,
            "concept_name": concept.preferred_name if concept else None,
            "concept_lifecycle_status": concept.lifecycle_status if concept else None,
        }
        supply_snapshot = SupplyListingPublic.model_validate(supply).model_dump(
            mode="json"
        )
        if perspective == MatchPerspective.BUYER.value:
            demand_snapshot = DemandListingRestricted.model_validate(demand).model_dump(
                mode="json"
            )
        else:
            demand_snapshot = DemandListingPublic.model_validate(demand).model_dump(
                mode="json"
            )
        return material_snapshot, supply_snapshot, demand_snapshot

    @staticmethod
    def _fingerprint_payload(delivered_cost: dict[str, Any]) -> dict[str, Any]:
        """Delivered-cost fingerprint input: stable across re-computation.

        The estimate timestamp changes on every call and must not drive
        re-evasion; only the components, assumptions and status matter.
        """
        stable = dict(delivered_cost)
        stable.pop("estimate_timestamp", None)
        return stable

    def _fingerprint_from_evaluation(
        self,
        *,
        supply: SupplyListing,
        demand: DemandListing,
        perspective: str,
        config_version: str,
        commercial_checks: list[dict[str, Any]],
        suitability_version: str,
        suitability_status: str,
        delivered_cost: dict[str, Any],
        distance_estimate: dict[str, Any],
        assumptions: dict[str, Any] | None,
        max_distance_km: float | None,
    ) -> str:
        return _sha256(
            {
                "match_version": MATCH_VERSION,
                "config_version": config_version,
                "perspective": perspective,
                "supply_id": str(supply.id),
                "demand_id": str(demand.id),
                "supply_updated_at": str(supply.updated_at),
                "demand_updated_at": str(demand.updated_at),
                "supply_status": supply.status,
                "demand_status": demand.status,
                "asking_price": str(supply.asking_price),
                "price_basis": supply.price_basis,
                "commercial_checks": commercial_checks,
                "suitability_version": suitability_version,
                "suitability_status": suitability_status,
                "delivered_cost": self._fingerprint_payload(delivered_cost),
                "distance": distance_estimate,
                "assumptions": normalise_cost_assumptions(assumptions),
                "max_distance_km": max_distance_km,
            }
        )

    def _evaluate_pair(
        self,
        *,
        supply: SupplyListing,
        demand: DemandListing,
        buyer_organisation_id: uuid.UUID,
        perspective: str,
        assumptions: dict[str, Any] | None,
        max_distance_km: float | None,
        config_version: str,
    ) -> dict[str, Any]:
        commercial = evaluate_commercial_eligibility(
            self._session, supply=supply, demand=demand
        )
        suitability = evaluate_candidate_suitability(
            self._session,
            supply=supply,
            demand=demand,
            buyer_organisation_id=buyer_organisation_id,
        )
        distance_estimate, distance_km = self._distance_for_candidate(
            supply=supply, demand=demand, perspective=perspective
        )
        delivered_cost, cost_missing = estimate_delivered_cost(
            supply=supply,
            demand_quantity=commercial.matched_quantity or demand.required_quantity,
            demand_unit=commercial.matched_unit or demand.quantity_unit,
            distance_km=distance_km,
            assumptions=assumptions,
        )
        missing_information = (
            commercial.missing_information
            + suitability.missing_information
            + cost_missing
        )

        status = "ELIGIBLE"
        if commercial.status == "INELIGIBLE" or suitability.status == "INELIGIBLE":
            status = "INELIGIBLE"
        elif (
            commercial.status == "REVIEW_REQUIRED"
            or suitability.status == "REVIEW_REQUIRED"
        ):
            status = "REVIEW_REQUIRED"

        if (
            max_distance_km is not None and perspective == MatchPerspective.BUYER.value
        ) and (distance_km is None or distance_km > max_distance_km):
            status = "INELIGIBLE"
            commercial.checks.append(
                {
                    "code": "GEOGRAPHIC_FILTER",
                    "status": "FAIL",
                    "passed": False,
                    "reason": (
                        f"PostGIS straight-line distance "
                        f"{distance_km if distance_km is not None else 'unknown'} km "
                        f"exceeds geographic filter radius {max_distance_km} km "
                        "or coordinates are unavailable."
                    ),
                }
            )
            commercial.negative_reasons.append(commercial.checks[-1]["reason"])

        # Tag reasons with visibility so seller responses never expose restricted
        # buyer application identity or buyer-specific property specifications.
        app_tokens = (
            (suitability.application_name,) if suitability.application_name else ()
        )
        pos_reasons = tag_reasons(
            commercial.positive_reasons,
            buyer_only_codes={"APPLICATION_IDENTIFIED"},
            code="APPLICATION_IDENTIFIED",
        ) + tag_reasons(suitability.positive_reasons, buyer_only_tokens=app_tokens)
        neg_reasons = tag_reasons(commercial.negative_reasons) + tag_reasons(
            suitability.negative_reasons, buyer_only_tokens=app_tokens
        )
        tagged_missing = tag_reasons(missing_information, buyer_only_tokens=app_tokens)
        # Ranking explanation may be appended after ranking (BOTH visibility).
        if status == "ELIGIBLE":
            pos_reasons.append(
                {
                    "text": "Passed all deterministic eligibility and suitability checks.",
                    "visibility": VISIBILITY_BUYER_ONLY
                    if perspective == "SELLER"
                    else "BOTH",
                }
            )

        fingerprint = self._fingerprint_from_evaluation(
            supply=supply,
            demand=demand,
            perspective=perspective,
            config_version=config_version,
            commercial_checks=commercial.checks,
            suitability_version=suitability.assessment_version,
            suitability_status=suitability.status,
            delivered_cost=delivered_cost,
            distance_estimate=distance_estimate,
            assumptions=assumptions,
            max_distance_km=max_distance_km,
        )
        summary = build_suitability_summary(suitability)

        return {
            "status": status,
            "commercial": commercial,
            "suitability": suitability,
            "distance_estimate": distance_estimate,
            "delivered_cost": delivered_cost,
            "positive_reasons": pos_reasons,
            "negative_reasons": neg_reasons,
            "missing_information": tagged_missing,
            "source_fingerprint": fingerprint,
            "suitability_summary": summary,
            "evidence_inspector": suitability.evidence_inspector,
            "quantity_ratio": (
                min(
                    1.0,
                    float(commercial.matched_quantity or Decimal(0))
                    / float(supply.available_quantity),
                )
                if commercial.matched_quantity is not None
                else 0.0
            ),
            "evidence_completeness": self._evidence_completeness(suitability),
            "quality_fit": self._quality_fit(suitability),
            "delivery_constraints_score": self._delivery_constraints_score(
                supply, demand
            ),
        }

    @staticmethod
    def _evidence_completeness(suitability: Any) -> float:
        requirements = suitability.requirement_assessments
        demand_properties = suitability.demand_property_assessments
        total = len(requirements) + len(demand_properties)
        if total == 0:
            return 0.0
        evidenced = sum(
            1
            for item in requirements
            if item["outcome"] == "SATISFIED" and item["evidence_record_id"] is not None
        ) + sum(
            1
            for item in demand_properties
            if item["outcome"] == "SATISFIED" and item["evidence_record_id"] is not None
        )
        return evidenced / total

    @staticmethod
    def _quality_fit(suitability: Any) -> float:
        score = (suitability.overall_score or 0.0) / 100.0
        demand_properties = suitability.demand_property_assessments
        if not demand_properties:
            return score
        satisfied = sum(
            1 for item in demand_properties if item["outcome"] == "SATISFIED"
        )
        return 0.6 * score + 0.4 * (satisfied / len(demand_properties))

    @staticmethod
    def _delivery_constraints_score(
        supply: SupplyListing, demand: DemandListing
    ) -> float:
        if supply.supply_frequency == demand.delivery_frequency:
            return 1.0
        if (
            demand.delivery_frequency == "ONE_OFF"
            and supply.supply_frequency != "ONE_OFF"
        ):
            return 1.0
        if (
            supply.supply_frequency == "ONE_OFF"
            and supply.expected_recurring_availability
        ):
            return 0.75
        return 0.0

    # ------------------------------------------------------------------
    # Modules A-F: Match run execution
    # ------------------------------------------------------------------

    def run_match(self, actor: User, payload: MatchRunCreate) -> MatchRun:
        config = (
            get_scoring_config_by_version(self._session, payload.config_version)
            if payload.config_version
            else get_active_scoring_config(self._session)
        )
        assumptions = self._resolve_cost_assumptions(actor, payload)
        pairs = self._candidate_pairs(actor, payload)
        filters = {
            "max_distance_km": payload.max_distance_km,
            "supply_listing_id": str(payload.supply_listing_id)
            if payload.supply_listing_id
            else None,
            "demand_listing_id": str(payload.demand_listing_id)
            if payload.demand_listing_id
            else None,
        }
        now = datetime.now(UTC)
        run = MatchRun(
            organisation_id=actor.organisation_id,
            requested_by_user_id=actor.id,
            demand_listing_id=payload.demand_listing_id,
            supply_listing_id=payload.supply_listing_id,
            perspective=payload.perspective.value,
            match_version=MATCH_VERSION,
            scoring_config_id=config.id,
            scoring_config_version=config.config_version,
            status=MatchRunStatus.COMPLETED.value,
            trigger=payload.trigger,
            supersedes_run_id=payload.supersedes_run_id,
            candidates_evaluated=len(pairs),
            input_fingerprint="pending",
            cost_assumptions=_jsonable(normalise_cost_assumptions(assumptions)),
            filters=_jsonable(filters),
            expires_at=now + timedelta(hours=availability_ttl_hours(config)),
        )
        self._session.add(run)
        self._session.flush()

        evaluations: list[
            tuple[SupplyListing, DemandListing, dict[str, Any], MatchResult]
        ] = []
        for supply, demand in pairs:
            evaluation = self._evaluate_pair(
                supply=supply,
                demand=demand,
                buyer_organisation_id=(
                    demand.organisation_id
                    if payload.perspective == MatchPerspective.BUYER
                    else actor.organisation_id
                ),
                perspective=payload.perspective.value,
                assumptions=assumptions,
                max_distance_km=payload.max_distance_km,
                config_version=config.config_version,
            )
            material_snapshot, supply_snapshot, demand_snapshot = self._snapshots(
                supply, demand, payload.perspective.value
            )
            suitability_summary = (
                redact_suitability_summary_for_seller(evaluation["suitability_summary"])
                if payload.perspective == MatchPerspective.SELLER
                else evaluation["suitability_summary"]
            )
            evidence_inspector = (
                redact_evidence_inspector_for_seller(evaluation["evidence_inspector"])
                if payload.perspective == MatchPerspective.SELLER
                else evaluation["evidence_inspector"]
            )
            result = MatchResult(
                match_run_id=run.id,
                organisation_id=actor.organisation_id,
                supply_listing_id=supply.id,
                demand_listing_id=demand.id,
                material_profile_id=supply.material_profile_id,
                material_concept_id=supply.material_concept_id,
                suitability_assessment_id=evaluation["suitability"].assessment_id,
                assessment_version=evaluation["suitability"].assessment_version,
                assessed_at=evaluation["suitability"].assessed_at,
                eligibility_status=evaluation["status"],
                positive_reasons=evaluation["positive_reasons"],
                negative_reasons=evaluation["negative_reasons"],
                missing_information=evaluation["missing_information"],
                eligibility_checks=evaluation["commercial"].checks,
                suitability_summary=suitability_summary,
                delivered_cost=_jsonable(evaluation["delivered_cost"]),
                distance_estimate=evaluation["distance_estimate"],
                evidence_inspector=evidence_inspector,
                material_profile_snapshot=material_snapshot,
                supply_listing_snapshot=supply_snapshot,
                demand_listing_snapshot=demand_snapshot,
                source_fingerprint=evaluation["source_fingerprint"],
            )
            self._session.add(result)
            evaluations.append((supply, demand, evaluation, result))

        # Module C: rank eligible candidates only.
        ranking_inputs = [
            RankingInput(
                result=result,
                evidence_completeness=evaluation["evidence_completeness"],
                quality_fit=evaluation["quality_fit"],
                quantity_ratio=evaluation["quantity_ratio"],
                delivery_constraints_score=evaluation["delivery_constraints_score"],
                supply_availability_date=supply.availability_date,
                demand_target_delivery_date=demand.target_delivery_date,
                delivered_cost_total=(
                    Decimal(str(evaluation["delivered_cost"]["delivered_cost_total"]))
                    if evaluation["delivered_cost"]["delivered_cost_total"] is not None
                    else None
                ),
                distance_km=evaluation["distance_estimate"]["distance_km"],
            )
            for supply, demand, evaluation, result in evaluations
            if result.eligibility_status == EligibilityStatus.ELIGIBLE.value
        ]
        ranked = rank_eligible_candidates(candidates=ranking_inputs, config=config)
        for item in ranked:
            result = item["result"]
            result.positive_reasons = list(result.positive_reasons) + [
                {
                    "text": text,
                    "visibility": (
                        VISIBILITY_BUYER_ONLY
                        if payload.perspective == MatchPerspective.SELLER
                        else "BOTH"
                    ),
                }
                for text in item["positive_reasons"]
            ]

        run.eligible_count = len(ranking_inputs)
        run.ineligible_count = sum(
            1 for _, _, _, r in evaluations if r.eligibility_status == "INELIGIBLE"
        )
        run.review_required_count = sum(
            1 for _, _, _, r in evaluations if r.eligibility_status == "REVIEW_REQUIRED"
        )
        run.input_fingerprint = _sha256(
            {
                "match_version": MATCH_VERSION,
                "config_version": config.config_version,
                "perspective": payload.perspective.value,
                "filters": filters,
                "assumptions": normalise_cost_assumptions(assumptions),
                "candidates": sorted(
                    [
                        [
                            str(r.supply_listing_id),
                            str(r.demand_listing_id),
                            r.source_fingerprint,
                        ]
                        for _, _, _, r in evaluations
                    ]
                ),
            }
        )
        run.assessment_fingerprint = _sha256(
            {
                "assessments": sorted(
                    {r.assessment_version for _, _, _, r in evaluations}
                )
            }
        )
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="match.run_created",
            entity_type="match_run",
            entity_id=run.id,
            metadata={
                "match_version": MATCH_VERSION,
                "scoring_config_version": config.config_version,
                "perspective": payload.perspective.value,
                "trigger": payload.trigger,
                "supersedes_run_id": str(payload.supersedes_run_id)
                if payload.supersedes_run_id
                else None,
                "candidates_evaluated": run.candidates_evaluated,
                "eligible_count": run.eligible_count,
                "ineligible_count": run.ineligible_count,
                "review_required_count": run.review_required_count,
                "input_fingerprint": run.input_fingerprint,
            },
        )
        self._session.commit()
        self._session.refresh(run)
        return run

    # ------------------------------------------------------------------
    # Module F: history, expiration, invalidation, re-evaluation
    # ------------------------------------------------------------------

    def _expire_overdue_runs(self, organisation_id: uuid.UUID) -> None:
        now = datetime.now(UTC)
        overdue = list(
            self._session.scalars(
                select(MatchRun).where(
                    MatchRun.organisation_id == organisation_id,
                    MatchRun.status == MatchRunStatus.COMPLETED.value,
                    MatchRun.expires_at.is_not(None),
                    MatchRun.expires_at <= now,
                )
            ).all()
        )
        for run in overdue:
            run.status = MatchRunStatus.EXPIRED.value
            record_audit_event(
                self._session,
                organisation_id=organisation_id,
                actor_user_id=None,
                action="match.run_expired",
                entity_type="match_run",
                entity_id=run.id,
                metadata={"expired_at": now.isoformat()},
            )
        if overdue:
            self._session.commit()

    def invalidate_run(self, actor: User, run_id: uuid.UUID, reason: str) -> MatchRun:
        run = self._repo.get_run(run_id, actor.organisation_id)
        if run is None:
            raise NotFoundError("match_run_not_found", "Match run not found.")
        if run.status == MatchRunStatus.INVALIDATED.value:
            return run
        now = datetime.now(UTC)
        run.status = MatchRunStatus.INVALIDATED.value
        run.invalidated_at = now
        run.invalidation_reason = reason
        for result in self._repo.list_results_for_run(run.id):
            result.invalidated_at = now
            result.invalidation_reason = reason
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="match.run_invalidated",
            entity_type="match_run",
            entity_id=run.id,
            metadata={"reason": reason},
        )
        self._session.commit()
        self._session.refresh(run)
        return run

    def check_stale_runs(self, actor: User) -> list[dict[str, Any]]:
        """Detect runs whose evidence, listings, requirements or cost assumptions changed."""
        self._expire_overdue_runs(actor.organisation_id)
        checks: list[dict[str, Any]] = []
        for run in self._repo.list_stale_candidate_runs(actor.organisation_id):
            config = get_scoring_config_by_version(
                self._session, run.scoring_config_version
            )
            assumptions = run.cost_assumptions
            filters = run.filters or {}
            perspective = run.perspective
            results = self._repo.list_results_for_run(run.id)
            current_fingerprints: list[list[str]] = []
            for result in results:
                supply = self._session.get(SupplyListing, result.supply_listing_id)
                demand = self._session.get(DemandListing, result.demand_listing_id)
                if supply is None or demand is None:
                    current_fingerprints.append(
                        [
                            str(result.supply_listing_id),
                            str(result.demand_listing_id),
                            "MISSING",
                        ]
                    )
                    continue
                current = self._evaluate_pair(
                    supply=supply,
                    demand=demand,
                    buyer_organisation_id=(
                        demand.organisation_id
                        if perspective == MatchPerspective.BUYER.value
                        else run.organisation_id
                    ),
                    perspective=perspective,
                    assumptions=assumptions,
                    max_distance_km=filters.get("max_distance_km"),
                    config_version=config.config_version,
                )
                current_fingerprints.append(
                    [
                        str(supply.id),
                        str(demand.id),
                        current["source_fingerprint"],
                    ]
                )

            current_run_fingerprint = _sha256(
                {
                    "match_version": MATCH_VERSION,
                    "config_version": config.config_version,
                    "perspective": perspective,
                    "filters": filters,
                    "assumptions": normalise_cost_assumptions(assumptions),
                    "candidates": sorted(current_fingerprints),
                }
            )
            is_stale = current_run_fingerprint != run.input_fingerprint
            checks.append(
                {
                    "run_id": run.id,
                    "stored_fingerprint": run.input_fingerprint,
                    "current_fingerprint": current_run_fingerprint,
                    "is_stale": is_stale,
                    "reasons": (
                        [
                            (
                                "Material evidence, suitability assessment, listings, "
                                "mandatory requirements, permits or cost assumptions changed "
                                "since this run."
                            ),
                            "Re-evaluation is required before relying on this run.",
                        ]
                        if is_stale
                        else []
                    ),
                }
            )
        return checks

    def re_evaluate_stale_runs(self, actor: User) -> list[MatchRun]:
        """Invalidate stale runs and create fresh, linked runs; never overwrite."""
        stale = [item for item in self.check_stale_runs(actor) if item["is_stale"]]
        new_runs: list[MatchRun] = []
        for item in stale:
            old_run = self._repo.get_run(item["run_id"], actor.organisation_id)
            if old_run is None:
                continue
            self.invalidate_run(
                actor,
                old_run.id,
                "Re-evaluation triggered by changed evidence, listing, requirements or cost assumptions.",
            )
            filters = old_run.filters or {}
            payload = MatchRunCreate(
                perspective=MatchPerspective(old_run.perspective),
                demand_listing_id=old_run.demand_listing_id
                or filters.get("demand_listing_id"),
                supply_listing_id=old_run.supply_listing_id
                or filters.get("supply_listing_id"),
                cost_assumption_profile_id=None,
                cost_assumptions=None,
                max_distance_km=filters.get("max_distance_km"),
                config_version=old_run.scoring_config_version,
                trigger="REEVALUATION",
                supersedes_run_id=old_run.id,
            )
            # Preserve original inline cost assumptions exactly.
            new_run = self._run_with_preserved_assumptions(
                actor, payload, old_run.cost_assumptions
            )
            new_runs.append(new_run)
        return new_runs

    def _run_with_preserved_assumptions(
        self,
        actor: User,
        payload: MatchRunCreate,
        preserved_assumptions: dict[str, Any] | None,
    ) -> MatchRun:
        """Run match preserving a previous run's exact cost assumptions snapshot."""
        if preserved_assumptions is None:
            return self.run_match(actor, payload)
        # Temporarily convert the snapshot into a validated inline assumption set.
        from app.schemas.matching import CostAssumptionsInput

        inline = CostAssumptionsInput(
            currency=preserved_assumptions["currency"],
            freight_rate_per_tonne_km=preserved_assumptions[
                "freight_rate_per_tonne_km"
            ],
            handling_cost_per_tonne=preserved_assumptions["handling_cost_per_tonne"],
            tax_rate_percent=preserved_assumptions["tax_rate_percent"],
            supplier_contribution_per_tonne=preserved_assumptions[
                "supplier_contribution_per_tonne"
            ],
        )
        payload.cost_assumptions = inline
        # Preserve the original source in the run audit trail.
        run = self.run_match(actor, payload)
        run.cost_assumptions = _jsonable(
            {
                **preserved_assumptions,
                "source": preserved_assumptions.get(
                    "source", "PRESERVED_FROM_SUPERSEDED_RUN"
                ),
            }
        )
        self._session.commit()
        return run

    def get_run(self, actor: User, run_id: uuid.UUID) -> MatchRun:
        self._expire_overdue_runs(actor.organisation_id)
        run = self._repo.get_run(run_id, actor.organisation_id)
        if run is None:
            raise NotFoundError("match_run_not_found", "Match run not found.")
        return run

    def list_runs(
        self,
        actor: User,
        *,
        status: str | None = None,
        perspective: str | None = None,
        limit: int = 50,
    ) -> list[MatchRun]:
        self._expire_overdue_runs(actor.organisation_id)
        return self._repo.list_runs(
            actor.organisation_id, status=status, perspective=perspective, limit=limit
        )

    def get_result(self, actor: User, result_id: uuid.UUID) -> MatchResult:
        result = self._repo.get_result(result_id, actor.organisation_id)
        if result is None:
            raise NotFoundError("match_result_not_found", "Match result not found.")
        return result

    def list_recommended(
        self,
        actor: User,
        *,
        run_id: uuid.UUID | None = None,
        min_score: float | None = None,
        limit: int = 50,
    ) -> list[MatchResult]:
        if run_id is not None:
            run = self.get_run(actor, run_id)
            results = self._repo.list_results_for_run(run.id)
        else:
            runs = self.list_runs(actor, status=MatchRunStatus.COMPLETED.value, limit=1)
            results = self._repo.list_results_for_run(runs[0].id) if runs else []
        eligible = [
            r
            for r in results
            if r.eligibility_status == EligibilityStatus.ELIGIBLE.value
            and r.rank is not None
            and (
                min_score is None
                or (r.ranking_score or Decimal(0)) >= Decimal(str(min_score))
            )
        ]
        return eligible[:limit]

    def compare_results(
        self, actor: User, result_ids: list[uuid.UUID]
    ) -> list[MatchResult]:
        """Compare 2-4 technically valid (ELIGIBLE) match results."""
        if len(result_ids) < 2 or len(result_ids) > 4:
            raise ValidationError(
                "invalid_comparison_size",
                "Select between 2 and 4 match results to compare.",
            )
        if len(set(result_ids)) != len(result_ids):
            raise ValidationError(
                "duplicate_comparison_results", "Duplicate results are not allowed."
            )
        results = [self.get_result(actor, result_id) for result_id in result_ids]
        ineligible = [
            str(r.id)
            for r in results
            if r.eligibility_status != EligibilityStatus.ELIGIBLE.value
        ]
        if ineligible:
            raise ValidationError(
                "ineligible_comparison_candidate",
                f"Only technically eligible matches can be compared: {', '.join(ineligible)}.",
            )
        return results

    # ------------------------------------------------------------------
    # Module G: decisions (save, dismiss, quote request)
    # ------------------------------------------------------------------

    def record_decision(
        self, actor: User, result_id: uuid.UUID, payload: MatchDecisionCreate
    ) -> MatchDecision:
        result = self.get_result(actor, result_id)
        if result.organisation_id != actor.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only act on match results belonging to your organisation.",
            )
        quote_reference = payload.quote_reference
        if (
            payload.decision == MatchDecisionType.QUOTE_REQUESTED
            and not quote_reference
        ):
            quote_reference = f"Q-{uuid.uuid4().hex[:12].upper()}"
        decision = MatchDecision(
            organisation_id=actor.organisation_id,
            match_result_id=result.id,
            actor_user_id=actor.id,
            decision=payload.decision.value,
            notes=payload.notes,
            quote_reference=quote_reference,
        )
        self._repo.add_decision(decision)
        action = {
            MatchDecisionType.SAVED.value: "match.decision_saved",
            MatchDecisionType.DISMISSED.value: "match.decision_dismissed",
            MatchDecisionType.QUOTE_REQUESTED.value: "match.quote_requested",
        }[payload.decision.value]
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action=action,
            entity_type="match_result",
            entity_id=result.id,
            metadata={
                "decision": payload.decision.value,
                "quote_reference": quote_reference,
                "match_run_id": str(result.match_run_id),
            },
        )
        self._session.commit()
        self._session.refresh(decision)
        return decision

    def list_decisions(self, actor: User, result_id: uuid.UUID) -> list[MatchDecision]:
        self.get_result(actor, result_id)
        return self._repo.list_decisions(result_id)

    # ------------------------------------------------------------------
    # Perspective-safe serialisation
    # ------------------------------------------------------------------

    def serialise_result(
        self, result: MatchResult, *, perspective: str
    ) -> dict[str, Any]:
        decisions = self._repo.list_decisions(result.id)
        payload: dict[str, Any] = {
            "id": result.id,
            "match_run_id": result.match_run_id,
            "organisation_id": result.organisation_id,
            "supply_listing_id": result.supply_listing_id,
            "demand_listing_id": result.demand_listing_id,
            "material_profile_id": result.material_profile_id,
            "material_concept_id": result.material_concept_id,
            "suitability_assessment_id": result.suitability_assessment_id,
            "assessment_version": result.assessment_version,
            "assessed_at": result.assessed_at,
            "eligibility_status": result.eligibility_status,
            "rank": result.rank,
            "ranking_score": result.ranking_score,
            "ranking_components": result.ranking_components,
            "positive_reasons": visible_reasons(
                result.positive_reasons, perspective=perspective
            ),
            "negative_reasons": visible_reasons(
                result.negative_reasons, perspective=perspective
            ),
            "missing_information": visible_reasons(
                result.missing_information, perspective=perspective
            ),
            "eligibility_checks": result.eligibility_checks,
            "suitability_summary": result.suitability_summary,
            "delivered_cost": result.delivered_cost,
            "distance_estimate": result.distance_estimate,
            "evidence_inspector": result.evidence_inspector,
            "material_profile_snapshot": result.material_profile_snapshot,
            "supply_listing_snapshot": result.supply_listing_snapshot,
            "demand_listing_snapshot": result.demand_listing_snapshot,
            "source_fingerprint": result.source_fingerprint,
            "generated_at": result.created_at,
            "invalidated_at": result.invalidated_at,
            "invalidation_reason": result.invalidation_reason,
            "current_decision": decisions[-1].decision if decisions else None,
            "decisions": decisions,
        }
        if perspective == MatchPerspective.SELLER.value:
            payload["suitability_summary"] = redact_suitability_summary_for_seller(
                payload["suitability_summary"]
            )
            payload["evidence_inspector"] = redact_evidence_inspector_for_seller(
                payload["evidence_inspector"]
            )
            # Do not expose buyer organisation identity or restricted checks.
            payload["eligibility_checks"] = [
                check
                for check in payload["eligibility_checks"]
                if check.get("code") != "APPLICATION_IDENTIFIED"
            ]
            payload["demand_listing_snapshot"] = {
                key: value
                for key, value in payload["demand_listing_snapshot"].items()
                if key
                not in {
                    "organisation_id",
                    "intended_application_id",
                    "delivery_location_id",
                }
            }
        return payload
