# CIRCUIT Phase 4 — End-of-phase report

**Status:** Phase 4 complete (explainable supply-demand matching engine), all work on one
uncommitted branch on top of pre-existing uncommitted Phase 2/3 changes. No phase 5 work has
begun; explicit approval is required before starting the next phase.

---

## 1. Implemented functionality

Modules A–H of the explainable, deterministic supply-demand matching engine:

- **Module A (eligibility):** `eligibility.py` — 9 deterministic pre-scoring checks
  (organisation verification, listing validity, material concept/profile compatibility, facility
  verification, mandatory permits from the demand listing, quantity sufficiency with
  TONNE↔KG-only conversion, availability cadence, identified application, optional geographic
  filter). Failures exclude candidates; missing technical info → REVIEW_REQUIRED, never pass.
- **Module B (suitability reuse):** `SuitabilityService.assess_for_match` and
  `evaluate_demand_properties` in `suitability_service.py` reuse the existing engine's private
  helpers (`_evaluate_requirement`, `_compute_overall`, `_find_best_observation`,
  `assess_comparability`) on transient objects; nothing is written to historical assessments.
  `suitability_adapter.py` adds standards/edition governance inspection, mandatory-evidence
  accessibility checks (EvidenceAccessGrant-aware), buyer property requirement evaluation, and
  a full provenance snapshot (`match_results.suitability_summary`).
- **Module C (ranking):** `ranking.py` — ranks eligible candidates only with
  `S = Σ (wᵢ/Σw_active) × componentᵢ × 100` over documented, versioned weights from
  `match_scoring_configs`; min-max normalisation within the cohort; weight renormalisation when
  cost/distance unavailable; deterministic UUID tie-break. Seeded immutable baseline
  `phase4.default.v1` (evidence 0.20, quality 0.20, cost 0.20, distance 0.15, quantity 0.10,
  timing 0.10, delivery_constraints 0.05; assumptions `timing_ideal_lead_days: 30`,
  `run_ttl_hours: 24`). No hardcoded undocumented weights.
- **Module D (delivered cost):** `cost.py` — material + freight + handling + taxes − supplier
  contribution; every component stored separately with CONFIRMED/ESTIMATED/UNESTIMATED status;
  assumptions from org-owned profiles or inline snapshots; currency must match the listing; no
  FX or density conversions invented; exact total only when all components present.
- **Module E (explainable results):** `matching_service.py` serialises full explainable results
  (listings, material profile, suitability summary, eligibility, score, components, reasons with
  BOTH/BUYER_ONLY visibility tags, missing information, cost, distance, evidence inspector,
  timestamp, source fingerprint).
- **Module F (history):** `matching_service.py` — append-only runs/results; runs expire after
  `run_ttl_hours` (COMPLETED→EXPIRED, audited); invalidation marks runs/results INVALIDATED with
  reason (never overwrites); `re-evaluation-check` recomputes input fingerprints and flags stale
  runs; `re-evaluate` invalidates stale runs and creates linked `REEVALUATION` runs with
  `supersedes_run_id`, preserving the scoring config version and exact cost assumptions.
- **Module G (interface):** FastAPI router `endpoints/matching.py` + frontend pages under
  `frontend/src/features/matching/` (dashboard, recommended matches, match details, run details,
  comparison, history) with quote/save/dismiss/compare actions, wired to real endpoints, no
  decorative buttons, no mock data in production workflows.
- **Module H (geospatial):** `geospatial.py` — PostGIS `ST_Distance`/`ST_DWithin` on generated
  `geography(Point,4326)` columns, GiST indexes; straight-line only, explicitly labelled,
  `road_distance_km`/`travel_time_minutes` null; seller responses restrict buyer coordinates
  (`RESTRICTED`); nearby-supply discovery endpoint.

## 2. Modified files (backend)

- `backend/app/api/v1/router.py` — registered `matching.router`
- `backend/app/api/v1/endpoints/matching.py` — NEW router (Phase 4 endpoints)
- `backend/app/models/listing.py` — added `PriceBasis` enum; `price_basis` column on
  `supply_listings`; `delivery_location_id` FK column on `demand_listings`
- `backend/app/models/__init__.py` — export `PriceBass`/`PriceBasis` and matching models
- `backend/app/models/matching.py` — NEW: DeliveryLocation, MatchScoringConfig,
  MatchCostAssumptionProfile, MatchRun, MatchResult, MatchDecision + enums
- `backend/app/services/listing_service.py` — create/update supply & demand listings handle
  `price_basis`/`delivery_location_id` with org ownership validation
- `backend/app/schemas/listing.py` — `price_basis`/`delivery_location_id` fields on create/update
  schemas
- `backend/app/modules/material_intelligence/services/suitability_service.py` — additive
  `SuitabilityEvaluation` dataclass, `assess_for_match`, `evaluate_demand_properties` (no
  writes to historical assessments)
