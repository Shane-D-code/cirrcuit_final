"""Tests for Phase 9E predictive matching."""

from __future__ import annotations

from uuid import uuid4

from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.predictive_matching_service import (
    PredictiveMatchingService,
)


class TestPredictiveMatching:
    """Tests for predictive matching."""

    def test_rank_match_opportunities_deterministic_first(
        self,
        db_session,
        organisation_id,
    ):
        """Ranking matches preserves deterministic eligibility."""
        ds = DatasetService(db_session)
        service = PredictiveMatchingService(db_session, ds)

        candidates = [
            {
                "match_id": str(uuid4()),
                "supply_listing_id": str(uuid4()),
                "demand_listing_id": str(uuid4()),
                "eligible": True,
                "deterministic_score": 0.8,
                "material_similarity": 0.9,
                "geographic_distance_km": 50.0,
                "freight_cost_estimate": 1000.0,
            },
            {
                "match_id": str(uuid4()),
                "supply_listing_id": str(uuid4()),
                "demand_listing_id": str(uuid4()),
                "eligible": False,
                "deterministic_score": 0.9,
                "material_similarity": 0.95,
                "geographic_distance_km": 10.0,
                "freight_cost_estimate": 100.0,
            },
        ]

        result = service.rank_match_opportunities(
            organisation_id=organisation_id,
            candidate_matches=candidates,
            use_ml_ranking=False,
        )

        assert result["total_candidates"] == 2
        assert result["eligible_count"] == 1
        assert result["ineligible_count"] == 1
        assert result["ml_overrides_eligibility"] is False
        assert len(result["ranked_matches"]) == 1
        assert len(result["ineligible_matches"]) == 1
        # The ineligible match must not appear in ranked matches
        assert result["ranked_matches"][0]["eligible"] is True

    def test_ml_ranking_only_for_eligible(
        self,
        db_session,
        organisation_id,
    ):
        """ML ranking is only applied to eligible matches."""
        ds = DatasetService(db_session)
        service = PredictiveMatchingService(db_session, ds)

        candidates = [
            {
                "match_id": str(uuid4()),
                "eligible": True,
                "deterministic_score": 0.7,
                "material_similarity": 0.8,
                "geographic_distance_km": 100.0,
                "freight_cost_estimate": 500.0,
            }
            for _ in range(15)  # Enough for ML ranking threshold
        ]

        result = service.rank_match_opportunities(
            organisation_id=organisation_id,
            candidate_matches=candidates,
            use_ml_ranking=True,
        )

        # With 15 eligible matches, ML ranking should be applied
        assert result["ml_ranking_applied"] is True
        for m in result["ranked_matches"]:
            assert m["ml_applied"] is True
            assert "combined_score" in m

    def test_identify_supply_demand_opportunities(
        self,
        db_session,
        organisation_id,
    ):
        """Identifying supply-demand opportunities returns structured results."""
        ds = DatasetService(db_session)
        service = PredictiveMatchingService(db_session, ds)

        result = service.identify_supply_demand_opportunities(
            organisation_id=organisation_id,
        )

        assert "total_opportunities" in result
        assert "observed_opportunities" in result
        assert "predicted_opportunities" in result
        assert "opportunities" in result
        assert result["methodology"] == "observed_listing_analysis"
