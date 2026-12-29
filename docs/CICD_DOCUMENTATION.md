# CIRCUIT — CI/CD Documentation

**Phase 7 — Module H (Deployment)**
**Status:** Draft for industrial pilot
**Pipeline:** `.github/workflows/ci.yml`

---

## 1. Pipeline overview

The CI/CD pipeline runs on every push and pull request to `main`. It consists of 12
stages matching the release-readiness requirements:

| # | Stage | Job | Gate |
|---|-------|-----|------|
| 1 | Formatting and linting | `lint` | Ruff check + format, ESLint |
| 2 | Type checking | `typecheck` | `tsc --noEmit` |
| 3 | Unit tests | `test` | Backend `pytest` |
| 4 | Integration tests | `test` | Backend `pytest` (same suite) |
| 5 | Security scanning | `security` | `pip-audit`, `npm audit` |
| 6 | Docker builds | `docker-build` | Backend, worker, frontend images |
| 7 | Staging deployment | `deploy-staging` | Deploy to staging namespace |
| 8 | E2E verification | `e2e` | Smoke tests against staging |
| 9 | Approval | `approval` | Manual gate (`production-approval`) |
| 10 | Production deployment | `deploy-production` | Deploy to production |
| 11 | Health verification | `health-verify` | Verify health endpoints |
| 12 | Rollback strategy | `rollback` | On failure, revert to previous tag |

Jobs 1–6 run on every PR. Jobs 7–12 run only on pushes to `main` (with job 9 requiring
manual approval).

---

## 2. Stage details

### 1–2. Lint and typecheck

- Backend: `ruff check .` and `ruff format --check .` (zero warnings allowed).
- Frontend: `eslint . --max-warnings 0` and `tsc --noEmit`.

### 3–4. Unit and integration tests

Backend tests run against an ephemeral PostgreSQL (PostGIS) and Redis service container.
The suite rebuilds the schema through real Alembic migrations (`downgrade base` →
`upgrade head`) on `circuit_test` and rolls back each test's transaction. Frontend
tests run with Vitest/jsdom.

### 5. Security scanning

- `pip-audit` on Python dependencies.
- `npm audit --audit-level=moderate` on Node dependencies.

These are best-effort (`|| true`) in this pilot; make them blocking before public
exposure.

### 6. Docker builds

Builds and (on `main`) pushes three images:

- `REGISTRY/IMAGE/backend:latest` — `backend/Dockerfile`
- `REGISTRY/IMAGE/worker:latest` — `backend/Dockerfile.worker`
- `REGISTRY/IMAGE/frontend:latest` — `frontend/Dockerfile`

Images are built once and promoted through environments (not rebuilt per stage).

### 7. Staging deployment

Applies the staging manifests to the staging cluster/namespace. Placeholder in this
pilot; wire to your cluster (e.g. `kubectl apply -f deploy/staging/`).

### 8. E2E verification

Runs a smoke suite against staging: register, login, document upload, cross-tenant
404s, health/ready endpoints. Placeholder; wire to Playwright/Cypress.

### 9. Approval

Manual gate on the `production-approval` environment. Production deployment cannot
proceed without a human approving the run.

### 10–11. Production deployment + health verification

Deploys the same images to production, then verifies `GET /api/v1/health` and
`GET /api/v1/health/ready` return ok.

### 12. Rollback

Triggered automatically on deployment failure (`if: failure()`). Rolls back to the
previous stable image tag and re-runs health verification. Documented runback steps are
in [docs/PRODUCTION_DEPLOYMENT_GUIDE.md](#production-deployment-guide) §8.

---

## 3. Required secrets in the repository

| Secret | Used by |
|--------|---------|
| `REGISTRY` / `IMAGE_NAME` | Docker build/push (env in workflow) |
| `GITHUB_TOKEN` | Docker login (auto-provided) |
| `JWT_SECRET_KEY`, `FIELD_ENCRYPTION_KEY`, `DB_PASSWORD` | Injected at deploy time (not in CI) |

Add repository secrets via GitHub Settings → Secrets and variables → Actions.

---

## 4. Local reproduction

Run the same checks locally before pushing:

```bash
make lint          # ruff + eslint + format checks
make typecheck     # tsc --noEmit
make test          # backend pytest + frontend vitest
make build         # compile backend + frontend production build
```

For Docker builds locally:

```bash
docker build -t circuit/backend -f backend/Dockerfile .
docker build -t circuit/worker -f backend/Dockerfile.worker .
docker build -t circuit/frontend -f frontend/Dockerfile .
```

---

## 5. Release promotion

1. Merge a PR to `main` → CI runs stages 1–6.
2. On `main`, stages 7–8 deploy to staging and run E2E.
3. Manual approval (stage 9) → stage 10 deploys to production.
4. Stage 11 verifies health; stage 12 rolls back automatically on failure.

Do not deploy to production without a verified backup (Module D) and a passing staging
E2E.
