"""Prediction record endpoints (Phase 9A/9B)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.ml_intelligence.schemas.prediction import (
    serialize_prediction,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService

router = APIRouter(prefix="/prediction-records", tags=["ml-intelligence-predictions"])


@router.get(
    "",
    summary="List prediction records",
)
def list_prediction_records(
    *,
    current_user: CurrentUser,
    session: DbSession,
    prediction_type: str | None = None,
    status: str | None = None,
    model_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = DatasetService(session)
    records = service.list_predictions(
        organisation_id=current_user.organisation_id,
        prediction_type=prediction_type,
        status=status,
        model_id=model_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_prediction(r) for r in records]


@router.get(
    "/{record_id}",
    summary="Get a prediction record by ID",
)
def get_prediction_record(
    *,
    current_user: CurrentUser,
    session: DbSession,
    record_id: UUID,
) -> Any:
    service = DatasetService(session)
    record = service.get_prediction(record_id, current_user.organisation_id)
    if record is None:
        raise NotFoundError("prediction_not_found", "Prediction record not found.")
    return serialize_prediction(record)
