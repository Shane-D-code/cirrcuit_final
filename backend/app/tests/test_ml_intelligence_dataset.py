"""Tests for Phase 9A ML intelligence dataset and feature engineering."""

from __future__ import annotations

from uuid import uuid4

import pytest

from app.core.exceptions import ValidationError
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.feature_service import FeatureService


class TestDatasetService:
    """Tests for DatasetService."""

    def test_extract_dataset_requires_observations(
        self,
        db_session,
        organisation_id,
    ):
        """Extracting a dataset with no matching observations raises ValidationError."""
        service = DatasetService(db_session)
        with pytest.raises(ValidationError):
            service.extract_observation_dataset(
                current_user_org_id=organisation_id,
                dataset_name="test_dataset",
                version="1.0",
                material_profile_id=uuid4(),
            )

    def test_register_model_valid_types(
        self,
        db_session,
        organisation_id,
    ):
        """Registering a model with valid Phase 9 types succeeds."""
        service = DatasetService(db_session)
        valid_types = [
            "anomaly_detector",
            "regressor",
            "forecaster",
            "ranker",
            "classifier",
        ]
        for model_type in valid_types:
            model = service.register_model(
                current_user_org_id=organisation_id,
                model_name=f"test_{model_type}",
                model_version="1.0",
                model_type=model_type,
            )
            assert model.model_type == model_type
            assert model.model_name == f"test_{model_type}"

    def test_register_model_invalid_type(
        self,
        db_session,
        organisation_id,
    ):
        """Registering a model with invalid type raises ValidationError."""
        service = DatasetService(db_session)
        with pytest.raises(ValidationError):
            service.register_model(
                current_user_org_id=organisation_id,
                model_name="test_bad",
                model_version="1.0",
                model_type="invalid_type",
            )

    def test_record_and_list_predictions(
        self,
        db_session,
        organisation_id,
    ):
        """Recording and listing predictions preserves provenance."""
        service = DatasetService(db_session)
        record = service.record_prediction(
            organisation_id=organisation_id,
            prediction_type="anomaly_detection",
            input_references={"observation_id": str(uuid4())},
            prediction_output={"is_anomaly": True, "score": 0.95},
            confidence=0.95,
            explanation="Test anomaly detection",
        )
        assert record.id is not None
        assert record.prediction_type == "anomaly_detection"
        assert record.confidence == 0.95

        records = service.list_predictions(
            organisation_id=organisation_id,
            prediction_type="anomaly_detection",
        )
        assert len(records) >= 1

    def test_add_human_feedback(
        self,
        db_session,
        organisation_id,
        register_organisation,
        login,
    ):
        """Adding human feedback to a prediction record works."""

        org_resp = register_organisation(
            email="feedback@example.com",
            full_name="Feedback Tester",
        )
        login(org_resp["user"]["email"])
        user_id = org_resp["user"]["id"]
        from app.db.tenant import set_tenant_context

        set_tenant_context(db_session, organisation_id)

        service = DatasetService(db_session)
        record = service.record_prediction(
            organisation_id=organisation_id,
            prediction_type="test",
            input_references={},
            prediction_output={},
        )

        updated = service.add_human_feedback(
            record_id=record.id,
            organisation_id=organisation_id,
            feedback={"label": "correct"},
            user_id=user_id,
        )
        assert updated is not None
        assert updated.human_feedback == {"label": "correct"}


class TestFeatureService:
    """Tests for FeatureService."""

    def test_extract_material_features_returns_dataframe(
        self,
        db_session,
        organisation_id,
    ):
        """Feature extraction returns a DataFrame (possibly empty)."""
        ds = DatasetService(db_session)
        fs = FeatureService(db_session, ds)
        df = fs.extract_material_features(organisation_id=organisation_id)
        assert isinstance(df, __import__("pandas").DataFrame)

    def test_validate_features_empty(
        self,
        db_session,
        organisation_id,
    ):
        """Validating an empty DataFrame returns a report with issues."""
        import pandas as pd

        ds = DatasetService(db_session)
        fs = FeatureService(db_session, ds)
        report = fs.validate_features(pd.DataFrame())
        assert report["row_count"] == 0
        assert "empty_dataframe" in report["issues"]

    def test_build_feature_matrix(
        self,
        db_session,
        organisation_id,
    ):
        """Building a feature matrix returns a dict of DataFrames."""
        ds = DatasetService(db_session)
        fs = FeatureService(db_session, ds)
        result = fs.build_feature_matrix(
            organisation_id=organisation_id,
            include_material=True,
            include_industrial=True,
            include_supply_demand=True,
            include_logistics=True,
        )
        assert isinstance(result, dict)
        for key in (
            "material_features",
            "industrial_context",
            "supply_demand",
            "logistics",
        ):
            assert key in result
            assert isinstance(result[key], __import__("pandas").DataFrame)
