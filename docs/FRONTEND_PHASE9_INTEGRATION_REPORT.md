# CIRCUIT — Frontend Phase 9 Integration Report

**Date:** 2026-12-28  
**Backend status:** Phase 9 complete (50+ API endpoints, migrations 0033–0039 applied)  
**Frontend status:** Zero Phase 9 integration (no pages, hooks, or service calls)

---

## 1. Executive Summary

The backend Phase 9 (milestones 9A–9E) is fully implemented with 50+ REST API endpoints, 13 data models, 10 services, and all migrations applied. However, the frontend has **zero** Phase 9 integration. No frontend pages, hooks, services, or types exist for any Phase 9 capability.

This report documents the gap and defines the integration plan for the frontend to consume the existing Phase 9 APIs.

---

## 2. Phase 9 API Endpoints Available

The backend exposes these route groups (base: `/api/v1`):

### 2.1 Material Quality Intelligence (9B)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ml/materials/{id}/quality-profile` | GET | Consolidated quality profile (verified vs predicted vs supplier-reported) |
| `/api/v1/ml/materials/{id}/quality-history` | GET | Observation history over time |
| `/api/v1/ml/materials/{id}/quality-consistency` | GET | Consistency analysis (CV, mean, std dev, min/max) |
| `/api/v1/ml/materials/{id}/detect-anomalies` | POST | Univariate anomaly detection with optional persistence |
| `/api/v1/ml/materials/{id}/anomalies` | GET | List anomalies with filters |
| `/api/v1/ml/anomalies/{id}/review` | POST | Human review of anomalies |
| `/api/v1/ml/materials/{id}/predict-properties` | POST | Property value prediction (statistical baseline) |
| `/api/v1/ml/materials/{id}/predict-properties/train` | POST | Train Random Forest property predictor |
| `/api/v1/ml/materials/{id}/predictions` | GET | List property predictions |
| `/api/v1/ml/predictions/{id}/review` | POST | Human review of predictions |
| `/api/v1/anomalies/*` | Various | Univariate, multivariate, grouped anomaly detection |
| `/api/v1/prediction-records/*` | Various | List, get prediction records |

### 2.2 Supply & Demand Forecasting (9C)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ml/forecasts/supply-demand` | POST | Forecast supply or demand (with optional persistence) |
| `/api/v1/ml/forecasts/backtest` | POST | Rolling backtest for forecast quality |
| `/api/v1/ml/forecasts/supply-demand-gap` | GET | Supply-demand gap analysis |
| `/api/v1/ml/forecasts/generate` | POST | Generate and persist a forecast |
| `/api/v1/ml/forecasts` | GET | List forecasts |
| `/api/v1/ml/forecasts/{id}` | GET | Get forecast with staleness check |
| `/api/v1/ml/forecasts/{id}/accuracy` | GET | Get forecast backtest results |
| `/api/v1/ml/forecasts/mark-stale` | POST | Mark stale forecasts |
| `/api/v1/drift/*` | Various | Data drift records, detection |

### 2.3 Resource Recovery Intelligence (9D)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ml/recommendations/material-to-application` | POST | Material-to-application recommendations |
| `/api/v1/ml/recommendations/alternative-applications` | GET | Alternative applications for a material |
| `/api/v1/ml/recommendations/opportunities` | GET | List resource recovery opportunities |
| `/api/v1/ml/recommendations/opportunities/{id}` | GET | Get opportunity by ID |
| `/api/v1/ml/recommendations/opportunities/{id}/review` | POST | Human review of opportunity |
| `/api/v1/ml/recommendations/processing-requirements` | GET | List processing requirements |
| `/api/v1/ml/recommendations/processing-requirements` | POST | Add processing requirement |