- `backend/alembic/env.py` — imports matching models; `_compare_type`/`_compare_server_default`
  skip generated geography columns
- `backend/app/tests/test_migrations.py` — head `0016_explainable_matching`; 6 new tables

## 3. New files (backend)

- `backend/alembic/versions/0016_explainable_matching.py` — additive migration: delivery
  locations, generated geography column, `price_basis`/`delivery_location_id` columns, scoring
  configs, cost assumption profiles, match runs/results/decisions, RLS policies, seeded
  `phase4.default.v1`
- `backend/app/db/geography.py` — `GEOGRAPHY_EXPRESSION`, `GeographyPoint` custom type
- `backend/app/modules/matching/__init__.py`, `config.py`, `cost.py`, `eligibility.py`,
  `explanations.py`, `geospatial.py`, `ranking.py`, `units.py`,
  `suitability_adapter.py`, `matching_service.py`,
  `repositories/__init__.py`, `repositories/matching_repository.py`
- `backend/app/schemas/matching.py` — request/response schemas for all matching endpoints
- `backend/app/tests/test_matching_engine.py` — 7 deterministic engineer-approved sample-case
  tests (fly ash → cement: eligible ranking & cost breakdown, review-required for missing
  application, seller redaction, history/invalidation/re-evaluation, decisions & tenant
  isolation, geographic filter & delivery-location CRUD, expired permit & revoked evidence)

## 4. New files (frontend)

- `frontend/src/types/matching.ts`
- `frontend/src/services/matching.service.ts`
- `frontend/src/services/matching.service.test.ts`
- `frontend/src/hooks/useMatching.ts`
- `frontend/src/features/matching/MatchDashboardPage.tsx`
- `frontend/src/features/matching/MatchRunPage.tsx`
- `frontend/src/features/matching/MatchDetailsPage.tsx`
- `frontend/src/features/matching/MatchComparisonPage.tsx`
- `frontend/src/features/matching/MatchHistoryPage.tsx`
- `frontend/src/features/matching/RecommendedMatchesPage.tsx`

## 5. Modified files (frontend)

- `frontend/src/app/router.tsx` — lazy imports + `/matches/*` routes (dashboard, recommended,
  compare, history, runs/:id, results/:id)
- `frontend/src/app/navigation.ts` — Matching nav section

## 6. DB migrations

- `0016_explainable_matching.py` (additive; applied to dev DB via `alembic upgrade head`)
- `alembic check`: zero drift for all Phase 4 tables/indexes/constraints; remaining drift is
  pre-existing from earlier phases (confirmed none relates to match_* / delivery_locations /
  price_basis / geography objects)

## 7. API endpoints added

`POST /matches/run`, `GET /matches/runs`, `GET /matches/runs/{run_id}`,
`POST /matches/runs/{run_id}/invalidate`, `GET /matches/re-evaluation-check`,
`POST /matches/re-evaluate`, `GET /matches/recommended`, `GET /matches/results/{result_id}`,
`GET /matches/compare`, `POST /matches/results/{result_id}/decisions`,
`GET /matches/results/{result_id}/decisions`, `GET /matches/delivery-locations`,
`POST /matches/delivery-locations`, `PATCH /matches/delivery-locations/{id}`,
`GET /matches/nearby-supply`, `GET /matches/cost-assumption-profiles`,
`POST /matches/cost-assumption-profiles`, `GET /matches/scoring-configs`,
`POST /matches/scoring-configs`

Permissions: read endpoints for any authenticated user (tenant-scoped); write/match-run endpoints
for ADMIN/ANALYST/OPERATOR; scoring-config creation ADMIN only. All sensitive operations audited.
Every endpoint has Pydantic v2 validation (`extra="forbid"`), response schemas, role-based
permissions and tests.

## 8. Frontend routes/components

- `/matches` — Match Dashboard (run form, recent runs, re-evaluation check + re-evaluate)
- `/matches/recommended` — Recommended Matches (eligible ranked table, score breakdown,
  min-score filter, save/dismiss/quote actions)
- `/matches/results/:id` — Match Details (reasons, suitability table, cost breakdown, distance,
  evidence inspector, decisions)
- `/matches/runs/:id` — Match Run page (inputs, counts, results)
- `/matches/compare` — Side-by-side comparison (2–4 eligible results; ineligible rejected)
- `/matches/history` — Match History (append-only runs, invalidation action)

All components wired to real backend endpoints via `matchingService` + TanStack Query; no mock
data in production workflows.

## 9. Tests executed and results

Backend: `cd backend && .venv/bin/pytest -q` → **435 passed, 3 skipped** (428 baseline +
7 new Phase 4 tests in `test_matching_engine.py`). `ruff check` clean for all new/modified
files (only pre-existing repo-wide B008 style instances remain; one matching file has a
B008 consistent with existing listing endpoints). `alembic check` shows zero Phase 4 drift.

