# CIRCUIT — Production CI/CD Acceptance Report

**Audit date:** 2026-12-28/29
**Status:** FAIL / PARTIAL — local gates mostly pass, CI workflow hardened, but no GitHub Actions execution was observed and deployment/staging pipelines are not implemented.

## Workflow changes made

File: `.github/workflows/ci.yml`.

| Change | Before | After |
|---|---|---|
| Python dependency audit | `python -m pip-audit || true` (silently ignored failure) | strict `python -m pip-audit -r requirements.txt` (fails on vulnerability) |
| Frontend audit | `npm audit --audit-level=moderate || true` | strict production audit `npm audit --omit=dev --audit-level=moderate` |
| Staging deploy | placeholder `echo "Deploying ..."` job that appeared successful | **removed** — replaced with comment explaining real jobs not implemented |
| E2E staging | placeholder echo job | **removed** |
| Approval | placeholder echo job | **removed** |
| Production deploy | placeholder echo job | **removed** |
| Health verification | placeholder echo job | **removed** |
| Rollback | placeholder echo job | **removed** |

The remaining jobs are: `lint` (ruff check/format + frontend lint), `typecheck`, `test` (Postgres PostGIS 16-3.4 service + Redis 7.2 service, backend pytest, frontend tests), `security` (pip-audit + npm prod audit), `docker-build` (buildx builds for backend/worker/frontend; push on main with GHCR login). YAML syntax validated locally (`ruby -ryaml`).

## Local equivalent gate results

| Gate | Local result |
|---|---|
| Backend ruff check / format | PASS |
| Backend pytest | PASS — 599 passed, 3 skipped |
| Frontend typecheck / lint / tests / build | PASS (9 files/55 tests) |
| `pip-audit -r requirements.txt` | **FAIL** — pillow 13.0.0 CVE-2026-137940 (no fix) |
| `npm audit --omit=dev --audit-level=moderate` | PASS — 0 vulnerabilities |
| Secret scan | PASS (custom regex scan 0 findings; gitleaks not installed) |
| Docker builds | **NOT VERIFIED** — Docker daemon unavailable locally |

## Not verified / gaps

1. No evidence of an actual GitHub Actions run on this branch/workflow after edits; status/required checks not observed.
2. `pip-audit` gate will fail CI while Pillow CVE remains unfixed (intended honesty — must resolve or documented risk acceptance policy; not silently ignored).
3. CI uses Python 3.12 and Node 20; local verification used Python 3.14.5 and Node 26.15.1. Matrix/version parity not verified.
4. Backend tests in CI do not run with ClamAV signatures; real EICAR test will skip unless ClamAV service/signatures are provided in CI. Local run with signatures passed 599/3 skipped.
5. No image vulnerability scanning/SBOM/signing/provenance, no SAST/CodeQL, no secret-scanning job (gitleaks/trufflehog) configured.
6. No deployment, smoke/E2E, approval gate, health verification, or rollback automation exists.
7. Branch protection, required reviewers, environment protections, and artifact retention not verified.

## Required next action

1. Address/risk-accept Pillow CVE so strict CI can pass.
2. Push workflow to remote branch and observe real Actions run; add ClamAV service/signatures to test job if real EICAR required in CI.
3. Add image scanning/SBOM/signing, SAST, secret scanning, coverage reporting.
4. Implement real staging/production deployment pipeline with environments/approval/rollback/health gates after infrastructure exists.

**CI/CD production acceptance: FAIL (config hardened locally; no verified remote run or real deployment).**
