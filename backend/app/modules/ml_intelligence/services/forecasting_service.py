"""Supply and demand forecasting service (Phase 9C).

Provides time-series forecasting for material supply availability and
industrial demand. Initially focuses on fly ash.

Uses time-aware validation. Begins with simple statistical baselines.
Advanced models (Prophet, ARIMA, LightGBM, LSTM) are used only when
they outperform baselines and sufficient data exists.

Forecasts are persisted to ``forecast_records`` with status monitoring
(CURRENT / STALE / INSUFFICIENT_DATA / DEGRADED / FAILED).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.models.listing import DemandListing, SupplyListing
from app.modules.ml_intelligence.models.forecast import (
    ForecastAccuracy,
    ForecastRecord,
)
from app.modules.ml_intelligence.repositories.forecast import (
    ForecastAccuracyRepository,
    ForecastRecordRepository,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.services.audit_service import record_audit_event

VALID_FORECAST_TYPES = frozenset({"supply", "demand", "balance"})
VALID_MODEL_TYPES = frozenset({"naive", "linear_trend", "seasonal_naive"})
VALID_GRANULARITIES = frozenset({"daily", "weekly", "monthly"})


class ForecastingService:
    """Supply and demand forecasting for industrial materials."""

    def __init__(self, session: Session, dataset_service: DatasetService) -> None:
        self._session = session
        self._dataset_service = dataset_service
        self._forecasts = ForecastRecordRepository(session)
        self._accuracy = ForecastAccuracyRepository(session)

    # ---- Time series preparation ----

    def prepare_time_series(
        self,
        *,
        organisation_id: UUID,
        material_category: str | None = None,
        listing_type: str = "supply",
        granularity: str = "daily",
    ) -> pd.DataFrame:
        """Prepare a time series from listing data."""
        ListingModel = SupplyListing if listing_type == "supply" else DemandListing
        qty_column = (
            ListingModel.available_quantity
            if listing_type == "supply"
            else ListingModel.required_quantity
        )

        stmt = select(ListingModel).where(
            or_(
                ListingModel.organisation_id.is_(None),
                ListingModel.organisation_id == organisation_id,
            )
        )

        listings = list(self._session.scalars(stmt).all())
        if not listings:
            return pd.DataFrame(columns=["date", "quantity"])

        rows = []
        for listing in listings:
            created = listing.created_at
            if created is None:
                continue
            qty = getattr(listing, qty_column.name, None)
            if qty is None:
                continue
            rows.append({"date": created, "quantity": float(qty)})

        df = pd.DataFrame(rows)
        if df.empty:
            return pd.DataFrame(columns=["date", "quantity"])

        df["date"] = pd.to_datetime(df["date"], utc=True)
        df = df.sort_values("date")

        if granularity == "monthly":
            df = df.set_index("date").resample("ME")["quantity"].sum().reset_index()
        elif granularity == "weekly":
            df = df.set_index("date").resample("W")["quantity"].sum().reset_index()
        else:
            df = df.set_index("date").resample("D")["quantity"].sum().reset_index()

        return df

    # ---- Forecast generation with persistence ----

    def forecast_supply_demand(
        self,
        *,
        organisation_id: UUID,
        material_category: str | None = None,
        listing_type: str = "supply",
        horizon_days: int = 90,
        model_type: str = "naive",
        persist: bool = False,
        dataset_version_id: UUID | None = None,
        model_id: UUID | None = None,
        model_version: str | None = None,
    ) -> dict[str, Any]:
        """Forecast future supply or demand.

        Optionally persists the forecast to ``forecast_records``.
        """
        if listing_type not in VALID_FORECAST_TYPES:
            raise ValidationError(
                "invalid_listing_type",
                f"listing_type must be one of {sorted(VALID_FORECAST_TYPES)}",
            )
        if model_type not in VALID_MODEL_TYPES:
            raise ValidationError(
                "invalid_model_type",
                f"model_type must be one of {sorted(VALID_MODEL_TYPES)}",
            )

        ts = self.prepare_time_series(
            organisation_id=organisation_id,
            material_category=material_category,
            listing_type=listing_type,
            granularity="daily",
        )

        if ts.empty or len(ts) < 7:
            raise ValidationError(
                "insufficient_history",
                f"Insufficient historical data for {listing_type} forecasting. "
                f"Need at least 7 days of data, got {len(ts)}.",
            )

        ts = ts.sort_values("date")
        values = ts["quantity"].values
        dates = ts["date"].values

        split_idx = int(len(values) * 0.8)
        train_values = values[:split_idx]
        test_values = values[split_idx:]

        if model_type == "naive":
            forecast_values = [float(train_values[-1])] * horizon_days
            test_pred = [float(train_values[-1])] * len(test_values)
        elif model_type == "linear_trend":
            x_train = np.arange(len(train_values))
            coeffs = np.polyfit(x_train, train_values, 1)
            x_future = np.arange(len(train_values), len(train_values) + horizon_days)
            forecast_values = np.polyval(coeffs, x_future).tolist()
            x_test = np.arange(split_idx, len(values))
            test_pred = np.polyval(coeffs, x_test).tolist()
        elif model_type == "seasonal_naive":
            season_length = 7
            if len(train_values) < season_length:
                forecast_values = [float(train_values[-1])] * horizon_days
            else:
                forecast_values = [
                    float(train_values[-season_length + (i % season_length)])
                    for i in range(horizon_days)
                ]
            test_pred = [
                float(train_values[-season_length + (i % season_length)])
                for i in range(len(test_values))
            ]
        else:  # pragma: no cover - guarded above
            raise ValidationError(
                "invalid_model_type",
                f"Unknown model type '{model_type}'.",
            )

        if len(test_values) > 0:
            test_pred_arr = np.array(test_pred[: len(test_values)])
            test_actual = test_values[: len(test_pred_arr)]
            mae = float(np.mean(np.abs(test_pred_arr - test_actual)))
            rmse = float(np.sqrt(np.mean((test_pred_arr - test_actual) ** 2)))
            mape = None
            wmape = None
            bias = None
            if np.all(test_actual != 0):
                mape = float(
                    np.mean(np.abs((test_actual - test_pred_arr) / test_actual)) * 100
                )
                total_actual = float(np.sum(np.abs(test_actual)))
                if total_actual > 0:
                    wmape = float(
                        np.sum(np.abs(test_actual - test_pred_arr)) / total_actual * 100
                    )
            bias = float(np.mean(test_pred_arr - test_actual))
        else:
            mae = rmse = mape = wmape = bias = None

        last_date = pd.to_datetime(dates[-1])
        forecast_dates = [
            (last_date + timedelta(days=i + 1)).isoformat() for i in range(horizon_days)
        ]

        hist_std = float(np.std(train_values)) if len(train_values) > 1 else 0.0

        result = {
            "material_category": material_category or "all",
            "listing_type": listing_type,
            "model_type": model_type,
            "horizon_days": horizon_days,
            "forecast_start": forecast_dates[0] if forecast_dates else None,
            "forecast_end": forecast_dates[-1] if forecast_dates else None,
            "forecast_values": forecast_values,
            "forecast_dates": forecast_dates,
            "confidence_interval_lower": [
                max(0.0, v - 1.96 * hist_std) for v in forecast_values
            ],
            "confidence_interval_upper": [v + 1.96 * hist_std for v in forecast_values],
            "historical_std": hist_std,
            "error_metrics": {
                "mae": mae,
                "rmse": rmse,
                "mape": mape,
                "wmape": wmape,
                "bias": bias,
            },
            "train_samples": len(train_values),
            "test_samples": len(test_values),
            "data_sufficient": len(ts) >= 30,
            "warning": (
                "Limited historical data; forecast uncertainty is high."
                if len(ts) < 30
                else None
            ),
        }

        if persist:
            self._persist_forecast(
                organisation_id=organisation_id,
                listing_type=listing_type,
                material_category=material_category,
                model_type=model_type,
                result=result,
                dataset_version_id=dataset_version_id,
                model_id=model_id,
                model_version=model_version,
            )

        return result

    def _persist_forecast(
        self,
        *,
        organisation_id: UUID,
        listing_type: str,
        material_category: str | None,
        model_type: str,
        result: dict[str, Any],
        dataset_version_id: UUID | None,
        model_id: UUID | None,
        model_version: str | None,
    ) -> ForecastRecord:
        """Persist a forecast to the database."""
        forecast = ForecastRecord(
            organisation_id=organisation_id,
            forecast_type=listing_type,
            material_category=material_category,
            geographic_scope=None,
            horizon_days=result["horizon_days"],
            granularity="daily",
            model_type=model_type,
            dataset_version_id=dataset_version_id,
            model_id=model_id,
            model_version=model_version,
            forecast_start=datetime.fromisoformat(result["forecast_start"])
            if result["forecast_start"]
            else datetime.now(UTC),
            forecast_end=datetime.fromisoformat(result["forecast_end"])
            if result["forecast_end"]
            else datetime.now(UTC),
            forecast_values=result["forecast_values"],
            forecast_dates=result["forecast_dates"],
            confidence_interval_lower=result["confidence_interval_lower"],
            confidence_interval_upper=result["confidence_interval_upper"],
            historical_std=result["historical_std"],
            error_metrics=result["error_metrics"],
            train_samples=result["train_samples"],
            test_samples=result["test_samples"],
            data_sufficient=result["data_sufficient"],
            warning=result["warning"],
            status="current",
            generated_at=datetime.now(UTC),
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        self._forecasts.add(forecast)
        self._session.commit()
        self._session.refresh(forecast)

        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=None,
            action="ml.forecast_generated",
            entity_type="forecast_record",
            entity_id=forecast.id,
            metadata={
                "forecast_type": listing_type,
                "material_category": material_category,
                "model_type": model_type,
                "horizon_days": result["horizon_days"],
            },
        )

        return forecast

    # ---- Backtesting ----

    def backtest_forecast(
        self,
        *,
        organisation_id: UUID,
        material_category: str | None = None,
        listing_type: str = "supply",
        window_days: int = 30,
        step_days: int = 7,
    ) -> dict[str, Any]:
        """Rolling backtest for forecast quality evaluation."""
        ts = self.prepare_time_series(
            organisation_id=organisation_id,
            material_category=material_category,
            listing_type=listing_type,
            granularity="daily",
        )

        if ts.empty or len(ts) < window_days + step_days:
            raise ValidationError(
                "insufficient_data",
                "Not enough data for rolling backtest.",
            )

        ts = ts.sort_values("date")
        values = ts["quantity"].values
        dates = ts["date"].values

        results = []
        start = 0
        while start + window_days + step_days <= len(values):
            train = values[start : start + window_days]
            test = values[start + window_days : start + window_days + step_days]

            pred = [float(train[-1])] * len(test)
            mae = float(np.mean(np.abs(np.array(pred) - test)))
            rmse = float(np.sqrt(np.mean((np.array(pred) - test) ** 2)))

            results.append(
                {
                    "train_start": str(dates[start]),
                    "train_end": str(dates[start + window_days - 1]),
                    "test_start": str(dates[start + window_days]),
                    "test_end": str(dates[start + window_days + step_days - 1]),
                    "mae": mae,
                    "rmse": rmse,
                    "test_actual_mean": float(np.mean(test)),
                    "test_pred_mean": float(np.mean(pred)),
                }
            )
            start += step_days

        if not results:
            return {
                "windows": [],
                "average_mae": None,
                "average_rmse": None,
            }

        avg_mae = float(np.mean([r["mae"] for r in results]))
        avg_rmse = float(np.mean([r["rmse"] for r in results]))

        return {
            "windows": results,
            "window_count": len(results),
            "average_mae": avg_mae,
            "average_rmse": avg_rmse,
            "model_type": "naive",
        }

    # ---- Supply-demand gap intelligence ----

    def analyze_supply_demand_gap(
        self,
        *,
        organisation_id: UUID,
        material_category: str | None = None,
        geographic_scope: str | None = None,
    ) -> dict[str, Any]:
        """Compare forecast supply and demand to identify gaps.

        Distinguishes observed (current listings) from predicted (forecasts).
        """
        from app.models.listing import DemandListing, SupplyListing

        # Get current observed supply and demand
        supply_stmt = select(SupplyListing).where(
            SupplyListing.status == "PUBLISHED",
            or_(
                SupplyListing.organisation_id.is_(None),
                SupplyListing.organisation_id == organisation_id,
            ),
        )
        demand_stmt = select(DemandListing).where(
            DemandListing.status == "PUBLISHED",
            or_(
                DemandListing.organisation_id.is_(None),
                DemandListing.organisation_id == organisation_id,
            ),
        )

        if material_category:
            # Filter by material concept preferred name
            from app.models.material_concept import MaterialConcept

            concept_stmt = select(MaterialConcept).where(
                MaterialConcept.preferred_name.ilike(f"%{material_category}%")
            )
            concepts = list(self._session.scalars(concept_stmt).all())
            concept_ids = [str(c.id) for c in concepts]
            if concept_ids:
                supply_stmt = supply_stmt.where(
                    SupplyListing.material_concept_id.in_(concept_ids)
                )
                demand_stmt = demand_stmt.where(
                    DemandListing.material_concept_id.in_(concept_ids)
                )

        supply_listings = list(self._session.scalars(supply_stmt).all())
        demand_listings = list(self._session.scalars(demand_stmt).all())

        supply_qty = sum(
            float(s.available_quantity) if s.available_quantity else 0.0
            for s in supply_listings
        )
        demand_qty = sum(
            float(d.required_quantity) if d.required_quantity else 0.0
            for d in demand_listings
        )

        balance = supply_qty - demand_qty

        if supply_qty == 0 and demand_qty == 0:
            gap_type = "insufficient_data"
            description = "No published supply or demand listings"
        elif supply_qty > demand_qty * 1.5:
            gap_type = "potential_surplus"
            description = (
                f"Potential surplus of {material_category or 'material'} "
                f"(supply exceeds demand by {balance:.2f})"
            )
        elif demand_qty > supply_qty * 1.5:
            gap_type = "potential_shortage"
            description = (
                f"Potential shortage of {material_category or 'material'} "
                f"(demand exceeds supply by {abs(balance):.2f})"
            )
        else:
            gap_type = "balanced"
            description = (
                f"Balanced supply and demand for {material_category or 'material'}"
            )

        return {
            "material_category": material_category or "all",
            "geographic_scope": geographic_scope,
            "supply_quantity": supply_qty,
            "demand_quantity": demand_qty,
            "balance": balance,
            "gap_type": gap_type,
            "description": description,
            "supply_listing_count": len(supply_listings),
            "demand_listing_count": len(demand_listings),
            "is_observed": True,
            "is_predicted": False,
            "confidence": 1.0,
            "methodology": "observed_listing_analysis",
        }

    # ---- Forecast monitoring ----

    def mark_stale_forecasts(
        self,
        *,
        organisation_id: UUID,
        max_age_hours: int = 24,
    ) -> int:
        """Mark forecasts as stale if older than max_age_hours.

        Returns the count of forecasts marked stale.
        """
        cutoff = datetime.now(UTC) - timedelta(hours=max_age_hours)
        count = self._forecasts.mark_stale(organisation_id, cutoff)
        self._session.commit()
        return count

    def get_forecast_status(
        self,
        *,
        organisation_id: UUID,
        forecast_id: UUID,
    ) -> dict[str, Any] | None:
        """Get forecast status with staleness check."""
        forecast = self._forecasts.get_by_id(forecast_id, organisation_id)
        if forecast is None:
            return None

        now = datetime.now(UTC)
        is_stale = (
            forecast.status == "current"
            and forecast.expires_at is not None
            and now > forecast.expires_at
        )

        return {
            "forecast_id": str(forecast.id),
            "forecast_type": forecast.forecast_type,
            "material_category": forecast.material_category,
            "status": "stale" if is_stale else forecast.status,
            "generated_at": forecast.generated_at.isoformat()
            if forecast.generated_at
            else None,
            "expires_at": forecast.expires_at.isoformat()
            if forecast.expires_at
            else None,
            "is_stale": is_stale,
            "data_sufficient": forecast.data_sufficient,
            "warning": forecast.warning,
        }

    def list_forecasts(
        self,
        *,
        organisation_id: UUID,
        forecast_type: str | None = None,
        material_category: str | None = None,
        geographic_scope: str | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ForecastRecord]:
        """List forecasts for an organisation."""
        return self._forecasts.list(
            organisation_id=organisation_id,
            forecast_type=forecast_type,
            material_category=material_category,
            geographic_scope=geographic_scope,
            status=status,
            limit=limit,
            offset=offset,
        )

    def get_forecast(
        self, forecast_id: UUID, organisation_id: UUID
    ) -> ForecastRecord | None:
        """Get a forecast by ID with tenant isolation."""
        return self._forecasts.get_by_id(forecast_id, organisation_id)

    def get_forecast_accuracy(
        self,
        *,
        organisation_id: UUID,
        forecast_record_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ForecastAccuracy]:
        """List forecast accuracy records."""
        return self._accuracy.list(
            organisation_id=organisation_id,
            forecast_record_id=forecast_record_id,
            limit=limit,
            offset=offset,
        )