### 2.4 Predictive Exchange Intelligence (9E)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ml/exchange/matches/rank` | POST | Rank match opportunities (deterministic first) |
| `/api/v1/ml/exchange/listings/{id}/conversion-prediction` | GET | Predict listing conversion |
| `/api/v1/ml/exchange/orders/{id}/fulfilment-risk` | GET | Assess order fulfilment risk |
| `/api/v1/ml/exchange/shipments/{id}/fulfilment-risk` | GET | Assess shipment fulfilment risk |
| `/api/v1/ml/exchange/cost-estimate` | GET | Estimate delivered cost |
| `/api/v1/ml/exchange/opportunities` | GET | Identify exchange opportunities |
| `/api/v1/ml/exchange/opportunities/list` | GET | List opportunities |
| `/api/v1/ml/exchange/opportunities/{id}` | GET | Get opportunity by ID |
| `/api/v1/ml/exchange/conversions` | GET | List conversion predictions |
| `/api/v1/ml/exchange/risks` | GET | List risk assessments |
| `/api/v1/ml/exchange/costs` | GET | List cost estimates |
| `/api/v1/ml/exchange/alerts` | POST | Create predictive alert |
| `/api/v1/ml/exchange/alerts` | GET | List predictive alerts |

### 2.5 Model & Data Governance (9A + 8C)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ml-intelligence/*` | Various | Datasets, models, features |
| `/api/v1/prediction-records/*` | Various | List, get prediction records |
| `/api/v1/drift/*` | Various | Drift records, detection |

---

## 3. Frontend Gaps by Milestone

### 3.1 Phase 9A — Industrial Data Intelligence Foundation

**Backend:** prediction_records, data_drift_records, model registry extension  
**Frontend gap:** 100% — no frontend integration

Missing frontend capabilities:
- No dataset version browsing
- No model registry browsing
- No feature management
- No prediction record listing
- No drift monitoring view

### 3.2 Phase 9B — Material Quality Intelligence

**Backend:** material_quality_anomalies, anomaly_reviews, quality_reviews  
**Frontend gap:** 100% — no frontend integration

Missing frontend capabilities:
- No quality profile page
- No quality history view
- No quality consistency analysis
- No anomaly detection UI
- No anomaly review workflow
- No property prediction UI
- No prediction review workflow

### 3.3 Phase 9C — Supply & Demand Forecasting

**Backend:** forecast_records, forecast_accuracy  
**Frontend gap:** 100% — no frontend integration

Missing frontend capabilities:
- No forecast generation UI
- No forecast listing
- No forecast detail with staleness
- No supply-demand gap view
- No backtesting/accuracy view
- No stale forecast warnings

### 3.4 Phase 9D — Resource Recovery Intelligence

**Backend:** resource_recovery_opportunities, recommendation_reviews, processing_requirements  
**Frontend gap:** 100% — no frontend integration

Missing frontend capabilities:
- No material-to-application recommendation UI
- No alternative applications view
- No opportunity listing
- No opportunity detail
- No recommendation review workflow
- No processing requirements view

### 3.5 Phase 9E — Predictive Exchange Intelligence

**Backend:** exchange_opportunities, conversion_predictions, fulfilment_risk_assessments, cost_estimates, predictive_alerts  
**Frontend gap:** 100% — no frontend integration

Missing frontend capabilities:
- No predictive match ranking UI
- No listing conversion prediction
- No fulfilment risk assessment view
- No delivered cost estimation
- No opportunity explorer
- No predictive alerts view

---

## 4. Data Readiness and Display Requirements

Per the Phase 9 completion report, production data is limited:
- 10 material profiles, 37 observations
- 0 listings, 0 matches, 0 orders, 0 shipments
- 0 industrial applications

**Critical UI requirement:** The frontend must handle `data_sufficient: false` / `INSUFFICIENT_DATA` responses gracefully. It must:
- Show baseline estimates with explicit "baseline estimate, not trained prediction" labels
- Show insufficient-data states rather than fake data
- Show stale forecast warnings when forecast status is `STALE`
- Never present stale forecasts as current
- Never imply a prediction is a guaranteed outcome
- Display deterministic eligibility separately from model-based ranking

