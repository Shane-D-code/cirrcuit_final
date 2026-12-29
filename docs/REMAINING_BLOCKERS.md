# CIRCUIT — Remaining Blockers

**Purpose:** Track issues that prevent full production-readiness sign-off. Classified per the mission severity scale (CRITICAL / HIGH / MEDIUM / LOW).
**Status:** Open — none of these block the core workflows, but they must be resolved or formally accepted before a controlled industrial pilot.

---

## CRITICAL

None. All core workflows (onboarding, material intelligence, compliance, exchange, matching, commercial transactions, fulfilment, predictive intelligence) are exercised by the passing test suites.

---

## HIGH

| ID | Blocker | Detail | Required action |
|----|---------|--------|-----------------|
| H-01 | Backend lint gate fails in CI | 44 pre-existing `ruff check` errors remain in the newer modules (`ruff format` is clean). GitHub Actions `lint` job runs `ruff check .` and `ruff format --check`. | Run `ruff check --fix` (safe fixes) then manually resolve remaining F821/F841/F811/ISC004/B008/FURB192/SIM*/B017/S110/BLE001. Do **not** use `--unsafe-fixes`. |
| H-02 | Test-environment rate limits | `conftest.py` relaxes rate limits to 600/min for the test environment only. Production keeps `RATE_LIMIT_REGISTER_PER_MINUTE=3` (strict). | Confirm production rate limits are acceptable for legitimate onboarding bursts; document in operations runbook. |

---

## MEDIUM

| ID | Blocker | Detail | Required action |
|----|---------|--------|-----------------|
| M-01 | Duplicate `_append_custody` | Custody-event recording logic exists in two service classes (`ShipmentService`, `LoadService`) | Extract to a shared utility or have one class delegate to the other. |
| M-02 | Database-level RLS runtime role | Application-layer tenant isolation is enforced and tested; database-level Row-Level Security / `FORCE RLS` with the runtime database role has not been exercised against a staging PostgreSQL | Confirm RLS policy + role configuration on a disposable staging DB; document in `docs/DATABASE_INTEGRITY_REPORT.md`. |
| M-03 | ML prediction provenance on insufficient data | Predictions must return an explicit insufficient-data status (never fabricated). Verify every prediction endpoint enforces this. | Audit prediction services; add explicit insufficient-data assertions. |
| M-04 | Idempotency | Mutating endpoints (quotes, orders, shipments, listings) not explicitly tested for idempotent retries | Add idempotency-key tests for commercial/fulfilment mutations. |
| M-05 | External service credentials | No live external provider credentials (email, OCR, storage) are configured; integrations use stub providers | Document which integrations are stubbed vs live; do not activate external services without explicit authorisation. |

---

## LOW

| ID | Blocker | Detail | Required action |
|----|---------|--------|-----------------|
| L-01 | Frontend bundle size | `index-CBhMO7f7.js` is ~537 kB (164 kB gzip); `maplibre-gl` chunk is ~1.06 MB (285 kB gzip) — exceeds the 500 kB warning threshold | Consider manual code-splitting for the map library; not a functional blocker. |
| L-02 | Documentation consolidation | Several required reports exist under `docs/audit/`, `docs/engineering/`, `docs/security/` rather than the canonical root `docs/` paths | Canonical root docs created (`MASTER_ENGINEERING_AUDIT.md`, `API_ENDPOINT_INVENTORY.md`, `API_VERIFICATION_MATRIX.md`, `FRONTEND_ROUTE_VERIFICATION.md`, `TENANT_ISOLATION_REPORT.md`, `REMAINING_BLOCKERS.md`); remaining canonical docs reference the existing detailed reports. |

---

## Release gates (require explicit authorisation)

Per the engineering mission, the following require explicit approval before production:

- Production database migrations
- Production infrastructure changes
- External service activation (real email, OCR, object storage)
- Real organisation invitations / external emails
- Publishing public listings
- Production deployment

No production deployment has been authorised or performed as part of this audit.
