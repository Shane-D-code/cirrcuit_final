"""Property prediction and classification endpoints (Phase 9B)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.modules.ml_intelligence.schemas.prediction import (
    MaterialClassificationRequest,
    MaterialClassificationResult,
    PropertyPredictionResult,
    PropertyPredictionTrainRequest,
    PropertyValuePredictionRequest,
    PropertyValuePredictionResult,
)
from app.modules.ml_intelligence.services.classification_service import (
    MaterialClassifier,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.property_prediction_service import (
    PropertyPredictionService,
)

router = APIRouter(prefix="/predictions", tags=["ml-intelligence-predictions"])


def _prop_service(session: DbSession) -> PropertyPredictionService:
    ds = DatasetService(session)
    fs = None  # type: ignore
    from app.modules.ml_intelligence.services.feature_service import FeatureService

    fs = FeatureService(session, ds)
    return PropertyPredictionService(session, ds, fs)


@router.post(
    "/property/train",
    status_code=status.HTTP_200_OK,
    summary="Train a property prediction model",
)
def train_property_model(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: PropertyPredictionTrainRequest,
) -> PropertyPredictionResult:
    service = _prop_service(session)
    result = service.train_property_predictor(
        organisation_id=current_user.organisation_id,
        target_property=payload.target_property,
        material_profile_id=payload.material_profile_id,
        model_type=payload.model_type,
        test_size=payload.test_size,
    )
    return PropertyPredictionResult(**result)


@router.post(
    "/property/predict",
    status_code=status.HTTP_200_OK,
    summary="Predict a material property value",
)
def predict_property_value(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: PropertyValuePredictionRequest,
) -> PropertyValuePredictionResult:
    service = _prop_service(session)
    result = service.predict_property(
        organisation_id=current_user.organisation_id,
        target_property=payload.target_property,
        input_features=payload.input_features,
        model_version=payload.model_version,
    )
    result["prediction_timestamp"] = datetime.now(UTC).isoformat()

    # Record the prediction for provenance
    ds = DatasetService(session)
    ds.record_prediction(
        organisation_id=current_user.organisation_id,
        prediction_type="material_property_prediction",
        input_references={
            "target_property": payload.target_property,
            "features": payload.input_features,
        },
        prediction_output={
            "predicted_value": result["predicted_value"],
            "unit": result["unit"],
            "method": result["prediction_method"],
        },
        confidence=result["confidence"],
        uncertainty=result["uncertainty"],
        explanation=result["explanation"],
        model_version=payload.model_version,
    )

    return PropertyValuePredictionResult(**result)


@router.post(
    "/classify",
    status_code=status.HTTP_200_OK,
    summary="Classify a material using deterministic rules",
)
def classify_material(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: MaterialClassificationRequest,
) -> MaterialClassificationResult:
    classifier = MaterialClassifier(session)
    result = classifier.classify_material(
        organisation_id=current_user.organisation_id,
        material_name=payload.material_name,
        material_properties=payload.material_properties,
    )
    return MaterialClassificationResult(**result)


@router.post(
    "/classify/evaluate-transformer",
    status_code=status.HTTP_200_OK,
    summary="Evaluate transformer classification feasibility",
)
def evaluate_transformer_classification(
    *,
    current_user: CurrentUser,
    session: DbSession,
    model_name: str = Query(default="distilbert", max_length=64),
) -> Any:
    ds = DatasetService(session)
    from app.modules.ml_intelligence.services.classification_service import (
        ClassificationService,
    )

    service = ClassificationService(session, ds)
    return service.evaluate_transformer_classification(
        organisation_id=current_user.organisation_id,
        model_name=model_name,
    )
