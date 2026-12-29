# CIRCUIT Phase 4 — Explainable Supply-Demand Matching Engine

**Status:** implemented (Batch 05 / Phase 4)
**Scope:** Deterministic, explainable matching of verified industrial material supply to verified
industrial demand, integrating Material Intelligence (Phase 2/3), verified evidence, suitability
assessments, supply/demand listings, organisation verification, facility/permit data, geospatial
information (PostGIS) and a versioned commercial scoring model.

**The fly ash → cement workflow:** fly ash from thermal power plants is characterised (e.g. SiO2
content), matched against cement blending applications, ranked commercially and presented with a
fully auditable trail. No LLM participates in technical eligibility or commercial ranking.

---

## 1. Requirements coverage

| Module | Requirement | Location |
|--------|-------------|----------|
| A | Eligibility filtering before scoring: verified organisations, valid listings, compatible material concepts, mandatory permits, quantity, availability, mandatory suitability, mandatory evidence, missing technical info → review not pass | `backend/app/modules/matching/eligibility.py` |
| B | Reuse `SuitabilityService` via additive `assess_for_match` + `evaluate_demand_properties`; no independent suitability implementation; standards/edition inspection; preserved provenance | `backend/app/modules/material_intelligence/services/suitability_service.py`, `backend/app/modules/matching/suitability_adapter.py` |
| C | Commercial ranking of eligible candidates only; documented versioned weights; min-max normalisation; weight renormalisation when components unavailable | `backend/app/modules/matching/config.py`, `backend/app/modules/matching/ranking.py` |
| D | Delivered cost = material + freight + handling + taxes − supplier contribution; components stored separately; estimated vs confirmed distinguished; no invented rates | `backend/app/modules/matching/cost.py` |
| E | Explainable results: listings, material profile, suitability, eligibility, score, components, reasons, missing info, cost, distance, timestamp | `backend/app/modules/matching/matching_service.py` |
| F | Append-only match history: runs, results, versions, scoring config version, assessment version, invalidation, re-evaluation with `supersedes_run_id`, never overwrite | `backend/app/modules/matching/matching_service.py` |
| G | Matching interface: dashboard, recommended matches, details, comparison, suitability panel, cost breakdown, evidence inspector, history; actions: quote/save/dismiss/compare | `frontend/src/features/matching/*`, `frontend/src/app/router.tsx` |
| H | PostGIS geospatial: facility and delivery-location storage, straight-line distance queries, geographic filtering, nearby discovery; straight-line explicitly labelled, never presented as freight route | `backend/app/modules/matching/geospatial.py`, `backend/app/modules/matching/matching_service.py` |

---

## 2. Module A — Deterministic eligibility filtering (pre-scoring)

Run for every (supply, demand) candidate pair before any commercial scoring. A candidate is
**INELIGIBLE** if any check fails; **REVIEW_REQUIRED** if any check fails only as "missing
information"; otherwise **ELIGIBLE**. Missing technical information is never treated as an automatic
pass.

Checks (in order):

1. `ORGANISATION_VERIFIED` — both supplying and buying organisations active + verification status
   `VERIFIED`.
2. `LISTING_VALIDITY` — both listings `PUBLISHED`, not expired, date and quantity bounds consistent.
3. `MATERIAL_CONCEPT_COMPATIBILITY` — same material concept, concept lifecycle `ACTIVE`, profile
   `ACTIVE`, profile refers to the same concept.
4. `FACILITY_VERIFIED` — supplying facility verified.
5. `PERMITS_PRESENT` — every permit type named in `demand.required_permits_or_compliance` has an
   `APPROVED`, non-expired permit on the supplying organisation/facility. Permit types come from the
   demand listing; no permit types are invented.
6. `QUANTITY_SUFFICIENT` — demand required quantity convertible to the supply unit (TONNE↔KG only;
   no density/packaging conversions invented) and ≤ available quantity, ≥ minimum order quantity,
   within demand min/max bounds.
7. `AVAILABILITY_COMPATIBLE` — supply availability date not after target delivery date; cadence
   compatible (exact match, or recurring supply vs one-off demand).
8. `APPLICATION_IDENTIFIED` — demand references an intended application; otherwise
   `REVIEW_REQUIRED` (missing technical context).
9. `GEOGRAPHIC_FILTER` — when `max_distance_km` is set, PostGIS straight-line distance must exist
   and be within the radius (buyer perspective only).

All checks, reasons and pass/fail status are stored in `match_results.eligibility_checks`.

---

## 3. Module B — Suitability via the shared engine (no independent implementation)

`SuitabilityService.assess_for_match` calls the exact same private helpers
(`_evaluate_requirement`, `_compute_overall`, `_find_best_observation`, `assess_comparability`,
`_determine_outcome`) used by `evaluate_assessment`. Results are transient: nothing is written to
`material_application_suitability`, and historical assessments are never mutated by match runs.

