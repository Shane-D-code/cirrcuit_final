"""Anomaly detection endpoints (Phase 9B)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, status

from app.api.dependencies import CurrentUser, DbSession
from app.modules.ml_intelligence.schemas.prediction import (
    AnomalyDetectionRequest,
    GroupedAnomalyRequest,
    MultivariateAnomalyRequest,
)
from app.modules.ml_intelligence.services.anomaly_detection_service import (
    AnomalyDetectionService,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService

router = APIRouter(prefix="/anomalies", tags=["ml-intelligence-anomalies"])


def _service(session: DbSession) -> AnomalyDetectionService:
    ds = DatasetService(session)
    return AnomalyDetectionService(session, ds)


@router.post(
    "/univariate",
    status_code=status.HTTP_200_OK,
    summary="Detect univariate anomalies in a material property",
)
def detect_univariate_anomalies(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: AnomalyDetectionRequest,
) -> Any:
    service = _service(session)
    return service.detect_univariate_anomalies(
        organisation_id=current_user.organisation_id,
        property_name=payload.property_name,
        method=payload.method,
        threshold=payload.threshold,
        material_profile_id=payload.material_profile_id,
    )


@router.post(
    "/multivariate",
    status_code=status.HTTP_200_OK,
    summary="Detect multivariate anomalies for a material profile",
)
def detect_multivariate_anomalies(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: MultivariateAnomalyRequest,
) -> Any:
    service = _service(session)
    return service.detect_multivariate_anomalies(
        organisation_id=current_user.organisation_id,
        material_profile_id=payload.material_profile_id,
        method=payload.method,
        contamination=payload.contamination,
    )


@router.post(
    "/grouped",
    status_code=status.HTTP_200_OK,
    summary="Detect anomalies grouped by a dimension",
)
def detect_grouped_anomalies(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: GroupedAnomalyRequest,
) -> Any:
    service = _service(session)
    return service.detect_anomalies_by_group(
        organisation_id=current_user.organisation_id,
        group_by=payload.group_by,
        method=payload.method,
        threshold=payload.threshold,
    )
