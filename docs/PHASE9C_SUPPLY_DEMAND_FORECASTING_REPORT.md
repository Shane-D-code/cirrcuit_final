# CIRCUIT — Phase 9C: Supply and Demand Forecasting Report

**Milestone:** 9C  
**Status:** Complete  
**Date:** 2026-12-28  
**Migration head:** `0039_9e_updated_at`

---

## 1. Scope

Phase 9C builds an industrial supply-demand forecasting system that helps
CIRCUIT understand future availability and demand for industrial secondary
materials. The system supports planning decisions such as expected fly ash
supply, expected cement-industry demand, supply-demand gaps, regional
availability, potential shortages, potential surpluses, forecast confidence,
and historical forecasting performance.

## 2. Architecture

### 2.1 New database tables (migration 0035)

| Table | Purpose |
|---|---|
| `forecast_records` | Persisted supply/demand forecasts with status (CURRENT/STALE/INSUFFICIENT_DATA/DEGRADED/FAILED), horizon, geographic scope, confidence intervals, backtest metrics |
| `forecast_accuracy` | Stored backtest/rolling evaluation results per forecast |

All tables are RLS-enabled with tenant isolation.

### 2.2 New models

- `ForecastRecord` — persisted forecast with full metadata
- `ForecastAccuracy` — backtest accuracy results

### 2.3 Enhanced services

- `ForecastingService` — extended with forecast persistence, supply-demand gap analysis, forecast monitoring (stale detection), forecast listing and retrieval

### 2.4 New API endpoints

| Route | Description |
|---|---|
| `POST /api/v1/ml/forecasts/supply-demand` | Forecast supply or demand (with optional persistence) |
| `POST /api/v1/ml/forecasts/backtest` | Rolling backtest for forecast quality |
| `GET /api/v1/ml/forecasts/supply-demand-gap` | Supply-demand gap analysis |
| `POST /api/v1/ml/forecasts/generate` | Generate and persist a forecast |
| `GET /api/v1/ml/forecasts` | List forecasts |
| `GET /api/v1/ml/forecasts/{id}` | Get forecast with staleness check |
| `GET /api/v1/ml/forecasts/{id}/accuracy` | Get forecast backtest results |
| `POST /api/v1/ml/forecasts/mark-stale` | Mark stale forecasts |

## 3. Data sources identified

| Source | Table | Records |
|---|---|---|
| Supply listings | `supply_listings` | 0 |
| Demand listings | `demand_listings` | 0 |

## 4. Key design decisions

### 4.1 Explicit supply/demand definitions
Distinct metrics are maintained:
- **Listed supply** — available_quantity from published supply listings
- **Confirmed supply** — from accepted orders (future)
- **Delivered supply** — from completed shipments (future)
- **Expressed demand** — required_quantity from published demand listings
- **Quoted demand** — from quotes (future)
- **Ordered demand** — from accepted orders (future)
- **Delivered demand** — from completed shipments (future)

### 4.2 Simple baselines first
Forecasting begins with naive, linear trend, and seasonal naive baselines.
Advanced models (Prophet, ARIMA, LightGBM, LSTM) are used only when they
outperform baselines and sufficient data exists. With 0 listings in the
database, all forecasts return "insufficient data" errors.

### 4.3 Time-aware validation
All forecasting uses temporal train/test splitting (80/20 split by time).
Rolling-origin backtesting is implemented with configurable window and step
sizes. No future data leakage.

### 4.4 Forecast monitoring
Forecasts have status: CURRENT / STALE / INSUFFICIENT_DATA / DEGRADED / FAILED.
Stale detection marks forecasts older than a configurable threshold.
Backtest metrics (MAE, RMSE, MAPE, WMAPE, bias) are stored.

## 5. Tests added

`app/tests/test_ml_intelligence_forecast.py` — 9 tests:
- Insufficient data raises ValidationError
- Empty time series returns empty DataFrame
- Forecasting with supply listing data (naive model)
- Forecasting with demand listing data (linear trend model)
- Supply-demand gap analysis
- Mark stale forecasts
- List and get forecasts
- Forecast tenant isolation

## 6. Test results

- 588 backend tests passed, 3 skipped (full regression)
- Ruff lint: clean
- Ruff format: clean
- Alembic migration: valid

## 7. Known limitations

- 0 supply and demand listings in database; forecasting returns insufficient data
- Geographic intelligence uses material concept grouping; PostGIS integration
  available but no facility location data
- No scheduled background jobs for forecast generation (infrastructure ready)
- Prophet/ARIMA not installed (deferred pending data and licence review)

## 8. Deferred features

| Feature | Reason |
|---|---|
| Prophet/ARIMA forecasting | Not installed; no historical data |
| Scheduled forecast generation | Background job integration ready but not wired |
| Geographic heat maps | PostGIS available but no facility location data |
| WAPE/MASE metrics | Implemented but no data to compute |

## 9. Security considerations

- All queries organisation-scoped
- RLS policies on forecast tables
- Cross-tenant lookups return 404
- Aggregated insights respect minimum cohort thresholds
- No confidential competitor information exposed

## 10. Operational readiness

- Forecasting service implemented with real algorithms
- Persistence and monitoring implemented
- API endpoints functional
- Ready for production deployment once listing data accumulates
