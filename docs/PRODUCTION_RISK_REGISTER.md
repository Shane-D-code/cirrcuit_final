# CIRCUIT — Production Risk Register

**Audit date:** 2026-12-28/29
**Overall production readiness:** NOT READY — see `PRODUCTION_READINESS_FINAL_REPORT.md`.

| ID | Severity | Risk | Evidence | Status | Mitigation / next action | Owner |
|---|---|---|---|---|---|---|
| R-01 | CRITICAL | Database-level RLS does not enforce tenant isolation | `rls-runtime-evidence.json` (pre-fix): 73/135 public tables lacked RLS. Post-fix verified: 134/136 public tables have RLS + FORCE RLS, 518 `rc2_*` policies, only `alembic_version` and `spatial_ref_sys` exempt; `circuit_app`/`circuit_worker`/`circuit_readonly` are non-superuser/non-BYPASSRLS. Full backend suite (598 passed, 4 skipped) runs under `circuit_app` with 0 cross-tenant leaks. | RESOLVED / PASS | Complete tenant-key + FORCE RLS + least-privilege roles applied in migrations `0041`/`0042`; re-verify on staging with two-tenant probes before production multi-tenant load | Backend/DB |
| R-02 | CRITICAL | Runtime DB role is a superuser | `circuit_user` has `rolsuper=true` (admin only). Runtime roles `circuit_app`/`circuit_worker`/`circuit_readonly` are non-superuser, non-BYPASSRLS, non-owner; `circuit_app` is NOINHERIT. Application connects as `circuit_app`. | RESOLVED / PASS | Least-privilege roles created (`circuit_migrator`, `circuit_app`, `circuit_worker`, `circuit_readonly`, `circuit_backup`, `circuit_definer`); runtime uses `circuit_app`. Superuser `circuit_user` reserved for admin/provisioning only. | Platform/DB |
| R-03 | HIGH | Residual dependency vulnerability with no fix | `pip-audit`: `pillow 13.0.0` `CVE-2026-137940` no fix version | OPEN | Track upstream fix; assess whether Pillow attack surface is reachable in document processing; mitigate with input restrictions/sandboxing; re-audit before release | Security/Backend |
| R-04 | HIGH | Migration metadata drift | `alembic upgrade head` / `downgrade base` PASS cleanly to head `0042_rls_policy_refinements`; dev DB at head. `alembic check` still emits model-metadata drift (index name/option, server-default, comment, and column-removal mismatches across ~50 tables — cosmetic/autogenerate noise, no missing tables or broken policies). | PARTIAL / OPEN | Reconcile ORM models vs migrations via autogenerate review; verify clean `alembic check` on fresh Postgres. Drift is pre-existing and not introduced by RLS work. | Backend/DB |
| R-05 | HIGH | No independent penetration test | Docker unavailable; no external pentest engagement | BLOCKED | Engage independent tester; provide staging environment and scope | Security |
| R-06 | HIGH | CI security gate currently fails on Pillow CVE (by design) and has not executed on GitHub Actions | `ci.yml` now runs strict `pip-audit` and `npm audit --omit=dev`; local only | PARTIAL | Resolve/accept R-03; push branch/PR and observe real Actions run; protect `main` | DevOps |
| R-07 | HIGH | Deployment/staging/production pipelines are not implemented | Fake echo jobs removed from `ci.yml`; Docker daemon unavailable | BLOCKED | Provision staging/prod infrastructure, real deploy jobs, approval gates, health checks, rollback automation | DevOps |
| R-08 | HIGH | Staging deployment and acceptance not performed | `STAGING_DEPLOYMENT_REPORT.md` / `STAGING_ACCEPTANCE_REPORT.md` | BLOCKED | Build images, deploy staging, run load/security/E2E acceptance | DevOps/QA |
| R-09 | HIGH | Real industrial pilot not performed | `INDUSTRIAL_PILOT_RESULTS.md` | BLOCKED | Recruit pilot participants, approvals, run pilot with success criteria | Product/Industry |
| R-10 | HIGH | Legal/regulatory approval absent | No legal sign-off available in audit | BLOCKED | Obtain DPIA/privacy/terms/compliance review before real user data | Legal/Compliance |
| R-11 | MEDIUM | External integrations use stub/local providers | `NOTIFICATION_EMAIL_PROVIDER=stub` default; no SMTP/SES/S3/OCR credentials; local storage | UNVERIFIED | Configure real providers in staging with secrets manager; run contract/integration tests | Integrations |
| R-12 | MEDIUM | Frontend route/browser acceptance incomplete | 165 route declarations vs 9 test files/55 tests; no fresh full browser E2E suite | PARTIAL | Add Playwright/Cypress route smoke + critical journey tests against staging; re-run accessibility | Frontend/QA |
| R-13 | MEDIUM | Frontend dev-dependency advisories | `npm audit`: 5 dev-only vulns (jsdom/parse5, vitest/tinypool critical/high); prod `--omit=dev` = 0 | OPEN | Plan controlled upgrade of vitest/jsdom and test suite; keep prod audit strict | Frontend |
| R-14 | MEDIUM | Bundle size warning | `index-*.js` 568.87 kB (177.06 kB gzip), `maplibre-gl` 1,059.41 kB (285.05 kB gzip) | OPEN | Manual chunks / lazy-load map; measure real-user performance | Frontend |
| R-15 | MEDIUM | ML models unvalidated on real operational data | Dev DB has 0 listings/orders/forecasts/models, 10 profiles, 37 observations; synthetic validation only | BLOCKED | Collect consented operational dataset; establish baselines, drift monitoring, model registry approvals | ML/Data |
| R-16 | MEDIUM | Encrypted/offsite backups unverified | `age` missing; no S3/GCS credentials | BLOCKED | Install age / configure object storage in staging; run encrypted restore drill | SRE |
| R-17 | MEDIUM | Huge uncommitted repository diff (713 paths) | Baseline audit | OPEN | Review/commit in controlled PRs; keep checkpoint until merged | Engineering |
| R-18 | LOW | Backend test warnings | 8 warnings (deprecated `fitz`, SWIG deprecations) | ACCEPTED/TRIAGE | Track PyMuPDF import modernization and SWIG dependency updates | Backend |
| R-19 | LOW | Rate-limit tuning | Default register 3/min, login 5/min; env-relaxed for tests/perf | OPEN | Confirm with product; document in operations runbook | Backend/Ops |
| R-20 | LOW | Documentation drift from earlier phases | Prior docs claimed readiness; this audit adds canonical evidence | MITIGATED | Treat this report set as current source of truth; archive outdated claims | Tech Writer |

## Gate summary

| Gate | Result |
|---|---|
| Backend tests / lint | PASS |
| Frontend typecheck / lint / tests / build | PASS |
| Secret scan | PASS (0 findings in 917 tracked files; no tracked real `.env`) |
| Dependency audit (prod frontend) | PASS |
| Dependency audit (backend) | FAIL (Pillow CVE unfixed) |
| Migration upgrade/downgrade | PASS |
| Migration drift (`alembic check`) | PARTIAL (upgrade/downgrade PASS; check emits cosmetic model-metadata drift) |
| DB RLS runtime | PASS |
| Backup/restore local | PASS |
| Encrypted/offsite backup | BLOCKED |
| Async E2E | PASS |
| Malware scanning + EICAR | PASS |
| Independent pentest | BLOCKED |
| Staging deployment / acceptance | BLOCKED |
| CI/CD deployment | BLOCKED / NOT IMPLEMENTED |
| Industrial pilot | BLOCKED |
