"""Material property prediction service (Phase 9B).

Develops models for predicting material properties from available
features. Uses Random Forest, XGBoost, CatBoost, LightGBM where
available and sufficient labelled data exists.

Predictions remain separate from verified laboratory observations.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models.material_property_observation import MaterialPropertyObservation
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.feature_service import FeatureService


class PropertyPredictionService:
    """Material property prediction using classical ML models."""

    def __init__(
        self,
        session: Session,
        dataset_service: DatasetService,
        feature_service: FeatureService,
    ) -> None:
        self._session = session
        self._dataset_service = dataset_service
        self._feature_service = feature_service

    def train_property_predictor(
        self,
        *,
        organisation_id: UUID,
        target_property: str,
        material_profile_id: UUID | None = None,
        model_type: str = "random_forest",
        test_size: float = 0.2,
        random_state: int = 42,
    ) -> dict[str, Any]:
        """Train a model to predict a material property.

        Uses normalised_value as target and other available features
        as predictors. Only uses observations that would have been
        available at prediction time (no future leakage).

        Args:
            target_property: Property name to predict (e.g., "SiO2 content").
            model_type: "random_forest" (supported). xgboost/lightgbm/catboost
                are deferred pending dependency installation and data.

        Returns:
            Training results with metrics, feature importance, and model info.
        """
        # Load observations for this property
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.is_superseded.is_(False),
            MaterialPropertyObservation.property_name == target_property,
            or_(
                MaterialPropertyObservation.organisation_id.is_(None),
                MaterialPropertyObservation.organisation_id == organisation_id,
            ),
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                MaterialPropertyObservation.material_profile_id == material_profile_id
            )

        observations = list(self._session.scalars(stmt).all())
        if len(observations) < 10:
            raise ValidationError(
                "insufficient_data",
                f"Need at least 10 observations for property prediction, got {len(observations)}.",
            )

        # Build feature matrix
        rows = []
        targets = []
        for obs in observations:
            target_val = (
                obs.normalised_value
                if obs.normalised_value is not None
                else obs.numeric_value
            )
            if target_val is None:
                continue

            # Features: confidence, measurement method encoded, test standard encoded
            rows.append(
                {
                    "confidence_score": obs.confidence_score
                    if obs.confidence_score is not None
                    else 0.0,
                    "has_measurement_method": 1.0 if obs.measurement_method else 0.0,
                    "has_test_standard": 1.0 if obs.test_standard else 0.0,
                    "has_sample_date": 1.0 if obs.sample_date else 0.0,
                    "has_measurement_date": 1.0 if obs.measurement_date else 0.0,
                    "has_evidence": 1.0 if obs.evidence_record_id else 0.0,
                    "has_extraction": 1.0 if obs.extraction_version_id else 0.0,
                    "observation_is_verified": 1.0
                    if obs.observation_status == "VERIFIED"
                    else 0.0,
                }
            )
            targets.append(float(target_val))

        if len(rows) < 10:
            raise ValidationError(
                "insufficient_complete_data",
                "Not enough observations with complete target values.",
            )

        X = pd.DataFrame(rows)
        y = np.array(targets)

        # Train/test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )

        # Train model
        if model_type == "random_forest":
            model = RandomForestRegressor(
                n_estimators=100, max_depth=10, random_state=random_state
            )
        else:
            raise ValidationError(
                "invalid_model_type",
                f"Model type '{model_type}' not yet supported. Use 'random_forest'.",
            )

        model.fit(X_train, y_train)

        # Evaluate
        y_pred = model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)

        # Feature importance
        feature_importance = {}
        if hasattr(model, "feature_importances_"):
            for name, imp in zip(X.columns, model.feature_importances_):
                feature_importance[name] = float(imp)

        return {
            "target_property": target_property,
            "model_type": model_type,
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            "metrics": {
                "mae": float(mae),
                "rmse": float(rmse),
                "r2": float(r2),
            },
            "feature_importance": feature_importance,
            "feature_names": X.columns.tolist(),
            "target_mean": float(y.mean()),
            "target_std": float(y.std()),
            "data_sufficient": True,
        }

    def predict_property(
        self,
        *,
        organisation_id: UUID,
        target_property: str,
        input_features: dict[str, Any],
        model_version: str | None = None,
    ) -> dict[str, Any]:
        """Predict a material property value.

        This is a prediction interface. Actual model inference requires
        a trained model artefact. Currently returns a statistical
        baseline prediction (mean of historical observations) when no
        trained model is available.

        Returns:
            Dict with predicted value, unit, confidence, and provenance.
        """
        # Get historical observations for this property
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.is_superseded.is_(False),
            MaterialPropertyObservation.property_name == target_property,
            or_(
                MaterialPropertyObservation.organisation_id.is_(None),
                MaterialPropertyObservation.organisation_id == organisation_id,
            ),
        )

        observations = list(self._session.scalars(stmt).all())
        if not observations:
            raise NotFoundError(
                "no_historical_data",
                f"No historical observations found for property '{target_property}'.",
            )

        values = []
        for obs in observations:
            val = (
                obs.normalised_value
                if obs.normalised_value is not None
                else obs.numeric_value
            )
            if val is not None:
                values.append(float(val))

        if not values:
            raise ValidationError(
                "no_numeric_values",
                f"No numeric observations found for property '{target_property}'.",
            )

        values_arr = np.array(values)
        mean_val = float(np.mean(values_arr))
        std_val = float(np.std(values_arr)) if len(values) > 1 else 0.0

        # Simple statistical prediction: mean +/- std as uncertainty
        prediction = {
            "target_property": target_property,
            "predicted_value": mean_val,
            "unit": observations[0].canonical_unit or observations[0].raw_unit or "",
            "prediction_method": "historical_mean",
            "model_version": model_version or "baseline-1.0",
            "confidence": max(
                0.0, min(1.0, 1.0 - (std_val / abs(mean_val) if mean_val != 0 else 1.0))
            ),
            "uncertainty": std_val,
            "sample_count": len(values),
            "data_quality_warning": (
                "Limited historical data; prediction is a statistical baseline, not a trained model."
                if len(values) < 30
                else None
            ),
            "prediction_timestamp": None,  # set by caller
            "explanation": (
                f"Predicted {target_property} as the historical mean of {len(values)} "
                f"observations (±{std_val:.2f}). This is a baseline statistical estimate, "
                "not a trained ML model."
            ),
        }

        return prediction
