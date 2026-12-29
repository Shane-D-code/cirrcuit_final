# CIRCUIT — Production Component Inventory

**Audit date:** 2026-12-28/29

| Component | Location | Inventory / evidence | Status |
|---|---|---|---|
| Backend API | `backend/app/main.py`, `backend/app/api/v1/` | FastAPI app; OpenAPI refresh: 337 paths / 439 operations | Present, tested |
| Domain modules | `backend/app/modules/` | `ingestion`, `knowledge_graph`, `matching`, `material_intelligence`, `ml_intelligence`, `policy`, `reporting`, `standards` | Present |
| Core services | `backend/app/core/`, `backend/app/services/` | auth/security, config, queue, worker, malware scan, outbox, audit, notifications/email | Present |
| Data models | `backend/app/models/` | SQLAlchemy models mapped to 136 tables at migration head `0040_malware_scanning` | Present |
| Migrations | `backend/alembic/versions/` | 41 migration files, head `0040_malware_scanning` | Upgrade/downgrade PASS; `alembic check` FAIL |
| Backend tests | `backend/app/tests/` | 63 test files, 599 passed / 3 skipped | PASS |
| Frontend app | `frontend/src/` | React/TypeScript, 26 feature directories, 165 `<Route path=...>` declarations | Typecheck/lint/55 tests/build PASS |
| Frontend tests | `frontend/src/**/*.test.*` | 9 test files / 55 tests | PASS (partial route coverage) |
| Database | local PostgreSQL 18.7 + PostGIS 3.7.1 | 136 tables, 733 indexes, 380 FKs, 41 unique constraints, 229 check constraints, 62 RLS-enabled tables, 144 policies | Partial — RLS FAIL |
| Cache/queue | Redis + DB-backed queue/outbox | Async E2E tests for upload→queue→worker, retry/dead-letter, timeout, outbox publish | PASS (local) |
| Malware scanning | `backend/app/core/malware_scan.py`, migration `0040` | ClamAV 1.5.5 installed locally; EICAR detection verified | PASS locally |
| ML services | `backend/app/modules/ml_intelligence/` | Forecasting, anomaly detection, property prediction, predictive matching, datasets, models, drift, evaluation | Code/tests PASS on synthetic data; real-data evaluation BLOCKED |
| Backup/restore | `scripts/backup_db.sh`, `scripts/restore_verify.sh` | Executed against disposable DB; all 136 table counts matched | PASS |
| CI/CD | `.github/workflows/ci.yml` | Lint, typecheck, test, security, docker build jobs; fake deploy jobs removed | Partially verified; not run on GitHub Actions |
| Operations docs | `docs/`, `docs/deployment/`, `docs/security/` | Prior runbooks plus this production report set | Present; consolidated here |

## Environment used for verification

- macOS arm64 host; local PostgreSQL 18.7, PostGIS 3.7.1, local Redis.
- Backend Python 3.14.5; FastAPI 0.168.5, SQLAlchemy 2.1.10, Alembic 1.20.1, Pydantic 2.14.4, cryptography 51.0.1, Pillow 13.0.0.
- Frontend Node v26.15.1; zod `^4.6.7`, `@hookform/resolvers` `^7.0.37`.
- Docker daemon unavailable locally (no container builds or staging cluster).
