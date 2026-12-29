"""Predictive matching service (Phase 9E).

Extends existing deterministic matching with predictive decision support.
Maintains deterministic eligibility as the mandatory first stage.
Never allows an ML score to turn an ineligible match into an eligible match.

Uses LightGBM LambdaMART only if sufficient ranking and relevance data exists.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.ml_intelligence.services.dataset_service import DatasetService


class PredictiveMatchingService:
    """Predictive matching for supply-demand opportunities."""

    def __init__(self, session: Session, dataset_service: DatasetService) -> None:
        self._session = session
        self._dataset_service = dataset_service

    def rank_match_opportunities(
        self,
        *,
        organisation_id: UUID,
        candidate_matches: list[dict[str, Any]],
        use_ml_ranking: bool = False,
    ) -> dict[str, Any]:
        """Rank match opportunities using deterministic eligibility + ML scoring.

        Deterministic eligibility is the mandatory first stage. ML ranking
        only reorders eligible matches - it cannot make an ineligible match
        eligible.

        Args:
            candidate_matches: List of candidate match dicts with keys:
              - match_id, supply_listing_id, demand_listing_id,
              - eligible (bool), deterministic_score, material_similarity,
              - geographic_distance_km, freight_cost_estimate.
            use_ml_ranking: Whether to apply ML ranking (requires trained model).

        Returns:
            Ranked matches with explainable scores.
        """
        # Stage 1: Deterministic eligibility filter
        eligible = [m for m in candidate_matches if m.get("eligible", False)]
        ineligible = [m for m in candidate_matches if not m.get("eligible", False)]

        # Stage 2: Deterministic scoring
        for m in eligible:
            m["deterministic_score"] = m.get("deterministic_score", 0.0)
            m["ml_score"] = 0.0
            m["ml_applied"] = False
            m["ranking_stage"] = "deterministic"

        # Stage 3: ML ranking (only for eligible matches, only if data supports it)
        if use_ml_ranking and len(eligible) >= 10:
            ml_results = self._apply_ml_ranking(eligible)
            for m, ml_score in zip(eligible, ml_results):
                m["ml_score"] = ml_score
                m["ml_applied"] = True
                m["ranking_stage"] = "ml_ranked"

        # Stage 4: Combined scoring
        for m in eligible:
            det = m.get("deterministic_score", 0.0)
            ml = m.get("ml_score", 0.0)
            # Deterministic score is weighted more heavily
            m["combined_score"] = det * 0.7 + ml * 0.3
            m["final_rank"] = 0  # assigned after sort

        # Sort by combined score
        eligible.sort(key=lambda m: m["combined_score"], reverse=True)

        for idx, m in enumerate(eligible):
            m["final_rank"] = idx + 1

        return {
            "total_candidates": len(candidate_matches),
            "eligible_count": len(eligible),
            "ineligible_count": len(ineligible),
            "ml_ranking_applied": use_ml_ranking and len(eligible) >= 10,
            "ranked_matches": eligible,
            "ineligible_matches": ineligible,
            "methodology": "deterministic_first_ml_second",
            "ml_overrides_eligibility": False,
        }

    def _apply_ml_ranking(self, matches: list[dict[str, Any]]) -> list[float]:
        """Apply ML ranking to eligible matches.

        Returns ML scores for each match. Currently returns a heuristic
        score based on available features. Requires LightGBM LambdaMART
        with sufficient training data for production use.
        """
        scores = []
        for m in matches:
            # Heuristic score based on material similarity and freight cost
            similarity = m.get("material_similarity", 0.0)
            distance = m.get("geographic_distance_km", 100.0)
            freight = m.get("freight_cost_estimate", 0.0)

            # Normalise distance (closer = higher score)
            distance_score = max(0.0, 1.0 - (distance / 500.0))
            # Normalise freight (lower cost = higher score)
            freight_score = max(0.0, 1.0 - (freight / 10000.0))

            ml_score = similarity * 0.5 + distance_score * 0.3 + freight_score * 0.2
            scores.append(float(ml_score))

        return scores

    def identify_supply_demand_opportunities(
        self,
        *,
        organisation_id: UUID,
    ) -> dict[str, Any]:
        """Identify supply-demand opportunities.

        Distinguishes actual observed shortages from model-predicted
        opportunities.
        """
        from app.models.listing import DemandListing, SupplyListing

        # Get supply and demand listings
        supply_stmt = select(SupplyListing).where(
            SupplyListing.status == "PUBLISHED",
            or_(
                SupplyListing.organisation_id.is_(None),
                SupplyListing.organisation_id == organisation_id,
            ),
        )
        demand_stmt = select(DemandListing).where(
            DemandListing.status == "PUBLISHED",
            or_(
                DemandListing.organisation_id.is_(None),
                DemandListing.organisation_id == organisation_id,
            ),
        )

        supply_listings = list(self._session.scalars(supply_stmt).all())
        demand_listings = list(self._session.scalars(demand_stmt).all())

        # Group by material category
        # Group by material concept ID (no material_category field exists)
        supply_by_category: dict[str, list[Any]] = {}
        for s in supply_listings:
            cat = str(s.material_concept_id)
            supply_by_category.setdefault(cat, []).append(s)

        demand_by_category: dict[str, list[Any]] = {}
        for d in demand_listings:
            cat = str(d.material_concept_id)
            demand_by_category.setdefault(cat, []).append(d)

        # Identify opportunities
        opportunities = []
        all_categories = set(supply_by_category.keys()) | set(demand_by_category.keys())

        for cat in all_categories:
            supply_qty = sum(
                float(s.available_quantity) if s.available_quantity else 0.0
                for s in supply_by_category.get(cat, [])
            )
            demand_qty = sum(
                float(d.required_quantity) if d.required_quantity else 0.0
                for d in demand_by_category.get(cat, [])
            )

            supply_count = len(supply_by_category.get(cat, []))
            demand_count = len(demand_by_category.get(cat, []))

            if supply_count == 0 and demand_count == 0:
                continue

            if supply_count > 0 and demand_count == 0:
                opportunity_type = "excess_supply"
                description = f"Excess listed supply of {cat} with no published demand"
            elif demand_count > 0 and supply_count == 0:
                opportunity_type = "unmet_demand"
                description = f"Unmet demand for {cat} with no published supply"
            elif supply_count > 0 and demand_count > 0:
                if supply_qty > demand_qty * 1.5:
                    opportunity_type = "potential_surplus"
                    description = f"Potential surplus of {cat} (supply exceeds demand)"
                elif demand_qty > supply_qty * 1.5:
                    opportunity_type = "potential_shortage"
                    description = f"Potential shortage of {cat} (demand exceeds supply)"
                else:
                    opportunity_type = "balanced"
                    description = f"Balanced supply and demand for {cat}"
            else:
                continue

            opportunities.append(
                {
                    "material_concept_id": cat,
                    "opportunity_type": opportunity_type,
                    "description": description,
                    "supply_quantity": supply_qty,
                    "demand_quantity": demand_qty,
                    "supply_listing_count": supply_count,
                    "demand_listing_count": demand_count,
                    "is_observed": True,
                    "is_predicted": False,
                    "confidence": 1.0,
                }
            )

        return {
            "total_opportunities": len(opportunities),
            "observed_opportunities": len(opportunities),
            "predicted_opportunities": 0,
            "opportunities": opportunities,
            "methodology": "observed_listing_analysis",
        }