Per candidate the adapter records:

- overall outcome/score, fingerprint of the requirement evaluations (change detection input),
- per-requirement outcomes with observation, comparability grade, measured value, rationale,
- mandatory requirement failures → INELIGIBLE; evidence missing / technical review → REVIEW_REQUIRED,
- standards/edition inspection for mandatory requirements linked to `standard_clause_id`:
  edition status ∈ {VERIFIED, PUBLISHED}, standard verification = verified, clause verified,
  effective date not in future, withdrawal date not passed. Non-active provenance → REVIEW_REQUIRED,
  never a pass.
- evidence accessibility for mandatory requirement observations and buyer-specified properties:
  evidence record exists, linked document `ACTIVE`, and (buyer-owned or active non-revoked,
  non-expired `EvidenceAccessGrant` to the buyer organisation). Inaccessible/invalid mandatory
  evidence → INELIGIBLE.
- demand-specific `required_material_properties` evaluated through `evaluate_demand_properties`
  (shared comparability + bounds logic on transient requirement objects).

The full provenance snapshot is stored in `match_results.suitability_summary`; seller responses are
redacted (application identity, buyer property requirements removed).

---

## 4. Module C — Commercial ranking of eligible candidates

Only candidates with `ELIGIBILITY_STATUS = ELIGIBLE` are ranked. INELIGIBLE and REVIEW_REQUIRED
candidates get `rank = NULL`, `ranking_score = NULL`, `ranking_components = NULL`.

Components (all normalised to [0, 1]):

| Component | Normalisation | Explanation |
|-----------|---------------|-------------|
| Evidence (E) | fraction of requirements with SATISFIED outcome and linked evidence | shared suitability evidence |
| Quality (Q) | 0.6 × overall suitability score/100 + 0.4 × buyer property satisfaction | shared engine + buyer specs |
| Cost (C) | min-max of delivered cost total within eligible cohort (lower = higher) | Module D |
| Distance (D) | min-max of PostGIS straight-line km within cohort (shorter = higher) | Module H |
| Quantity (q) | min(1, required / available) | Module A |
| Timing (T) | 0.5 + 0.5 × clamp(days before target / ideal lead, 0, 1) | docs assumption |
| Delivery constraints (Qf) | cadence compatibility score | Module A |

Score:

```
S = 100 × Σ (wᵢ / Σw_active) × componentᵢ   over available components
```

Weights come from `match_scoring_configs` (versioned, immutable). The seeded baseline is
`phase4.default.v1`:

- evidence 0.20, quality 0.20, cost 0.20, distance 0.15, quantity 0.10, timing 0.10,
  delivery_constraints 0.05
- assumptions: `timing_ideal_lead_days: 30`, `run_ttl_hours: 24`

Cost or distance components drop out (with remaining weights renormalised) when their value is
unavailable (e.g. seller perspective hides buyer coordinates → distance unavailable → cost freight
unavailable). Unavailable components are listed in `ranking_components.unavailable_components` with
`weighted_points = null`.

Tie-break order: descending score, then supply listing id, then demand listing id (UUID string) —
fully deterministic.

Weights assumptions are documented in the config row; no hardcoded undocumented weights exist in
engine logic. New config versions are inserted (never overwritten); runs reference the exact version
used.

---

## 5. Module D — Delivered cost

Formula:

```
Delivered Cost = Material Cost + Freight + Handling + Taxes − Supplier Contribution
```

Each component is stored separately in `match_results.delivered_cost` with a status of
`CONFIRMED`, `ESTIMATED` or `UNESTIMATED`:

- Material cost: from supply listing asking price and `price_basis` (PER_TONNE or TOTAL);
  `CONFIRMED` when `pricing_type = FIXED`, otherwise `ESTIMATED`.
- Freight: `freight_rate_per_tonne_km × quantity_tonnes × straight-line distance km`; `ESTIMATED`,
  requires distance and assumptions. Straight-line distance is never a freight route.
- Handling: `handling_cost_per_tonne × quantity_tonnes`; `ESTIMATED`.
- Taxes: `tax_rate_percent × (freight + handling)`; `ESTIMATED`, requires freight (taxable base
  must be complete).
- Supplier contribution: `supplier_contribution_per_tonne × quantity_tonnes`; `CONFIRMED` only when
  explicitly confirmed, otherwise `ESTIMATED`.

`delivered_cost_total` is the exact sum of the components and is `null` unless every component is
present. `status` is `COMPLETE`/`PARTIAL_ESTIMATE`/`UNESTIMATED`; `confidence` is `CONFIRMED` only
when all five components are confirmed.

