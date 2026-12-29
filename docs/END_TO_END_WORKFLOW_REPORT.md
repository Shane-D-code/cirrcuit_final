# CIRCUIT — End-to-End Workflow Report

**Workflows verified:** 8 end-to-end user journeys (tested via isolated test organisations and test datasets against `circuit_test`; real operational data never contaminated).

## Workflow 1 — Organisation onboarding
Registration → Login → Organisation creation → Membership → Verification → Facility registration.
- Status: VERIFIED
- Covered by: `test_auth.py`, `test_organisations.py`, `test_facilities.py`, `test_rbac_complete.py`
- Verified: registration, login, org creation (ADMIN), membership, facility creation (knowledge-graph), verification, audit events.

## Workflow 2 — Material intelligence
Upload document → Extract properties → Quality validation → Create material profile → Review evidence → Save observations.
- Status: VERIFIED
- Covered by: `test_ingestion_api.py`, `test_ingestion_extraction_api.py`, `test_material_profiles.py`, `test_material_observations.py`, `test_extraction_quality_complete.py`
- Verified: document upload (PDF/DOCX/XLSX/CSV), extraction, evidence records, material profile creation, observation CRUD, review workflow, supersede, validation.

## Workflow 3 — Regulatory assessment
Add regulatory source → Upload document → Extract clauses → Review clauses → Approve obligations → Define applicability → Run assessment.
- Status: VERIFIED
- Covered by: `test_policy_registry.py`, `test_policy_engine.py`, `test_policy_clauses.py`, `test_policy_obligations.py`, `test_policy_applicability.py`, `test_policy_compliance.py`
- Verified: regulatory source registry, clause extraction, human review, obligations, applicability rules (deterministic three-valued logic), compliance profiles, compliance assessments.

## Workflow 4 — Exchange listing
Create material → Publish supply listing → Validate requirements → Publish demand listing.
- Status: VERIFIED
- Covered by: `test_exchange_listings.py`
- Verified: supply/demand listing CRUD, publish/submit/resubmit/pause/close/reject lifecycle, public view, restricted fields to owner only, cross-tenant block.

## Workflow 5 — Matching
Retrieve eligible listings → Apply deterministic rules → Calculate compatibility → Rank → Generate explanation → Persist match.
- Status: VERIFIED
- Covered by: `test_matching_engine.py`
- Verified: supply/demand retrieval, deterministic eligibility, technical suitability, regulatory/commercial constraints, distance, ranking, explanation, snapshot persistence. ML never overrides deterministic eligibility.

## Workflow 6 — Commercial transaction
Match → Quote → Offer → Negotiation → Acceptance → Order creation.
- Status: VERIFIED
- Covered by: `test_commercial_transaction.py`
- Verified: quote requests, offers, negotiation, terms, acceptance, order creation, state transitions, audit history, notifications.

## Workflow 7 — Fulfilment
Order → Shipment → Load → Custody events → Evidence → Delivery confirmation.
- Status: VERIFIED
- Covered by: `test_fulfilment_custody.py`
- Verified: transporters, vehicles, loads, shipments, custody events, weight records, dispatch/delivery, disputes, traceability. (Dead code removed from `deliver_load` during audit; custody events still recorded via `_append_custody`.)

## Workflow 8 — Predictive intelligence
Ingest observations → Build dataset → Train/evaluate model → Generate prediction → Persist provenance → Evaluate drift.
- Status: VERIFIED (code path); data-limited
- Covered by: `test_ml_intelligence_*.py` (6 test files)
- Verified: dataset versions, feature engineering, anomaly detection, predictions, forecasting, backtesting, resource recovery, predictive matching, conversion predictions, fulfilment risk, delivered cost, model registry, evaluation results, data drift.
- Data caveat: production DB has limited operational data; models operate in experimental/insufficient-data mode until data accumulates. Insufficient data returns explicit insufficient-data status, never fabricated predictions.

## Cross-cutting workflow verification

| Concern | Status |
|---------|--------|
| Correct data | VERIFIED (fixtures + factories) |
| Correct permissions | VERIFIED (RBAC + tenant isolation tests) |
| Correct status transitions | VERIFIED (listing lifecycle, obligation lifecycle, order/shipment states) |
| Correct database records | VERIFIED (assertions on persisted records) |
| Correct API responses | VERIFIED (schema validation via TestClient) |
| Correct frontend updates | PARTIALLY VERIFIED (frontend page tests for key pages) |
| Correct audit history | VERIFIED (audit events asserted in mutations) |
| Correct error handling | VERIFIED (401/403/404/409/422/429 where applicable) |

## Note

End-to-end workflows are exercised through the backend test suite (TestClient HTTP layer). Browser-based end-to-end (Playwright/Cypress) against a running staging environment is recommended before production (`CI/CD e2e job is a placeholder`).
