"""Tests for Phase 9B property prediction and classification."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.core.exceptions import NotFoundError, ValidationError
from app.modules.ml_intelligence.services.classification_service import (
    ClassificationService,
    MaterialClassifier,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.property_prediction_service import (
    PropertyPredictionService,
)


class TestPropertyPrediction:
    """Tests for property prediction."""

    def test_predict_property_with_no_data_raises(
        self,
        db_session,
        organisation_id,
    ):
        """Predicting a property with no historical data raises NotFoundError."""
        ds = DatasetService(db_session)
        fs = None  # Will be created by service
        from app.modules.ml_intelligence.services.feature_service import FeatureService

        fs = FeatureService(db_session, ds)
        service = PropertyPredictionService(db_session, ds, fs)

        with pytest.raises(NotFoundError):
            service.predict_property(
                organisation_id=organisation_id,
                target_property="Nonexistent Property",
                input_features={},
            )

    def test_predict_property_returns_statistical_baseline(
        self,
        db_session,
        organisation_id,
    ):
        """Predicting a property with data returns a statistical baseline."""
        from app.models.material_concept import MaterialConcept
        from app.models.material_profile import MaterialProfile
        from app.models.material_property_observation import MaterialPropertyObservation
        from app.models.property_definition import PropertyDefinition

        concept = db_session.scalars(select(MaterialConcept).limit(1)).first()
        if concept is None:
            concept = MaterialConcept(
                canonical_code="TEST-CONCEPT-PP",
                preferred_name="Test Concept PP",
                ontology_version="1.0",
                lifecycle_status="ACTIVE",
            )
            db_session.add(concept)
            db_session.flush()

        prop_def = db_session.scalars(select(PropertyDefinition).limit(1)).first()
        if prop_def is None:
            prop_def = PropertyDefinition(
                property_code="TEST-PROP-PP",
                preferred_name="Test Property PP",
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
            profile_name="Test Profile PP",
            profile_status="ACTIVE",
            organisation_id=organisation_id,
        )
        db_session.add(profile)
        db_session.flush()

        for i in range(10):
            obs = MaterialPropertyObservation(
                material_profile_id=profile.id,
                material_concept_id=concept.id,
                property_definition_id=prop_def.id,
                property_name="Test Property",
                canonical_property="test_property",
                raw_value=str(30 + i),
                numeric_value=float(30 + i),
                normalised_value=float(30 + i),
                raw_unit="%",
                canonical_unit="%",
                observation_status="VERIFIED",
                observed_at=datetime.now(UTC),
                organisation_id=organisation_id,
            )
            db_session.add(obs)
        db_session.commit()

        ds = DatasetService(db_session)
        from app.modules.ml_intelligence.services.feature_service import FeatureService

        fs = FeatureService(db_session, ds)
        service = PropertyPredictionService(db_session, ds, fs)

        result = service.predict_property(
            organisation_id=organisation_id,
            target_property="Test Property",
            input_features={},
        )

        assert result["target_property"] == "Test Property"
        assert result["predicted_value"] is not None
        assert result["sample_count"] == 10
        assert result["prediction_method"] == "historical_mean"
        assert result["data_quality_warning"] is not None  # Limited data (< 30)

    def test_train_requires_minimum_data(
        self,
        db_session,
        organisation_id,
    ):
        """Training with insufficient data raises ValidationError."""
        ds = DatasetService(db_session)
        from app.modules.ml_intelligence.services.feature_service import FeatureService

        fs = FeatureService(db_session, ds)
        service = PropertyPredictionService(db_session, ds, fs)

        with pytest.raises(ValidationError):
            service.train_property_predictor(
                organisation_id=organisation_id,
                target_property="Nonexistent Property",
            )


class TestClassification:
    """Tests for material classification."""

    def test_classify_by_rules(
        self,
        db_session,
        organisation_id,
    ):
        """Rule-based classification returns classifications."""
        ds = DatasetService(db_session)
        service = ClassificationService(db_session, ds)
        result = service.classify_by_rules(organisation_id=organisation_id)
        assert "method" in result
        assert result["method"] == "rule_based"
        assert "classifications" in result

    def test_classify_material_unknown(
        self,
        db_session,
        organisation_id,
    ):
        """Classifying an unknown material returns unclassified."""
        classifier = MaterialClassifier(db_session)
        result = classifier.classify_material(
            organisation_id=organisation_id,
            material_name="Nonexistent Material XYZ",
        )
        assert result["classification"] == "unclassified"
        assert result["confidence"] == 0.0

    def test_evaluate_transformer_deferred_without_data(
        self,
        db_session,
        organisation_id,
    ):
        """Transformer classification evaluation reports deferred without labelled data."""
        ds = DatasetService(db_session)
        service = ClassificationService(db_session, ds)
        result = service.evaluate_transformer_classification(
            organisation_id=organisation_id,
            model_name="distilbert",
        )
        assert "deferred" in result
        assert result["deferred"] is True  # No labelled data in test DB
        assert "labelled_examples" in result
