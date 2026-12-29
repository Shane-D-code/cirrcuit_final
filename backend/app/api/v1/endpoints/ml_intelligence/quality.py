"""Material quality intelligence API endpoints (Phase 9B)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.ml_intelligence.schemas.prediction import (
    PropertyPredictionResult,
    PropertyValuePredictionResult,
)
from app.modules.ml_intelligence.services.anomaly_detection_service import (
    AnomalyDetectionService,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.feature_service import FeatureService
from app.modules.ml_intelligence.services.property_prediction_service import (
    PropertyPredictionService,
)
from app.modules.ml_intelligence.services.quality_service import QualityService

router = APIRouter(prefix="/materials", tags=["ml-material-quality"])


def _quality_service(session: DbSession) -> QualityService:
    ds = DatasetService(session)
    fs = FeatureService(session, ds)
    anomaly_service = AnomalyDetectionService(session, ds)
    prediction_service = PropertyPredictionService(session, ds, fs)
    return QualityService(session, ds, anomaly_service, prediction_service)


def _anomaly_service(session: DbSession) -> AnomalyDetectionService:
    ds = DatasetService(session)
    return AnomalyDetectionService(session, ds)


def _prediction_service(session: DbSession) -> PropertyPredictionService:
    ds = DatasetService(session)
    fs = FeatureService(session, ds)
    return PropertyPredictionService(session, ds, fs)


# ── Quality profile ─────────────────────────────────────────────────────


@router.get(
    "/{material_profile_id}/quality-profile",
    status_code=status.HTTP_200_OK,
    summary="Get consolidated material quality profile",
)
def get_quality_profile(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID,
) -> Any:
    service = _quality_service(session)
    return service.get_quality_profile(
        organisation_id=current_user.organisation_id,
        material_profile_id=material_profile_id,
    )


@router.get(
    "/{material_profile_id}/quality-history",
    status_code=status.HTTP_200_OK,
    summary="Get quality history (observations over time)",
)
def get_quality_history(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID,
    property_name: str | None = Query(default=None, max_length=255),
    limit: int = Query(default=50, ge=1, le=500),
) -> Any:
    service = _quality_service(session)
    return service.get_quality_history(
        organisation_id=current_user.organisation_id,
        material_profile_id=material_profile_id,
        property_name=property_name,
        limit=limit,
    )


@router.get(
    "/{material_profile_id}/quality-consistency",
    status_code=status.HTTP_200_OK,
    summary="Get quality consistency analysis",
)
def get_quality_consistency(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID,
    property_name: str | None = Query(default=None, max_length=255),
) -> Any:
    service = _quality_service(session)
    return service.get_quality_consistency(
        organisation_id=current_user.organisation_id,
        material_profile_id=material_profile_id,
        property_name=property_name,
    )


# ── Anomaly detection ───────────────────────────────────────────────────


@router.post(
    "/{material_profile_id}/detect-anomalies",
    status_code=status.HTTP_200_OK,
    summary="Detect anomalies for a material profile",
)
def detect_anomalies(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID,
    property_name: str,
    method: str = Query(default="robust_zscore", max_length=32),
    threshold: float = Query(default=3.0, gt=0),
    persist: bool = Query(default=False),
) -> Any:
    service = _anomaly_service(session)
    return service.detect_univariate_anomalies(
        organisation_id=current_user.organisation_id,
        property_name=property_name,
        method=method,
        threshold=threshold,
        material_profile_id=material_profile_id,
        persist=persist,
    )


@router.get(
    "/{material_profile_id}/anomalies",
    status_code=status.HTTP_200_OK,
    summary="List anomalies for a material profile",
)
def list_anomalies(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID,
    review_status: str | None = Query(default=None, max_length=32),
    severity: str | None = Query(default=None, max_length=16),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _anomaly_service(session)
    anomalies = service.list_anomalies(
        organisation_id=current_user.organisation_id,
        material_profile_id=material_profile_id,
        review_status=review_status,
        severity=severity,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "anomaly_id": str(a.id),
            "material_profile_id": str(a.material_profile_id),
            "material_concept_id": str(a.material_concept_id)
            if a.material_concept_id
            else None,
            "observation_id": str(a.observation_id) if a.observation_id else None,
            "property_name": a.property_name,
            "observed_value": a.observed_value,
            "unit": a.unit,
            "expected_min": a.expected_min,
            "expected_max": a.expected_max,
            "detection_method": a.detection_method,
            "anomaly_score": a.anomaly_score,
            "severity": a.severity,
            "explanation": a.explanation,
            "review_status": a.review_status,
            "reviewer_user_id": str(a.reviewer_user_id) if a.reviewer_user_id else None,
            "reviewed_at": a.reviewed_at.isoformat() if a.reviewed_at else None,
            "review_notes": a.review_notes,
            "detection_timestamp": a.detection_timestamp.isoformat()
            if a.detection_timestamp
            else None,
            "model_version": a.model_version,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in anomalies
    ]


@router.post(
    "/anomalies/{anomaly_id}/review",
    status_code=status.HTTP_200_OK,
    summary="Review a material quality anomaly",
)
def review_anomaly(
    *,
    current_user: CurrentUser,
    session: DbSession,
    anomaly_id: UUID,
    review_status: str,
    review_notes: str | None = None,
    evidence_references: list[str] | None = None,
) -> Any:
    service = _anomaly_service(session)
    anomaly = service.review_anomaly(
        anomaly_id=anomaly_id,
        organisation_id=current_user.organisation_id,
        review_status=review_status,
        reviewer_user_id=current_user.id,
        review_notes=review_notes,
        evidence_references=evidence_references,
    )
    if anomaly is None:
        raise NotFoundError("anomaly_not_found", "Anomaly not found.")
    return {
        "anomaly_id": str(anomaly.id),
        "review_status": anomaly.review_status,
        "reviewer_user_id": str(anomaly.reviewer_user_id)
        if anomaly.reviewer_user_id
        else None,
        "reviewed_at": anomaly.reviewed_at.isoformat() if anomaly.reviewed_at else None,
        "review_notes": anomaly.review_notes,
    }


# ── Property prediction ─────────────────────────────────────────────────


@router.post(
    "/{material_profile_id}/predict-properties",
    status_code=status.HTTP_200_OK,
    summary="Predict material property values",
)
def predict_properties(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID,
    target_property: str,
    model_version: str | None = None,
) -> Any:
    service = _prediction_service(session)
    result = service.predict_property(
        organisation_id=current_user.organisation_id,
        target_property=target_property,
        input_features={"material_profile_id": str(material_profile_id)},
        model_version=model_version,
    )
    result["prediction_timestamp"] = (
        result.get("prediction_timestamp")
        or __import__("datetime")
        .datetime.now(__import__("datetime").timezone.utc)
        .isoformat()
    )

    # Record the prediction for provenance
    ds = DatasetService(session)
    ds.record_prediction(
        organisation_id=current_user.organisation_id,
        prediction_type="material_property_prediction",
        input_references={
            "target_property": target_property,
            "material_profile_id": str(material_profile_id),
        },
        prediction_output={
            "predicted_value": result["predicted_value"],
            "unit": result["unit"],
            "method": result["prediction_method"],
        },
        confidence=result["confidence"],
        uncertainty=result["uncertainty"],
        explanation=result["explanation"],
        model_version=model_version,
    )

    return PropertyValuePredictionResult(**result)


@router.post(
    "/{material_profile_id}/predict-properties/train",
    status_code=status.HTTP_200_OK,
    summary="Train a property prediction model",
)
def train_property_model(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID,
    target_property: str,
    model_type: str = Query(default="random_forest", max_length=32),
    test_size: float = Query(default=0.2, gt=0, lt=1),
) -> PropertyPredictionResult:
    service = _prediction_service(session)
    result = service.train_property_predictor(
        organisation_id=current_user.organisation_id,
        target_property=target_property,
        material_profile_id=material_profile_id,
        model_type=model_type,
        test_size=test_size,
    )
    return PropertyPredictionResult(**result)


@router.get(
    "/{material_profile_id}/predictions",
    status_code=status.HTTP_200_OK,
    summary="List property predictions for a material profile",
)
def list_property_predictions(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> Any:
    ds = DatasetService(session)
    predictions = ds.list_predictions(
        organisation_id=current_user.organisation_id,
        prediction_type="material_property_prediction",
        limit=limit,
        offset=offset,
    )
    # Filter to this profile
    filtered = [
        p
        for p in predictions
        if (p.input_references or {}).get("material_profile_id")
        == str(material_profile_id)
    ]
    return [
        {
            "prediction_id": str(p.id),
            "target_property": (p.input_references or {}).get("target_property"),
            "predicted_value": (
                p.prediction_output.get("predicted_value")
                if p.prediction_output
                else None
            ),
            "unit": (p.prediction_output.get("unit") if p.prediction_output else None),
            "confidence": p.confidence,
            "uncertainty": p.uncertainty,
            "status": p.status,
            "prediction_timestamp": p.prediction_timestamp.isoformat()
            if p.prediction_timestamp
            else None,
            "model_version": p.model_version,
        }
        for p in filtered
    ]


# ── Quality review for predictions ─────────────────────────────────────


@router.post(
    "/predictions/{prediction_record_id}/review",
    status_code=status.HTTP_200_OK,
    summary="Review a material property prediction",
)
def review_prediction(
    *,
    current_user: CurrentUser,
    session: DbSession,
    prediction_record_id: UUID,
    review_status: str,
    review_notes: str | None = None,
    evidence_references: list[str] | None = None,
) -> Any:
    service = _quality_service(session)
    review = service.review_prediction(
        prediction_record_id=prediction_record_id,
        organisation_id=current_user.organisation_id,
        review_status=review_status,
        reviewer_user_id=current_user.id,
        review_notes=review_notes,
        evidence_references=evidence_references,
    )
    if review is None:
        raise NotFoundError("prediction_not_found", "Prediction record not found.")
    return {
        "review_id": str(review.id),
        "prediction_record_id": str(review.prediction_record_id),
        "review_status": review.review_status,
        "reviewer_user_id": str(review.reviewer_user_id)
        if review.reviewer_user_id
        else None,
        "reviewed_at": review.reviewed_at.isoformat() if review.reviewed_at else None,
        "review_notes": review.review_notes,
    }
