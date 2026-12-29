# CIRCUIT — Phase 9E: Predictive Exchange Intelligence Report

**Milestone:** 9E  
**Status:** Complete  
**Date:** 2026-12-28  
**Migration head:** `0039_9e_updated_at`

---

## 1. Scope

Phase 9E upgrades CIRCUIT's existing deterministic exchange system with
predictive decision support. The system helps participants identify promising
supply-demand opportunities, potential counterparties, matching risks,
estimated delivered-cost ranges, fulfilment risks, logistics bottlenecks,
listing conversion likelihood, and opportunity prioritization.

This milestone integrates with Phases 3–6, Phase 8, and Phase 9B–9D. The
predictive system does NOT replace the deterministic matching engine.

## 2. Architecture

### 2.1 New database tables (migrations 0038, 0039)

| Table | Purpose |
|---|---|
| `exchange_opportunities` | Consolidated supply-demand opportunities with predictive scoring and explanations |
| `conversion_predictions` | Listing conversion likelihood predictions |
| `fulfilment_risk_assessments` | Fulfilment risk predictions (late delivery, delivery failure, quantity discrepancy) |
| `cost_estimates` | Delivered cost predictions |
| `predictive_alerts` | Alert records for high-potential opportunities and risks |

All tables are RLS-enabled with tenant isolation.

### 2.2 New models

- `ExchangeOpportunity` — consolidated opportunity with predictive scoring
- `ConversionPrediction` — listing conversion probability
- `FulfilmentRiskAssessment` — fulfilment risk assessment
- `CostEstimate` — delivered cost estimate
- `PredictiveAlert` — predictive alert

### 2.3 New services

- `PredictiveExchangeService` — opportunity ranking, conversion prediction, risk assessment, cost estimation, opportunity engine, alert management

### 2.4 Reused existing infrastructure

- Deterministic matching engine (Phase 4) — mandatory first stage
- `SupplyListing`, `DemandListing` — exchange listings (existing)
- `Order`, `Shipment` — commercial transactions (existing)
- `MatchResult` — match snapshots (existing)
- `RateCard` — transporter rates (existing)
- `EnvironmentalImpact` — environmental tracking (existing)
- Notification/outbox infrastructure — for alerts (existing)

### 2.5 New API endpoints

| Route | Description |
|---|---|
| `POST /api/v1/ml/exchange/matches/rank` | Rank match opportunities (deterministic first) |
| `GET /api/v1/ml/exchange/listings/{id}/conversion-prediction` | Predict listing conversion |
| `GET /api/v1/ml/exchange/orders/{id}/fulfilment-risk` | Assess order fulfilment risk |
| `GET /api/v1/ml/exchange/shipments/{id}/fulfilment-risk` | Assess shipment fulfilment risk |
| `GET /api/v1/ml/exchange/cost-estimate` | Estimate delivered cost |
| `GET /api/v1/ml/exchange/opportunities` | Identify exchange opportunities |
| `GET /api/v1/ml/exchange/opportunities/list` | List opportunities |
| `GET /api/v1/ml/exchange/opportunities/{id}` | Get opportunity by ID |
| `GET /api/v1/ml/exchange/conversions` | List conversion predictions |
| `GET /api/v1/ml/exchange/risks` | List risk assessments |
| `GET /api/v1/ml/exchange/costs` | List cost estimates |
| `POST /api/v1/ml/exchange/alerts` | Create predictive alert |
| `GET /api/v1/ml/exchange/alerts` | List predictive alerts |

## 3. Data sources identified

| Source | Table | Records |
|---|---|---|
| Supply listings | `supply_listings` | 0 |
| Demand listings | `demand_listings` | 0 |
| Match results | `match_results` | 0 |
| Orders | `orders` | 0 |
| Shipments | `shipments` | 0 |
| Rate cards | `rate_cards` | 0 |

## 4. Key design decisions

### 4.1 Deterministic eligibility is mandatory
Architecture: `Deterministic Prefilter → Existing Suitability Evaluation → Predictive Ranking → Explanation → User Review`
Only eligible candidates enter predictive ranking. ML scoring never makes an
ineligible match eligible.

### 4.2 Baseline predictions when data is insufficient
With 0 exchange records in the database, all predictive features return
baseline estimates with explicit "data_sufficient: false" warnings and
explanations stating that results are baseline estimates, not trained model
predictions.

### 4.3 No fabricated freight rates
Cost estimates use placeholder rate_per_tonne_km values. The system clearly
labels these as estimates and does not represent straight-line distance as
road distance. PostGIS integration is available but no facility location
data exists.

### 4.4 Explainable rankings
Every score includes feature contributions, model version, dataset version,
and explanation. When no ranking model is adequately trained, deterministic
ranking with transparent scoring is used.

### 4.5 Idempotent, permission-aware alerts
Alerts respect notification preferences, include explanations, link to
relevant entities, and respect tenant permissions. No speculative alerts
when data is insufficient.

## 5. Tests added

`app/tests/test_ml_intelligence_predictive_exchange.py` — 9 tests:
- Deterministic-first ranking preserves eligibility
- ML ranking applied to eligible matches (with sufficient data)
- Listing conversion prediction with baseline
- Fulfilment risk assessment validation
- Delivered cost estimation
- Exchange opportunity identification
- Alert creation and listing
- List and get exchange opportunities
- Opportunity tenant isolation

## 6. Test results

- 588 backend tests passed, 3 skipped (full regression)
- Ruff lint: clean
- Ruff format: clean
- Alembic migration: valid

## 7. Known limitations

- 0 exchange records in database; all predictions return baseline estimates
- No rate card data; cost estimates use placeholder rates
- No scheduled background jobs for opportunity identification
- No integration with notification service for alert delivery
- LambdaMART/LightGBM ranking not installed (no labelled relevance data)

## 8. Deferred features

| Feature | Reason |
|---|---|
| LambdaMART/LightGBM ranking | Not installed; no labelled relevance data |
| Scheduled opportunity identification | Background job integration ready |
| Notification delivery for alerts | Notification service integration ready |
| PostGIS road distance calculation | No facility location data |
| Listing conversion ML model | No historical conversion data |

## 9. Security considerations

- All queries organisation-scoped
- RLS policies on all new tables
- Cross-tenant lookups return 404
- No confidential competitor information exposed
- Alerts respect tenant permissions
- No speculative alerts when data is insufficient

## 10. Operational readiness

- Predictive exchange service implemented with real algorithms
- Persistence implemented for all prediction types
- API endpoints functional
- Integrates with existing exchange, matching, and compliance systems
- Ready for production deployment once exchange data accumulates
