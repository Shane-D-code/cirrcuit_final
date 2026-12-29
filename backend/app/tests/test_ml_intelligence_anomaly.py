"""Tests for Phase 9B anomaly detection."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.core.exceptions import ValidationError
from app.modules.ml_intelligence.services.anomaly_detection_service import (
    AnomalyDetectionService,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService


class TestAnomalyDetection:
    """Tests for anomaly detection."""

    def test_robust_zscore_detects_obvious_outlier(
        self,
        db_session,
        organisation_id,
    ):
        """Robust Z-score detects an obvious outlier in a univariate series."""
        from app.models.material_concept import MaterialConcept
        from app.models.material_profile import MaterialProfile
        from app.models.material_property_observation import MaterialPropertyObservation
        from app.models.property_definition import PropertyDefinition

        # Use an existing material concept
        concept = db_session.scalars(select(MaterialConcept).limit(1)).first()
        if concept is None:
            concept = MaterialConcept(
                canonical_code="TEST-CONCEPT",
                preferred_name="Test Concept",
                ontology_version="1.0",
                lifecycle_status="ACTIVE",
            )
            db_session.add(concept)
            db_session.flush()

        # Use an existing property definition or create one
        prop_def = db_session.scalars(select(PropertyDefinition).limit(1)).first()
        if prop_def is None:
            prop_def = PropertyDefinition(
                property_code="TEST-PROP",
                preferred_name="Test Property",
                property_category="chemical",
                data_type="NUMERIC",
                canonical_unit="percentage",
                measurement_dimension="ratio",
                ontology_version="1.0",
            )
            db_session.add(prop_def)
            db_session.flush()

        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_type="TEST",
            profile_name="Test Profile",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        prop_def_id = prop_def.id

        # Add normal values around 100
        for i in range(20):
            obs = MaterialPropertyObservation(
                material_profile_id=profile.id,
                material_concept_id=concept.id,
                property_definition_id=prop_def_id,
                property_name="Test Property",
                canonical_property="test_property",
                raw_value="100",
                numeric_value=100.0 + (i % 3) - 1,
                normalised_value=100.0 + (i % 3) - 1,
                raw_unit="%",
                canonical_unit="%",
                measurement_method="LAB_METHOD",
                test_standard="IS 1234",
                observation_status="VERIFIED",
                observed_at=datetime.now(UTC),
                organisation_id=organisation_id,
            )
            db_session.add(obs)

        # Add an obvious outlier
        obs_outlier = MaterialPropertyObservation(
            material_profile_id=profile.id,
            material_concept_id=concept.id,
            property_definition_id=prop_def_id,
            property_name="Test Property",
            canonical_property="test_property",
            raw_value="500",
            numeric_value=500.0,
            normalised_value=500.0,
            raw_unit="%",
            canonical_unit="%",
            measurement_method="LAB_METHOD",
            test_standard="IS 1234",
            observation_status="VERIFIED",
            observed_at=datetime.now(UTC),
            organisation_id=organisation_id,
        )
        db_session.add(obs_outlier)
        db_session.commit()

        service = AnomalyDetectionService(db_session, DatasetService(db_session))
        result = service.detect_univariate_anomalies(
            organisation_id=organisation_id,
            property_name="Test Property",
            method="robust_zscore",
            threshold=3.0,
            material_profile_id=profile.id,
        )

        assert result["anomaly_count"] >= 1
        assert result["method"] == "robust_zscore"
        assert str(obs_outlier.id) in result["anomaly_observation_ids"]

    def test_isolation_forest_univariate(
        self,
        db_session,
        organisation_id,
    ):
        """Isolation Forest detects anomalies in univariate data."""
        from app.models.material_concept import MaterialConcept
        from app.models.material_profile import MaterialProfile
        from app.models.material_property_observation import MaterialPropertyObservation
        from app.models.property_definition import PropertyDefinition

        concept = db_session.scalars(select(MaterialConcept).limit(1)).first()
        if concept is None:
            concept = MaterialConcept(
                canonical_code="TEST-CONCEPT-IF",
                preferred_name="Test Concept IF",
                ontology_version="1.0",
                lifecycle_status="ACTIVE",
            )
            db_session.add(concept)
            db_session.flush()

        prop_def = db_session.scalars(select(PropertyDefinition).limit(1)).first()
        if prop_def is None:
            prop_def = PropertyDefinition(
                property_code="TEST-PROP-IF",
                preferred_name="Test Property IF",
                property_category="chemical",
                data_type="NUMERIC",
                canonical_unit="percentage",
                measurement_dimension="ratio",
                ontology_version="1.0",
            )
            db_session.add(prop_def)
            db_session.flush()

        profile = MaterialProfile(
            material_concept_id=concept.id,
            profile_type="TEST",
            profile_name="Test Profile IF",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        prop_def_id = prop_def.id

        for i in range(15):
            obs = MaterialPropertyObservation(
                material_profile_id=profile.id,
                material_concept_id=concept.id,
                property_definition_id=prop_def_id,
                property_name="IF Property",
                canonical_property="if_property",
                raw_value=str(50 + i),
                numeric_value=float(50 + i),
                normalised_value=float(50 + i),
                raw_unit="%",
                canonical_unit="%",
                observation_status="VERIFIED",
                observed_at=datetime.now(UTC),
                organisation_id=organisation_id,
            )
            db_session.add(obs)

        db_session.commit()

        service = AnomalyDetectionService(db_session, DatasetService(db_session))
        result = service.detect_univariate_anomalies(
            organisation_id=organisation_id,
            property_name="IF Property",
            method="isolation_forest",
            material_profile_id=profile.id,
        )

        assert result["method"] == "isolation_forest"
        assert "anomaly_count" in result
        assert "anomaly_scores" in result

    def test_insufficient_data_raises_error(
        self,
        db_session,
        organisation_id,
    ):
        """Anomaly detection with insufficient data raises ValidationError."""
        service = AnomalyDetectionService(db_session, DatasetService(db_session))
        with pytest.raises(ValidationError):
            service.detect_univariate_anomalies(
                organisation_id=organisation_id,
                property_name="Nonexistent Property",
                method="robust_zscore",
            )

    def test_invalid_method_raises_error(
        self,
        db_session,
        organisation_id,
    ):
        """Invalid anomaly detection method raises ValidationError."""
        service = AnomalyDetectionService(db_session, DatasetService(db_session))
        with pytest.raises(ValidationError):
            service.detect_univariate_anomalies(
                organisation_id=organisation_id,
                property_name="Test",
                method="invalid_method",
            )

    def test_grouped_anomaly_detection(
        self,
        db_session,
        organisation_id,
    ):
        """Grouped anomaly detection returns results per group."""
        service = AnomalyDetectionService(db_session, DatasetService(db_session))
        result = service.detect_anomalies_by_group(
            organisation_id=organisation_id,
            group_by="material_profile_id",
            method="robust_zscore",
        )
        assert "groups" in result
        assert "total_groups" in result
        assert "total_anomalies" in result