---

## 5. Frontend Integration Architecture

### 5.1 Service Layer

Create `src/features/intelligence/api.service.ts` with service functions for each Phase 9 API group:

```
qualityService    → /api/v1/ml/materials/*, /api/v1/anomalies/*, /api/v1/predictions/*
forecastingService → /api/v1/ml/forecasts/*, /api/v1/drift/*
recoveryService   → /api/v1/ml/recommendations/*
predictiveService → /api/v1/ml/exchange/*
governanceService → /api/v1/ml-intelligence/*, /api/v1/prediction-records/*
```

All services use the existing `apiClient` (with auth refresh handling intact). No new backend functionality needed.

### 5.2 Hooks Layer

Create TanStack Query hooks in `src/features/intelligence/hooks.ts`:
- `useQualityProfile(materialId)`
- `useQualityHistory(materialId)`
- `useQualityConsistency(materialId)`
- `useAnomalies(materialId)`
- `useDetectAnomalies(materialId)`
- `useReviewAnomaly(anomalyId)`
- `usePredictProperties(materialId)`
- `useForecasts()`
- `useForecastDetail(forecastId)`
- `useSupplyDemandGap()`
- `useRecoveryOpportunities()`
- `useRecoveryOpportunity(id)`
- `useReviewOpportunity(id)`
- `usePredictiveOpportunities()`
- `usePredictiveOpportunity(id)`
- `useConversionPrediction(listingId)`
- `useFulfilmentRisk(entityType, entityId)`
- `useCostEstimate(params)`
- `usePredictiveAlerts()`
- `useModelRegistry()`
- `usePredictionRecords()`
- `useDriftRecords()`

### 5.3 Pages to Create

| Page | Route | Milestone | Roles |
|------|-------|-----------|-------|
| MaterialDetailPage (with quality tab) | `/resources/materials/:materialId` | 9B | All |
| MaterialQualityPage | `/intelligence/quality` | 9B | ADMIN, ANALYST |
| SupplyDemandForecastPage | `/intelligence/forecasting` | 9C | ADMIN, ANALYST |
| ResourceRecoveryPage | `/intelligence/recovery` | 9D | ADMIN, ANALYST |
| PredictiveExchangePage | `/intelligence/predictive` | 9E | ADMIN, ANALYST |
| ModelGovernancePage | `/intelligence/governance` | 9A+8C | ADMIN |
| OpportunitiesPage | `/exchange/opportunities` | 9D+9E | All |
| OpportunityDetailPage | `/exchange/opportunities/:id` | 9D+9E | All |
| ListingDetailPage (enhanced with predictive tabs) | `/exchange/listings/:listingId` | 9E | All |
| OrderDetailsPage (enhanced with risk/cost) | `/transactions/orders/:orderId` | 9E | OPERATOR+ |

### 5.4 Components to Create

| Component | Purpose | Milestone |
|-----------|---------|-----------|
| `PredictionConfidence` | Confidence + uncertainty display | 9B-9E |
| `DataProvenanceLabel` | Source, extraction version, confidence | 9B |
| `QualityStatusBadge` | Quality state badge | 9B |
| `AnomalySeverityBadge` | Anomaly severity | 9B |
| `StaleDataWarning` | Stale/insufficient data warning | 9C-9E |
| `DeterministicVsPredictedBadge` | Distinguish deterministic vs model-based | 9E |
| `QualityChart` | Quality history/reliability chart | 9B |
| `ForecastChart` | Forecast with confidence intervals | 9C |
| `RecoveryRecommendationCard` | Recovery opportunity card | 9D |
| `PredictiveOpportunityCard` | Predictive opportunity card | 9E |

---

## 6. Contextual Integration Points

Intelligence must not be isolated. Integration points:

