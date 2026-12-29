"""Supply and demand forecasting API endpoints (Phase 9C)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.ml_intelligence.schemas.prediction import (
    BacktestRequest,
    ForecastRequest,
    ForecastResult,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.forecasting_service import ForecastingService

router = APIRouter(prefix="/forecasts", tags=["ml-forecasting"])


def _service(session: DbSession) -> ForecastingService:
    ds = DatasetService(session)
    return ForecastingService(session, ds)


@router.post(
    "/supply-demand",
    status_code=status.HTTP_200_OK,
    summary="Forecast supply or demand for a material category",
)
def forecast_supply_demand(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: ForecastRequest,
    persist: bool = Query(default=False),
) -> ForecastResult:
    service = _service(session)
    result = service.forecast_supply_demand(
        organisation_id=current_user.organisation_id,
        material_category=payload.material_category,
        listing_type=payload.listing_type,
        horizon_days=payload.horizon_days,
        model_type=payload.model_type,
        persist=persist,
    )
    return ForecastResult(**result)


@router.post(
    "/backtest",
    status_code=status.HTTP_200_OK,
    summary="Rolling backtest for forecast quality",
)
def backtest_forecast(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: BacktestRequest,
) -> Any:
    service = _service(session)
    return service.backtest_forecast(
        organisation_id=current_user.organisation_id,
        material_category=payload.material_category,
        listing_type=payload.listing_type,
        window_days=payload.window_days,
        step_days=payload.step_days,
    )


@router.get(
    "/supply-demand-gap",
    status_code=status.HTTP_200_OK,
    summary="Analyze supply-demand gap for a material category",
)
def analyze_supply_demand_gap(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_category: str | None = Query(default=None, max_length=128),
    geographic_scope: str | None = Query(default=None, max_length=128),
) -> Any:
    service = _service(session)
    return service.analyze_supply_demand_gap(
        organisation_id=current_user.organisation_id,
        material_category=material_category,
        geographic_scope=geographic_scope,
    )


@router.post(
    "/generate",
    status_code=status.HTTP_201_CREATED,
    summary="Generate and persist a forecast",
)
def generate_forecast(
    *,
    current_user: CurrentUser,
    session: DbSession,
    payload: ForecastRequest,
    persist: bool = Query(default=True),
) -> Any:
    ds = DatasetService(session)
    service = ForecastingService(session, ds)
    result = service.forecast_supply_demand(
        organisation_id=current_user.organisation_id,
        material_category=payload.material_category,
        listing_type=payload.listing_type,
        horizon_days=payload.horizon_days,
        model_type=payload.model_type,
        persist=persist,
        dataset_version_id=None,
        model_id=None,
        model_version=None,
    )
    if persist:
        return {
            "forecast_id": str(result.get("_forecast_id", "")),
            "status": "generated",
            "material_category": result["material_category"],
            "listing_type": result["listing_type"],
            "horizon_days": result["horizon_days"],
            "forecast_start": result["forecast_start"],
            "forecast_end": result["forecast_end"],
            "data_sufficient": result["data_sufficient"],
            "warning": result["warning"],
        }
    return ForecastResult(**result)


@router.get(
    "",
    summary="List forecasts",
)
def list_forecasts(
    *,
    current_user: CurrentUser,
    session: DbSession,
    forecast_type: str | None = Query(default=None, max_length=16),
    material_category: str | None = Query(default=None, max_length=128),
    geographic_scope: str | None = Query(default=None, max_length=128),
    status: str | None = Query(default=None, max_length=32),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _service(session)
    forecasts = service.list_forecasts(
        organisation_id=current_user.organisation_id,
        forecast_type=forecast_type,
        material_category=material_category,
        geographic_scope=geographic_scope,
        status=status,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "forecast_id": str(f.id),
            "forecast_type": f.forecast_type,
            "material_category": f.material_category,
            "geographic_scope": f.geographic_scope,
            "horizon_days": f.horizon_days,
            "granularity": f.granularity,
            "model_type": f.model_type,
            "model_version": f.model_version,
            "forecast_start": f.forecast_start.isoformat()
            if f.forecast_start
            else None,
            "forecast_end": f.forecast_end.isoformat() if f.forecast_end else None,
            "data_sufficient": f.data_sufficient,
            "status": f.status,
            "generated_at": f.generated_at.isoformat() if f.generated_at else None,
            "expires_at": f.expires_at.isoformat() if f.expires_at else None,
            "warning": f.warning,
        }
        for f in forecasts
    ]


@router.get(
    "/{forecast_id}",
    summary="Get a forecast by ID",
)
def get_forecast(
    *,
    current_user: CurrentUser,
    session: DbSession,
    forecast_id: UUID,
) -> Any:
    service = _service(session)
    forecast = service.get_forecast(forecast_id, current_user.organisation_id)
    if forecast is None:
        raise NotFoundError("forecast_not_found", "Forecast not found.")
    status_info = service.get_forecast_status(
        organisation_id=current_user.organisation_id,
        forecast_id=forecast_id,
    )
    return {
        "forecast_id": str(forecast.id),
        "forecast_type": forecast.forecast_type,
        "material_category": forecast.material_category,
        "geographic_scope": forecast.geographic_scope,
        "horizon_days": forecast.horizon_days,
        "model_type": forecast.model_type,
        "model_version": forecast.model_version,
        "forecast_values": forecast.forecast_values,
        "forecast_dates": forecast.forecast_dates,
        "confidence_interval_lower": forecast.confidence_interval_lower,
        "confidence_interval_upper": forecast.confidence_interval_upper,
        "historical_std": forecast.historical_std,
        "error_metrics": forecast.error_metrics,
        "train_samples": forecast.train_samples,
        "test_samples": forecast.test_samples,
        "data_sufficient": forecast.data_sufficient,
        "warning": forecast.warning,
        "status": status_info["status"] if status_info else forecast.status,
        "is_stale": status_info["is_stale"] if status_info else False,
        "generated_at": forecast.generated_at.isoformat()
        if forecast.generated_at
        else None,
    }


@router.get(
    "/{forecast_id}/accuracy",
    summary="Get forecast accuracy / backtest results",
)
def get_forecast_accuracy(
    *,
    current_user: CurrentUser,
    session: DbSession,
    forecast_id: UUID,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _service(session)
    records = service.get_forecast_accuracy(
        organisation_id=current_user.organisation_id,
        forecast_record_id=forecast_id,
        limit=limit,
        offset=offset,
    )
    return [
        {
            "accuracy_id": str(r.id),
            "window_start": r.window_start.isoformat() if r.window_start else None,
            "window_end": r.window_end.isoformat() if r.window_end else None,
            "mae": r.mae,
            "rmse": r.rmse,
            "mape": r.mape,
            "wmape": r.wmape,
            "bias": r.bias,
            "interval_coverage": r.interval_coverage,
            "test_samples": r.test_samples,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]


@router.post(
    "/mark-stale",
    status_code=status.HTTP_200_OK,
    summary="Mark stale forecasts (older than max_age_hours)",
)
def mark_stale_forecasts(
    *,
    current_user: CurrentUser,
    session: DbSession,
    max_age_hours: int = Query(default=24, ge=1, le=720),
) -> Any:
    service = _service(session)
    count = service.mark_stale_forecasts(
        organisation_id=current_user.organisation_id,
        max_age_hours=max_age_hours,
    )
    return {"marked_stale": count}
