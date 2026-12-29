"""Tests for Phase 9E predictive exchange intelligence."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from app.models.listing import ListingStatus, QuantityUnit, SupplyListing
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.modules.knowledge_graph.models.facility import Facility
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.predictive_exchange_service import (
    PredictiveExchangeService,
)


class TestPredictiveExchange:
    """Tests for predictive exchange intelligence."""

    def test_rank_match_opportunities_deterministic_first(
        self,
        db_session,
        organisation_id,
    ):
        """Ranking matches preserves deterministic eligibility."""
        ds = DatasetService(db_session)
        service = PredictiveExchangeService(db_session, ds)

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
        assert result["ranked_matches"][0]["eligible"] is True

    def test_rank_match_opportunities_ml_ranking(
        self,
        db_session,
        organisation_id,
    ):
        """ML ranking applied only to eligible matches when enough data."""
        ds = DatasetService(db_session)
        service = PredictiveExchangeService(db_session, ds)

        candidates = [
            {
                "match_id": str(uuid4()),
                "eligible": True,
                "deterministic_score": 0.7,
                "material_similarity": 0.8,
                "geographic_distance_km": 100.0,
                "freight_cost_estimate": 500.0,
            }
            for _ in range(15)
        ]

        result = service.rank_match_opportunities(
            organisation_id=organisation_id,
            candidate_matches=candidates,
            use_ml_ranking=True,
        )

        assert result["ml_ranking_applied"] is True
        for m in result["ranked_matches"]:
            assert m["ml_applied"] is True
            assert "combined_score" in m

    def test_predict_listing_conversion(
        self,
        db_session,
        organisation_id,
    ):
        """Listing conversion prediction works with baseline."""
        # Create listing dependencies
        concept = MaterialConcept(
            canonical_code="CONV-TEST",
            preferred_name="Conversion Test Material",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(concept)
        db_session.flush()

        facility = Facility(
            organisation_id=organisation_id,
            name="Test Facility",
            address="Test Address",
            city="Test City",
            state="Test State",
            country="India",
            facility_type="MANUFACTURING",
            status="ACTIVE",
            verification_status="VERIFIED",
            data_source="USER_ENTERED",
        )
        db_session.add(facility)
        db_session.flush()

        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_type="ORGANISATION",
            profile_name="Test Profile",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        listing = SupplyListing(
            organisation_id=organisation_id,
            facility_id=facility.id,
            material_profile_id=profile.id,
            material_concept_id=concept.id,
            available_quantity=Decimal("100.0"),
            quantity_unit=QuantityUnit.TONNE,
            supply_frequency="MONTHLY",
            physical_form="POWDER",
            pricing_type="FIXED",
            availability_date=datetime.now(UTC).date(),
            location="Test Location",
            status=ListingStatus.PUBLISHED,
        )
        db_session.add(listing)
        db_session.commit()

        ds = DatasetService(db_session)
        service = PredictiveExchangeService(db_session, ds)

        result = service.predict_listing_conversion(
            organisation_id=organisation_id,
            listing_id=listing.id,
            listing_type="supply",
            target_stage="quote_accepted",
        )

        assert result["listing_type"] == "supply"
        assert result["target_stage"] == "quote_accepted"
        assert "conversion_probability" in result
        assert result["data_sufficient"] is False  # Insufficient data

    def test_assess_fulfilment_risk(
        self,
        db_session,
        organisation_id,
    ):
        """Fulfilment risk assessment works."""
        ds = DatasetService(db_session)
        service = PredictiveExchangeService(db_session, ds)

        # Test that missing both order_id and shipment_id raises error
        from app.core.exceptions import ValidationError

        with pytest.raises(ValidationError):
            service.assess_fulfilment_risk(
                organisation_id=organisation_id,
                order_id=None,
                shipment_id=None,
                risk_type="late_delivery",
            )

    def test_estimate_delivered_cost(
        self,
        db_session,
        organisation_id,
    ):
        """Delivered cost estimation works."""
        ds = DatasetService(db_session)
        service = PredictiveExchangeService(db_session, ds)

        result = service.estimate_delivered_cost(
            organisation_id=organisation_id,
            origin_location="Mumbai, India",
            destination_location="Delhi, India",
            quantity_tonnes=50.0,
        )

        assert result["origin_location"] == "Mumbai, India"
        assert result["destination_location"] == "Delhi, India"
        assert result["quantity_tonnes"] == 50.0
        assert "estimated_total_cost" in result
        assert result["data_sufficient"] is False

    def test_identify_exchange_opportunities(
        self,
        db_session,
        organisation_id,
    ):
        """Exchange opportunity identification works."""
        ds = DatasetService(db_session)
        service = PredictiveExchangeService(db_session, ds)

        result = service.identify_exchange_opportunities(
            organisation_id=organisation_id,
            material_category="Fly Ash",
            geographic_scope="Maharashtra",
        )

        assert "material_category" in result
        assert "gap_analysis" in result
        assert "opportunities" in result
        assert "methodology" in result
        assert (
            result["methodology"]
            == "deterministic_gap_analysis_with_predictive_scoring"
        )
        assert result["ai_overrides_eligibility"] is False

    def test_create_and_list_alerts(
        self,
        db_session,
        organisation_id,
    ):
        """Creating and listing alerts works."""
        ds = DatasetService(db_session)
        service = PredictiveExchangeService(db_session, ds)

        alert = service.create_alert(
            organisation_id=organisation_id,
            alert_type="high_potential_match",
            severity="high",
            title="High-potential matching opportunity",
            description="A strong match was identified for fly ash supply.",
            explanation="Deterministic score 0.85, predictive score 0.72.",
            data_sufficient=True,
        )

        assert alert is not None
        assert alert.alert_type == "high_potential_match"
        assert alert.severity == "high"
        assert alert.alert_status == "pending"

        # List alerts
        alerts = service.list_alerts(organisation_id=organisation_id)
        assert len(alerts) >= 1

    def test_list_and_get_opportunity(
        self,
        db_session,
        organisation_id,
    ):
        """Listing and getting exchange opportunities works."""
        from app.modules.ml_intelligence.models.predictive_exchange import (
            ExchangeOpportunity,
        )

        opportunity = ExchangeOpportunity(
            organisation_id=organisation_id,
            opportunity_type="potential_buyer",
            title="Test Opportunity",
            description="A test opportunity",
            explanation="Deterministic and predictive analysis",
            deterministic_score=0.8,
            predictive_score=0.6,
            combined_score=0.74,
            confidence_score=0.7,
            geographic_scope="Maharashtra",
            estimated_quantity=100.0,
            quantity_unit="tonnes",
            opportunity_status="identified",
        )
        db_session.add(opportunity)
        db_session.commit()

        ds = DatasetService(db_session)
        service = PredictiveExchangeService(db_session, ds)

        # List opportunities
        opportunities = service.list_opportunities(
            organisation_id=organisation_id,
            limit=10,
            offset=0,
        )
        assert len(opportunities) >= 1

        # Get specific opportunity
        retrieved = service.get_opportunity(opportunity.id, organisation_id)
        assert retrieved is not None
        assert retrieved.title == "Test Opportunity"

    def test_opportunity_tenant_isolation(
        self,
        db_session,
        organisation_id,
    ):
        """Opportunities are tenant-isolated."""
        from app.modules.ml_intelligence.models.predictive_exchange import (
            ExchangeOpportunity,
        )

        opportunity = ExchangeOpportunity(
            organisation_id=organisation_id,
            opportunity_type="potential_buyer",
            title="Tenant Test",
            opportunity_status="identified",
        )
        db_session.add(opportunity)
        db_session.commit()

        # Try to access with a different organisation ID
        other_org_id = uuid4()
        ds = DatasetService(db_session)
        service = PredictiveExchangeService(db_session, ds)

        retrieved = service.get_opportunity(opportunity.id, other_org_id)
        assert retrieved is None
