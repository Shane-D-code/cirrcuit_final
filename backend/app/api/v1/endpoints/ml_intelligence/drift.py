"""Data drift monitoring endpoints (Phase 9A/9B)."""

from __future__ import annotations

from datetime import UTC
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.modules.ml_intelligence.repositories.data_drift_repository import (
    DataDriftRepository,
)
from app.modules.ml_intelligence.schemas.prediction import (
    serialize_drift,
)

router = APIRouter(prefix="/drift", tags=["ml-intelligence-drift"])


@router.get(
    "/records",
    summary="List data drift records",
)
def list_drift_records(
    *,
    current_user: CurrentUser,
    session: DbSession,
    model_id: UUID | None = None,
    feature_name: str | None = None,
    severity: str | None = None,
    resolved: bool | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    repo = DataDriftRepository(session)
    records = repo.list(
        organisation_id=current_user.organisation_id,
        model_id=model_id,
        feature_name=feature_name,
        severity=severity,
        resolved=resolved,
        limit=limit,
        offset=offset,
    )
    return [serialize_drift(r) for r in records]


@router.post(
    "/detect",
    status_code=status.HTTP_200_OK,
    summary="Run drift detection for a model's features",
)
def detect_drift(
    *,
    current_user: CurrentUser,
    session: DbSession,
    model_id: UUID,
    feature_name: str,
    reference_values: list[float],
    current_values: list[float],
    drift_threshold: float = Query(default=0.2, gt=0, le=1),
) -> Any:
    """Simple drift detection using statistical distance.

    Compares reference (training) distribution with current (production)
    distribution using a simple metric.
    """
    import numpy as np

    from app.core.exceptions import NotFoundError
    from app.modules.policy.models.model_registry import ModelRegistry

    model = session.get(ModelRegistry, model_id)
    if model is None or model.organisation_id not in (None, current_user.organisation_id):
        raise NotFoundError("model_not_found", "Model not found.")

    ref = np.array(reference_values)
    curr = np.array(current_values)

    if len(ref) == 0 or len(curr) == 0:
        from app.core.exceptions import ValidationError

        raise ValidationError(
            "empty_data",
            "Reference and current values must not be empty.",
        )

    # Simple drift metric: difference in means normalised by reference std
    ref_mean = float(np.mean(ref))
    ref_std = float(np.std(ref))
    curr_mean = float(np.mean(curr))

    if ref_std == 0:
        drift_score = abs(curr_mean - ref_mean)
    else:
        drift_score = abs(curr_mean - ref_mean) / ref_std

    # Normalise to 0-1 range using sigmoid
    drift_score_norm = 1.0 / (1.0 + np.exp(-drift_score))

    if drift_score_norm >= drift_threshold:
        severity = "high" if drift_score_norm >= 0.8 else "medium"
    else:
        severity = "low"

    # Record drift
    from datetime import datetime

    from app.modules.ml_intelligence.models.data_drift_record import DataDriftRecord
    from app.services.audit_service import record_audit_event

    drift_record = DataDriftRecord(
        organisation_id=current_user.organisation_id,
        model_id=model_id,
        feature_name=feature_name,
        drift_metric="mean_shift",
        drift_score=float(drift_score_norm),
        drift_threshold=drift_threshold,
        severity=severity,
        drift_details={
            "ref_mean": ref_mean,
            "ref_std": ref_std,
            "curr_mean": curr_mean,
            "ref_count": len(ref),
            "curr_count": len(curr),
        },
        detected_at=datetime.now(UTC),
    )
    session.add(drift_record)
    session.flush()  # assigns the id used by the audit event
    record_audit_event(
        session,
        organisation_id=current_user.organisation_id,
        actor_user_id=None,
        action="ml.drift_detected",
        entity_type="data_drift_record",
        entity_id=drift_record.id,
        metadata={
            "model_id": str(model_id),
            "feature_name": feature_name,
            "drift_score": float(drift_score_norm),
            "severity": severity,
        },
    )
    session.commit()
    session.refresh(drift_record)

    return serialize_drift(drift_record)