| Context | Intelligence Shown | Source API |
|---------|-------------------|------------|
| Material Detail page | Quality profile, anomalies, predictions, consistency | `/ml/materials/{id}/quality-profile`, `/anomalies`, `/predictions` |
| Material Detail → Quality tab | Full quality intelligence | All 9B endpoints |
| Listing Detail page | Conversion prediction, fulfilment risk, cost estimate | `/ml/exchange/listings/{id}/conversion-prediction`, `/cost-estimate` |
| Order Detail page | Fulfilment risk, cost estimate | `/ml/exchange/orders/{id}/fulfilment-risk`, `/cost-estimate` |
| Shipment Detail page | Fulfilment risk | `/ml/exchange/shipments/{id}/fulfilment-risk` |
| Exchange Opportunities | Recovery recommendations, predictive ranking | `/ml/recommendations/opportunities`, `/ml/exchange/opportunities` |
| Match Detail | Predictive ranking explanation | `/ml/exchange/matches/rank` |

---

## 7. Role-Based Access for Phase 9

| Section | ADMIN | ANALYST | OPERATOR | VIEWER |
|---------|-------|---------|----------|--------|
| Quality Intelligence | ✅ | ✅ | Read-only | Read-only |
| Forecasting | ✅ | ✅ | Read-only | Read-only |
| Resource Recovery | ✅ | ✅ | Read-only | Read-only |
| Predictive Exchange | ✅ | ✅ | Read-only | Read-only |
| Model Governance | ✅ | ❌ | ❌ | ❌ |

Model & Data Governance is ADMIN-only — internal ML engineering controls not exposed to ordinary users.

---

## 8. Data Absence Handling

The frontend must handle these states for all Phase 9 features:

| State | Backend Signal | Frontend Display |
|-------|---------------|------------------|
| Insufficient data | `data_sufficient: false`, `INSUFFICIENT_DATA` | "Insufficient data for trained prediction — showing baseline estimate" |
| Stale forecast | `status: STALE` | Stale warning banner, show last known value with timestamp |
| Baseline only | Model not trained | "Baseline estimate (statistical, not ML-trained)" |
| No opportunities | Empty array | Empty state with explanation |
| No anomalies | Empty array | "No anomalies detected" |

---

## 9. No Backend Changes Required

All 50+ Phase 9 API endpoints are implemented and functional. The frontend integration requires:
- New frontend service functions consuming existing endpoints
- New TanStack Query hooks
- New React pages and components
- New routes in router.tsx
- New navigation entries in navigation.ts

No backend corrections or new API endpoints are needed.

---

## 10. Integration Checklist

- [ ] Create `src/features/intelligence/api.service.ts`
- [ ] Create `src/features/intelligence/hooks.ts`
- [ ] Create shared components (PredictionConfidence, DataProvenanceLabel, QualityStatusBadge, AnomalySeverityBadge, StaleDataWarning, DeterministicVsPredictedBadge)
- [ ] Create MaterialDetailPage with quality tab
- [ ] Create MaterialQualityPage (`/intelligence/quality`)
- [ ] Create SupplyDemandForecastPage (`/intelligence/forecasting`)
- [ ] Create ResourceRecoveryPage (`/intelligence/recovery`)
- [ ] Create PredictiveExchangePage (`/intelligence/predictive`)
- [ ] Create ModelGovernancePage (`/intelligence/governance`, ADMIN only)
- [ ] Create OpportunitiesPage (`/exchange/opportunities`)
- [ ] Create OpportunityDetailPage (`/exchange/opportunities/:id`)
- [ ] Enhance ListingDetailPage with predictive tabs
- [ ] Enhance OrderDetailsPage with risk/cost
- [ ] Add routes to router.tsx
- [ ] Add navigation entries to navigation.ts
- [ ] Add TypeScript types for Phase 9 responses
- [ ] Add tests for new pages and hooks
- [ ] Run lint, typecheck, test, build
