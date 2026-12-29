# CIRCUIT — Security Remediation Report

**Audit date:** 2026-12-28/29

## Remediations completed in this audit

| ID | Issue | Action | Verification | Status |
|---|---|---|---|---|
| REM-01 | Backend dependency advisories (56 vulns incl. Pillow 12.3.0, cryptography 45.0.7) | Upgraded `backend/requirements.txt`: `pillow>=13.0,<14.0`, `cryptography>=51.0,<52.0`; installed Pillow 13.0.0, cryptography 51.0.1 | `pip-audit -r requirements.txt` now reports only 1 unfixable Pillow CVE; full backend tests re-run: 599 passed / 3 skipped | PARTIAL (Pillow residual) |
| REM-02 | Frontend high zod advisory (<4.6.6) | Upgraded `zod` to `^4.6.7`, `@hookform/resolvers` to `^7.0.37`; updated package-lock | `npm audit --omit=dev` 0 vulnerabilities; typecheck/lint/55 tests/build pass | PASS |
| REM-03 | Backup/restore scripts unsafe URL/password parsing, ignored psql errors, weak verify DB guard | Rewrote `scripts/backup_db.sh` and `scripts/restore_verify.sh`: normalize SQLAlchemy URL, `urlsplit`/unquote parsing, `ON_ERROR_STOP=1`, gzip check, redact credentials, require DB name contains `verify`, fail on missing age/object tools | Backup + restore + independent count comparison PASS on disposable DB | PASS |
| REM-04 | No malware scanning on document ingestion | Added `backend/app/core/malware_scan.py`, migration `0040_malware_scanning`, scan records, quarantine, fail-closed unavailable handling, production config requiring `MALWARE_SCAN_ENABLED=true` | `test_malware_scanning.py` 7 passed incl. real ClamAV EICAR; full suite 599 passed | PASS (local) |
| REM-05 | Async worker/outbox correctness defects | Fixed `queue.py`, `worker.py`, ingestion session commit, outbox repository/service; added `test_async_processing_e2e.py` | Real upload→queue→worker→COMPLETED, retry/dead-letter, timeout, outbox retry/publish/no-dup tests pass | PASS |
| REM-06 | CI silently ignored security failures (`|| true`) and had fake-success deployment jobs | Removed `|| true`; `pip-audit -r requirements.txt` strict; `npm audit --omit=dev --audit-level=moderate` strict; removed placeholder deploy/e2e/approval/health/rollback jobs | YAML parses; grep confirms no `|| true`/placeholder job echoes remain; not yet run on GitHub Actions | PASS (config); CI run pending |
| REM-07 | Ruff lint failures | Cleaned lint issues | `ruff check .` All checks passed; `ruff format --check .` 503 files formatted | PASS |

## Open items requiring further remediation

| ID | Issue | Why not fixed in audit | Next action |
|---|---|---|---|
| OPEN-01 | Database RLS missing on 73 tables; 0 FORCE RLS; cross-tenant `material_profiles` leak | Requires schema/policy redesign and verification; intentionally not weakened/bypassed | Full RLS implementation + non-owner runtime role + staging regression tests |
| OPEN-02 | Runtime DB role `circuit_user` is superuser | Requires environment/role ownership change | Create least-privilege app role and migration owner role |
| OPEN-03 | Pillow `CVE-2026-137940` no fix version | No patched release available via pip-audit | Track patch; restrict/sandbox image/document processing or mitigate; document risk acceptance |
| OPEN-04 | Dev toolchain advisories (vitest/tinypool, jsdom/parse5) | Fix requires breaking vitest/jsdom upgrades | Controlled dependency upgrade + full frontend test run |
| OPEN-05 | `alembic check` metadata drift | Large reconciliation across many migrations/models | Reconcile ORM vs migrations and verify on staging |
| OPEN-06 | Independent pentest, staging, legal approval | External resources unavailable | Engage pentester, provision staging, obtain legal sign-off |

**Overall remediation status:** partial — key defects fixed and tested; critical RLS decomposition and external gates remain open.