Assumptions come from either an organisation-owned `match_cost_assumption_profile` or an explicit
inline request snapshot. Currency must match the supply listing; no FX conversion is invented.
Quantity units convert to tonnes only for TONNE↔KG; other units yield `UNESTIMATED` with an explicit
reason. The assumptions snapshot, estimate timestamp and formula are stored with every result so
costs are independently inspectable and reproducible.

Seller perspective: buyer delivery coordinates are restricted, so distance/freight/taxes are not
computed for the seller (distance estimate marked `RESTRICTED`).

---

## 6. Module H — Geospatial intelligence (PostGIS)

PostGIS is provisioned out-of-band. `facilities.location_geography` and
`delivery_locations.location_geography` are generated `geography(Point,4326)` columns from
latitude/longitude, with GiST indexes. `alembic/env.py` skips geography-column drift comparison.

- `ST_Distance` between supplier facility and buyer delivery location → straight-line kilometres
  on the WGS84 spheroid.
- `ST_DWithin` for nearby published supply discovery within a radius.
- `road_distance_km` and `travel_time_minutes` remain `null` unless real road/travel data exists;
  they are never fabricated.
- Every distance payload carries `is_freight_route_distance: false` and a label stating it is a
  straight-line great-circle distance, not a freight route or travel-time estimate.
- Seller responses never include buyer delivery coordinates; distance is reported as `RESTRICTED`.

Geographic filtering (`max_distance_km`) uses straight-line distance only and is explicitly labelled.

---

## 7. Module E — Explainable match results

Every `match_result` stores:

- supply/demand listing snapshots (public fields; buyer perspective additionally sees the demand's
  restricted fields since it owns the listing; seller perspective sees only public demand fields),
- material profile snapshot (concept, profile, status),
- suitability summary with full assessment provenance (engine, application, version, assessed-at,
  per-requirement outcomes, standards inspection, buyer property outcomes),
- eligibility status and every eligibility check,
- ranking score, rank and ranking components (or null when not eligible),
- positive / negative / missing-information reasons with visibility tags,
- delivered cost breakdown (Module D),
- distance estimate (Module H),
- evidence inspector entries (access status per evidence record; buyer-specific entries redacted
  for sellers),
- `generated_at` timestamp, `source_fingerprint` (change-detection input).

Reasons are tagged `BOTH` or `BUYER_ONLY`; seller responses never show buyer application identity,
buyer property requirements, permits, exact delivery coordinates or buyer organisation identity.

---

## 8. Module F — Match history, expiration and re-evaluation

- Match runs are immutable snapshots: `match_version`, `scoring_config_version`,
  `assessment_fingerprint`, `input_fingerprint`, cost assumptions and filters are stored with the
  run. Results are never overwritten.
- Runs expire after `run_ttl_hours` from the active scoring config and transition
  `COMPLETED → EXPIRED` (audited, results untouched).
- Invalidating a run marks it `INVALIDATED` with a reason and timestamp; its results are marked
  accordingly. Runs/results are append-only.
- `re-evaluation-check` recomputes each recent run's `input_fingerprint` from the current state of
  its candidates (listings, evidence, suitability assessments, permits, cost assumptions,
  filters) and flags runs whose fingerprint changed as stale, with reasons.
- `re-evaluate` invalidates stale runs and creates new `trigger = REEVALUATION` runs with
  `supersedes_run_id`, preserving the original scoring config and exact cost assumptions; nothing
  is silently overwritten.
- All sensitive operations (run create/invalidate/re-evaluate, decisions, delivery locations, cost
  profiles, scoring configs) are audited via `record_audit_event`.

---

## 9. Acceptance criteria (verified by tests)

1. Technically ineligible candidates are excluded from ranking (`rank`/`score`/`components` null).
2. Missing evidence is identified in `missing_information` and the evidence inspector.
3. Every ranking is explainable via `ranking_components` with weights, normalised scores and
   weighted points.
4. Delivered cost components are independently inspectable and sum exactly to the total.
5. Match history is preserved; invalidated runs keep their results.
6. Changed evidence/listings/requirements/cost assumptions trigger stale-run detection and
   re-evaluation creates linked runs, never overwrites.
7. Buyers compare only technically eligible alternatives (`/matches/compare` rejects ineligible ids).
8. Sellers see relevant opportunities without restricted buyer information.

Backend determinism is covered by `backend/app/tests/test_matching_engine.py` (engine-approved
fly ash → cement sample cases). Frontend endpoints are wired to real backend routes; no mock data
is used in production workflows.

---

## 10. Determinism statement

Eligibility, suitability (via the shared engine), cost components and ranking are pure functions of
their stored inputs (listings, observations, permits, evidence grants, scoring config, cost
assumptions, geographic coordinates). Fingerprints stored on runs and results enable exact change
detection. No LLM, randomisation or undocumented threshold participates in eligibility or ranking.