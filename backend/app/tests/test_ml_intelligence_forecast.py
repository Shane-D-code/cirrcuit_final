"""Tests for Phase 9C supply and demand forecasting."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app.core.exceptions import ValidationError
from app.models.listing import (
    DemandListing,
    ListingStatus,
    PhysicalForm,
    PricingType,
    QuantityUnit,
    SupplyFrequency,
    SupplyListing,
)
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.modules.knowledge_graph.models.facility import Facility
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.forecasting_service import (
    ForecastingService,
)


class TestForecasting:
    """Tests for forecasting service."""

    def test_forecast_insufficient_data_raises(
        self,
        db_session,
        organisation_id,
    ):
        """Forecasting with insufficient data raises ValidationError."""
        ds = DatasetService(db_session)
        service = ForecastingService(db_session, ds)

        with pytest.raises(ValidationError):
            service.forecast_supply_demand(
                organisation_id=organisation_id,
                material_category="nonexistent_material",
                listing_type="supply",
                horizon_days=30,
            )

    def test_backtest_insufficient_data_raises(
        self,
        db_session,
        organisation_id,
    ):
        """Backtesting with insufficient data raises ValidationError."""
        ds = DatasetService(db_session)
        service = ForecastingService(db_session, ds)

        with pytest.raises(ValidationError):
            service.backtest_forecast(
                organisation_id=organisation_id,
                material_category="nonexistent_material",
            )

    def test_prepare_time_series_empty(
        self,
        db_session,
        organisation_id,
    ):
        """Preparing a time series with no listings returns empty DataFrame."""
        ds = DatasetService(db_session)
        service = ForecastingService(db_session, ds)

        ts = service.prepare_time_series(
            organisation_id=organisation_id,
            material_category="nonexistent_material",
            listing_type="supply",
        )
        assert ts.empty

    def test_forecast_with_supply_listings(
        self,
        db_session,
        organisation_id,
    ):
        """Forecasting works with supply listing data."""
        # Create a material concept
        concept = MaterialConcept(
            canonical_code="FLY-ASH-001",
            preferred_name="Fly Ash",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(concept)
        db_session.flush()

        # Create a facility (required by SupplyListing)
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

        # Create a material profile (required by SupplyListing)
        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_type="ORGANISATION",
            profile_name="Test Fly Ash Profile",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        # Create supply listings over several days
        base_date = datetime.now(UTC) - timedelta(days=20)
        for i in range(20):
            listing = SupplyListing(
                organisation_id=organisation_id,
                facility_id=facility.id,
                material_profile_id=profile.id,
                material_concept_id=concept.id,
                available_quantity=Decimal("100.0"),
                quantity_unit=QuantityUnit.TONNE,
                supply_frequency=SupplyFrequency.MONTHLY,
                physical_form=PhysicalForm.POWDER,
                pricing_type=PricingType.FIXED,
                availability_date=base_date.date(),
                location="Test Location",
                status=ListingStatus.PUBLISHED,
                created_at=base_date + timedelta(days=i),
            )
            db_session.add(listing)
        db_session.commit()

        ds = DatasetService(db_session)
        service = ForecastingService(db_session, ds)

        result = service.forecast_supply_demand(
            organisation_id=organisation_id,
            material_category="Fly Ash",
            listing_type="supply",
            horizon_days=30,
            model_type="naive",
        )

        assert result["listing_type"] == "supply"
        assert result["material_category"] == "Fly Ash"
        assert result["horizon_days"] == 30
        assert result["model_type"] == "naive"
        assert len(result["forecast_values"]) == 30
        assert len(result["forecast_dates"]) == 30
        assert "error_metrics" in result
        assert result["data_sufficient"] is False  # Only 20 days, need 30

    def test_forecast_with_demand_listings(
        self,
        db_session,
        organisation_id,
    ):
        """Forecasting works with demand listing data."""
        concept = MaterialConcept(
            canonical_code="CEMENT-001",
            preferred_name="Cement",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(concept)
        db_session.flush()

        base_date = datetime.now(UTC) - timedelta(days=15)
        for i in range(15):
            listing = DemandListing(
                organisation_id=organisation_id,
                material_concept_id=concept.id,
                required_quantity=Decimal("50.0"),
                quantity_unit=QuantityUnit.TONNE,
                delivery_location="Test Location",
                target_delivery_date=base_date.date(),
                delivery_frequency=SupplyFrequency.MONTHLY,
                status=ListingStatus.PUBLISHED,
                created_at=base_date + timedelta(days=i),
            )
            db_session.add(listing)
        db_session.commit()

        ds = DatasetService(db_session)
        service = ForecastingService(db_session, ds)

        result = service.forecast_supply_demand(
            organisation_id=organisation_id,
            material_category="Cement",
            listing_type="demand",
            horizon_days=30,
            model_type="linear_trend",
        )

        assert result["listing_type"] == "demand"
        assert result["model_type"] == "linear_trend"
        assert len(result["forecast_values"]) == 30

    def test_analyze_supply_demand_gap(
        self,
        db_session,
        organisation_id,
    ):
        """Supply-demand gap analysis works."""
        concept = MaterialConcept(
            canonical_code="GAP-TEST-001",
            preferred_name="Gap Test Material",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(concept)
        db_session.flush()

        # Create facility and profile (required by SupplyListing)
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

        # Create supply listing with high quantity
        supply = SupplyListing(
            organisation_id=organisation_id,
            facility_id=facility.id,
            material_profile_id=profile.id,
            material_concept_id=concept.id,
            available_quantity=Decimal("1000.0"),
            quantity_unit=QuantityUnit.TONNE,
            supply_frequency=SupplyFrequency.MONTHLY,
            physical_form=PhysicalForm.POWDER,
            pricing_type=PricingType.FIXED,
            availability_date=datetime.now(UTC).date(),
            location="Test Location",
            status=ListingStatus.PUBLISHED,
        )
        db_session.add(supply)

        # Create demand listing with lower quantity
        demand = DemandListing(
            organisation_id=organisation_id,
            material_concept_id=concept.id,
            required_quantity=Decimal("300.0"),
            quantity_unit=QuantityUnit.TONNE,
            delivery_location="Test Location",
            target_delivery_date=datetime.now(UTC).date(),
            delivery_frequency=SupplyFrequency.MONTHLY,
            status=ListingStatus.PUBLISHED,
        )
        db_session.add(demand)
        db_session.commit()

        ds = DatasetService(db_session)
        service = ForecastingService(db_session, ds)

        result = service.analyze_supply_demand_gap(
            organisation_id=organisation_id,
            material_category="Gap Test Material",
        )

        assert result["supply_quantity"] == 1000.0
        assert result["demand_quantity"] == 300.0
        assert result["balance"] == 700.0
        assert result["gap_type"] == "potential_surplus"
        assert result["is_observed"] is True
        assert result["is_predicted"] is False

    def test_mark_stale_forecasts(
        self,
        db_session,
        organisation_id,
    ):
        """Marking stale forecasts works."""
        from app.modules.ml_intelligence.models.forecast import ForecastRecord

        # Create an old forecast
        old_forecast = ForecastRecord(
            organisation_id=organisation_id,
            forecast_type="supply",
            material_category="Test",
            horizon_days=30,
            model_type="naive",
            forecast_start=datetime.now(UTC) - timedelta(days=2),
            forecast_end=datetime.now(UTC) + timedelta(days=28),
            forecast_values=[100.0] * 30,
            forecast_dates=[],
            confidence_interval_lower=[],
            confidence_interval_upper=[],
            status="current",
            generated_at=datetime.now(UTC) - timedelta(hours=48),
            expires_at=datetime.now(UTC) - timedelta(hours=24),
        )
        db_session.add(old_forecast)
        db_session.commit()

        ds = DatasetService(db_session)
        service = ForecastingService(db_session, ds)

        count = service.mark_stale_forecasts(
            organisation_id=organisation_id,
            max_age_hours=24,
        )

        assert count >= 1

        # Verify the forecast is now stale
        updated = db_session.get(ForecastRecord, old_forecast.id)
        assert updated.status == "stale"

    def test_list_and_get_forecast(
        self,
        db_session,
        organisation_id,
    ):
        """Listing and getting forecasts works."""
        from app.modules.ml_intelligence.models.forecast import ForecastRecord

        forecast = ForecastRecord(
            organisation_id=organisation_id,
            forecast_type="supply",
            material_category="Test Material",
            horizon_days=30,
            model_type="naive",
            forecast_start=datetime.now(UTC),
            forecast_end=datetime.now(UTC) + timedelta(days=30),
            forecast_values=[100.0] * 30,
            forecast_dates=[],
            confidence_interval_lower=[],
            confidence_interval_upper=[],
            status="current",
            generated_at=datetime.now(UTC),
        )
        db_session.add(forecast)
        db_session.commit()

        ds = DatasetService(db_session)
        service = ForecastingService(db_session, ds)

        # List forecasts
        forecasts = service.list_forecasts(
            organisation_id=organisation_id,
            limit=10,
            offset=0,
        )
        assert len(forecasts) >= 1

        # Get specific forecast
        retrieved = service.get_forecast(forecast.id, organisation_id)
        assert retrieved is not None
        assert retrieved.forecast_type == "supply"
        assert retrieved.material_category == "Test Material"

        # Get forecast status
        status_info = service.get_forecast_status(
            organisation_id=organisation_id,
            forecast_id=forecast.id,
        )
        assert status_info is not None
        assert "status" in status_info
        assert "is_stale" in status_info

    def test_forecast_tenant_isolation(
        self,
        db_session,
        organisation_id,
    ):
        """Forecasts are tenant-isolated."""
        from app.modules.ml_intelligence.models.forecast import ForecastRecord

        # Create a forecast for organisation_id
        forecast = ForecastRecord(
            organisation_id=organisation_id,
            forecast_type="supply",
            material_category="Tenant Test",
            horizon_days=30,
            model_type="naive",
            forecast_start=datetime.now(UTC),
            forecast_end=datetime.now(UTC) + timedelta(days=30),
            forecast_values=[100.0] * 30,
            forecast_dates=[],
            confidence_interval_lower=[],
            confidence_interval_upper=[],
            status="current",
            generated_at=datetime.now(UTC),
        )
        db_session.add(forecast)
        db_session.commit()

        # Try to access with a different organisation ID
        other_org_id = uuid4()
        ds = DatasetService(db_session)
        service = ForecastingService(db_session, ds)

        retrieved = service.get_forecast(forecast.id, other_org_id)
        assert retrieved is None  # Should not be visible to other org
