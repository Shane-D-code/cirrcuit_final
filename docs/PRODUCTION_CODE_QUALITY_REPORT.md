# CIRCUIT — Production Code Quality Report

**Audit date:** 2026-12-28/29
**Status:** PASS with warnings (local gates), NOT yet verified on GitHub Actions.

## Commands and results

| Gate | Command | Result |
|---|---|---|
| Backend lint | `cd backend && python -m ruff check .` | **PASS** — All checks passed |
| Backend format | `cd backend && python -m ruff format --check .` | **PASS** — 504 files formatted (503 at baseline + new `scripts/validate_ml.py`) |
| Backend tests | `CLAMAV_TEST_DB=... backend/.venv/bin/python -m pytest -q` | **PASS** — 599 passed, 3 skipped, 8 warnings in 81.54s |
| Frontend typecheck | `cd frontend && npm run typecheck` | **PASS** |
| Frontend lint | `cd frontend && npm run lint` | **PASS** — `--max-warnings 0` |
| Frontend tests | `cd frontend && npm test -- --run` | **PASS** — 9 files, 55 tests |
| Frontend build | `cd frontend && npm run build` | **PASS** with Vite chunk-size warning |
| Frontend prod audit | `npm audit --omit=dev --json` | **PASS** — 0 vulnerabilities (118 prod deps) |
| Backend audit | `python -m pip_audit -r requirements.txt` | **FAIL** — 1 vulnerability: `pillow 13.0.0` `CVE-2026-137940` (no fix) |

Evidence snapshots: `/private/var/folders/d9/2l__tx31251fjff54rhrt1bc0000gn/T/opencode/backend-pytest-final2.txt`, `frontend-final.txt`, `npm-audit-prod2.json`, `npm-audit-full.txt`, `pip-audit-strict.txt`.

## Test suite composition

- 63 backend test modules covering auth/auth hardening, RBAC, tenant isolation, ingestion (pipeline/storage/extraction/validation/jobs/orchestration), malware scanning, async processing E2E, material intelligence/observations/profiles/statistics/comparability, matching engine, commercial transaction, fulfilment/custody, policy, standards, reporting, knowledge graph, ML intelligence modules, migrations and database integrity.
- 3 skipped backend tests are environment-conditioned (e.g., optional external tooling); the real ClamAV EICAR path was explicitly executed with signatures available.
- 9 frontend test files (55 tests): login, register, app shell, resources, commercial pages, material intelligence, and related feature pages. This is not exhaustive coverage of 165 route declarations.

## Warnings observed (non-blocking)

- Vite chunk warning: `index-BGbNy3tz.js` 568.87 kB (177.06 kB gzip); `maplibre-gl-B0g_JXbY.js` 1,059.41 kB (285.05 kB gzip).
- Backend warnings: PyMuPDF `fitz` deprecation and SWIG builtin-type deprecation warnings.
- `jsdom` navigation warnings during frontend tests.
- Full `npm audit` (including dev tooling) reports 5 vulnerabilities (1 moderate, 2 high, 2 critical) in `vitest`/`tinypool`/`jsdom`/`parse5`; production dependencies are clean.

## Code remediation performed in this audit

1. `ruff check`/`format` cleanup to zero errors.
2. Async queue/worker/outbox correctness fixes with new E2E tests.
3. Malware scanning pipeline + migration `0040_malware_scanning` + real ClamAV EICAR test.
4. Backup/restore script URL parsing, error handling, credentials redaction, verify-DB guard.
5. Dependency upgrades: backend `pillow>=13.0,<14.0`, `cryptography>=51.0,<52.0`; frontend `zod ^4.6.7`, `@hookform/resolvers ^7.0.37`.
6. CI: removed `|| true` from security audits; removed placeholder deployment jobs that faked success.

## Limitations

- Local Python 3.14.5 / Node 26.15.1 were used; CI declares Python 3.12 / Node 20 and has not been executed remotely.
- No independent static analysis (CodeQL/Semgrep/SonarQube) was run.
- No coverage measurement was generated for this audit; existing tests pass but route-level coverage is incomplete.
