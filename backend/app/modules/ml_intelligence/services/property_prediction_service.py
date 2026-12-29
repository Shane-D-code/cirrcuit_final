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
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models.material_property_observation import MaterialPropertyObservation
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.feature_service import FeatureService
from app.modules.ml_intelligence.services.property_model_store import (
    predict_with_approved_model,
    save_property_model,
)
from app.modules.ml_intelligence.services.property_validation import evaluate_grouped_model

MIN_TRAINING_SAMPLES = 10
MIN_FEATURE_COVERAGE = 0.3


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
        source_paper_by_profile: dict[str, str] | None = None,
        global_reference_model: bool = False,
    ) -> dict[str, Any]:
        """Train a regressor for one property from the sample's other measurements.

        Features are other verified numeric properties measured on the same
        sample. Repeated holdouts keep source-paper groups intact when supplied,
        otherwise material profiles remain intact. Registration requires the
        model to beat the training-mean baseline on every split and have
        positive average R².
        """
        if model_type != "random_forest":
            raise ValidationError(
                "invalid_model_type",
                f"Model type '{model_type}' not yet supported. Use 'random_forest'.",
            )

        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.is_superseded.is_(False),
            MaterialPropertyObservation.observation_status == "VERIFIED",
            or_(
                MaterialPropertyObservation.organisation_id.is_(None),
                MaterialPropertyObservation.organisation_id == organisation_id,
            ),
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                MaterialPropertyObservation.material_profile_id == material_profile_id
            )

        samples: dict[tuple[str, str], dict[str, list[float]]] = {}
        unit = ""
        for obs in self._session.scalars(stmt):
            value = (
                obs.normalised_value
                if obs.normalised_value is not None
                else obs.numeric_value
            )
            if value is None:
                continue
            if target_property in (obs.property_name, obs.canonical_property):
                name = target_property
                unit = obs.canonical_unit or obs.raw_unit or unit
            else:
                name = obs.canonical_property or obs.property_name
            key = (str(obs.material_profile_id), obs.sample_identifier or "")
            samples.setdefault(key, {}).setdefault(name, []).append(float(value))

        rows = {
            key: {name: float(np.mean(v)) for name, v in props.items()}
            for key, props in samples.items()
            if target_property in props
        }
        if len(rows) < MIN_TRAINING_SAMPLES:
            raise ValidationError(
                "insufficient_data",
                f"Need at least {MIN_TRAINING_SAMPLES} samples with a verified "
                f"'{target_property}' value, got {len(rows)}.",
            )

        frame = pd.DataFrame.from_dict(rows, orient="index")
        y = frame.pop(target_property).to_numpy()
        X = frame.loc[:, frame.notna().mean() >= MIN_FEATURE_COVERAGE]
        X = X[sorted(X.columns)]
        if X.shape[1] == 0:
            raise ValidationError(
                "no_predictor_features",
                "The samples have no other measured properties to predict from.",
            )

        groups = [
            (source_paper_by_profile or {}).get(key[0], key[0]) for key in rows
        ]
        model = make_pipeline(
            SimpleImputer(strategy="median", keep_empty_features=True),
            RandomForestRegressor(
                n_estimators=200, max_depth=10, random_state=random_state
            ),
        )
        cv_metrics = evaluate_grouped_model(
            model, X, y, groups, n_splits=5, repeats=3, random_state=random_state
        )
        split_strategy = (
            "repeated_grouped_by_source_paper"
            if source_paper_by_profile
            else "repeated_grouped_by_material_profile"
        )
        splitter = GroupShuffleSplit(
            n_splits=1, test_size=test_size, random_state=random_state
        )
        train_idx, test_idx = next(splitter.split(X, y, groups))
        train_groups = {groups[i] for i in train_idx}
        test_groups = {groups[i] for i in test_idx}
        beats_baseline = bool(cv_metrics["beats_baseline"])
        warnings = [] if beats_baseline else [
            "Repeated grouped validation failed: every split must beat the mean baseline and average R² must be positive."
        ]
        record = None
        feature_importance: dict[str, float] = {}
        if beats_baseline:
            model.fit(X, y)
            feature_importance = {
                name: float(imp)
                for name, imp in zip(X.columns, model[-1].feature_importances_)
            }
            record = save_property_model(
                self._session,
                organisation_id=organisation_id,
                target_property=target_property,
                unit=unit,
                model=model,
                feature_names=X.columns.tolist(),
                metrics=cv_metrics,
                beats_baseline=True,
                sample_count=len(y),
                split_strategy=split_strategy,
                global_reference_model=global_reference_model,
            )

        return {
            "target_property": target_property,
            "model_type": model_type,
            "train_samples": len(train_idx),
            "test_samples": len(test_idx),
            "metrics": cv_metrics,
            "feature_importance": feature_importance,
            "feature_names": X.columns.tolist(),
            "target_mean": float(y.mean()),
            "target_std": float(y.std()),
            "data_sufficient": True,
            "model_id": str(record.id) if record else None,
            "model_version": record.model_version if record else None,
            "beats_baseline": beats_baseline,
            "split_strategy": split_strategy,
            "train_sources": len(train_groups),
            "test_sources": len(test_groups),
            "source_group_overlap": bool(train_groups & test_groups),
            "warning": " ".join(warnings) or None,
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
        trained = predict_with_approved_model(
            self._session,
            organisation_id=organisation_id,
            target_property=target_property,
            input_features=input_features,
            model_version=model_version,
        )
        if trained is not None:
            return trained

        # Get historical observations for this property
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.is_superseded.is_(False),
            or_(
                MaterialPropertyObservation.property_name == target_property,
                MaterialPropertyObservation.canonical_property == target_property,
            ),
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
            "model_version": "baseline-1.0",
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