Frontend: `npm run test` → **40 passed** (31 baseline + 9 new service tests). `tsc --noEmit`
clean; `eslint --max-warnings 0` clean; `npm run build` succeeds.

## 10. Security implications

- Tenant isolation: all matching tables RLS-scoped by `organisation_id`; read endpoints return
  `404` for cross-organisation access; run creation restricted to own-side listing ownership.
- Seller visibility: buyer identity, `intended_application_id`, buyer permits/specifications,
  exact delivery coordinates and buyer evidence are redacted; seller distance reported as
  RESTRICTED.
- Evidence access for matching requires buyer-owned documents or active non-revoked,
  non-expired `EvidenceAccessGrant`s; mandatory inaccessible/invalid evidence → INELIGIBLE.
- No undocumented weights, rates or thresholds: scoring weights/config versions stored;
  cost assumptions org-supplied; geospatial straight-line only and labelled.
- Sensitive operations (run create/invalidate/re-evaluate, decisions, delivery locations, cost
  profiles, scoring configs) audited via `record_audit_event`.
- RLS is not FORCED (pre-existing architecture decision; requires a separate non-owner runtime
  role before FORCE RLS can be enabled safely — documented in ARCHITECTURE.md limitations).

## 11. Known limitations

- Distance is straight-line (great-circle) only; road distance/travel time remain null and are
  never presented as freight route distance.
- Quantity conversion supports TONNE↔KG only; no density/packaging conversions are invented
  (other units → unestimated with explicit reason).
- RLS not FORCE-applied (pre-existing; documented in ARCHITECTURE.md §9).
- B008 ruff instances in listing endpoints are pre-existing repo-wide style; one matching
  endpoint follows the same `Query()`-default pattern for consistency.
- Frontend bundle chunk-size warning is pre-existing (documented in ARCHITECTURE.md §9).

## 12. Remaining work (before Phase 5)

- None identified for Phase 4 completion. Phase 5 work must not begin without explicit approval.

## 13. Git commit recommendation

All work is uncommitted on top of pre-existing uncommitted Phase 2/3 changes. Recommended
single commit:

```
backend/app/modules/matching/            (new matching engine)
backend/app/schemas/matching.py          (new schemas)
backend/app/models/matching.py           (new models)
backend/app/models/listing.py            (price_basis, delivery_location_id)
backend/app/models/__init__.py
backend/app/services/listing_service.py
backend/app/modules/material_intelligence/services/suitability_service.py
backend/alembic/versions/0016_explainable_matching.py
backend/app/db/geography.py
backend/alembic/env.py
backend/app/tests/test_migrations.py
backend/app/tests/test_matching_engine.py
backend/app/api/v1/endpoints/matching.py
backend/app/api/v1/router.py
frontend/src/features/matching/          (new UI)
frontend/src/services/matching.service.ts (+ test)
frontend/src/hooks/useMatching.ts
frontend/src/types/matching.ts
frontend/src/app/router.tsx
frontend/src/app/navigation.ts
docs/MATCHING_ENGINE.md
docs/PHASE4_END_OF_PHASE_REPORT.md
docs/ARCHITECTURE.md, docs/DATABASE_SCHEMA.md, docs/API_CONTRACTS.md,
docs/SECURITY.md, docs/ROADMAP.md
```

Commit message suggestion:

```
feat(phase4): explainable supply-demand matching engine

Implement CIRCUIT Phase 4: deterministic, explainable matching of verified
supply to verified demand (Modules A-H).

- Module A: pre-scoring eligibility (organisations, listings, concepts,
  permits, quantity, availability, suitability, evidence, geographic filter)
- Module B: suitability via the existing shared engine (no independent
  implementation); standards/edition inspection; preserved provenance
- Module C: ranking of eligible candidates with versioned documented weights
- Module D: delivered cost with separately stored estimated/confirmed components
- Module E: explainable results (reasons, missing info, cost, distance,
  evidence inspector)
- Module F: append-only match history, TTL expiration, invalidation and
  change-triggered re-evaluation (never overwrites)
- Module G: matching dashboard, recommended matches, details, comparison,
  suitability panel, cost breakdown, evidence inspector, history
- Module H: PostGIS straight-line distance and geographic filtering, always
  labelled as non-freight-route distance

Adds migration 0016_explainable_matching (additive), 7 backend sample-case
tests, frontend matching pages wired to real endpoints, and architecture
docs (MATCHING_ENGINE.md, ARCHITECTURE.md, DATABASE_SCHEMA.md,
API_CONTRACTS.md, SECURITY.md, ROADMAP.md).

Backend: 435 passed, 3 skipped. Frontend: 40 passed, tsc/eslint clean,
build succeeds. alembic check: zero Phase 4 drift.
```

Do not begin the next phase without explicit approval.