# CIRCUIT — Production Baseline Audit

**Audit date:** 2026-12-28/29
**Verdict:** PASS (baseline captured and reconciled) — repository working tree is NOT clean.

## Repository state at audit start

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `687bd4b31d1cdeac8ee292212d26dc9c21a5094c` |
| Commits ahead of `origin/main` | 2 |
| Dirty paths | 713 (`482 A`, `91 AM`, `89 M`, `25 MM`, `26 ??`) |
| Recovery checkpoint (outside repo) | `/private/var/folders/d9/2l__tx31251fjff54rhrt1bc0000gn/T/opencode/circuit-checkpoint/` |
| Checkpoint contents | `head.txt`, `git-status.txt`, `worktree-vs-HEAD.patch`, `file-hashes.txt` |
| Commits/pushes made during audit | None |

The large pre-existing staged/uncommitted diff was preserved. No reset, checkout, stash, commit, or force-push was performed.

## Baseline verification commands and results

| Command | Result |
|---|---|
| `cd backend && python -m pytest -q` | 588 passed, 3 skipped (initial baseline) |
| `cd frontend && npm run typecheck` | PASS |
| `cd frontend && npm run lint` | PASS |
| `cd frontend && npm test -- --run` | 9 files, 55 tests passed |
| `cd backend && python -m ruff check .` | Initially FAILED; after cleanup All checks passed |
| `cd backend && python -m ruff format --check .` | 503 files formatted at baseline; 504 after adding `backend/scripts/validate_ml.py` (final audit re-check PASS) |

## Post-remediation verification (this audit)

| Command | Result |
|---|---|
| `CLAMAV_TEST_DB=... backend/.venv/bin/python -m pytest -q` | **599 passed, 3 skipped, 8 warnings in 81.54s** |
| `cd frontend && npm run typecheck && npm run lint && npm test -- --run && npm run build` | PASS (9 files / 55 tests; build succeeds) |
| `npm audit --omit=dev --json` | 0 vulnerabilities |
| `pip-audit -r requirements.txt` | FAIL: 1 residual (`pillow 13.0.0`, `CVE-2026-137940`, no fix version) |

## Observations

- Existing documentation contained optimistic claims that did not match runtime verification (notably database RLS, migration drift, CI placeholders, and deployment readiness). Those claims are superseded by this production audit.
- The 3 skipped backend tests are environment-conditioned skips (documented in test output); the real ClamAV EICAR test was executed with `CLAMAV_TEST_DB` and passed in the full run.
- Full local Docker/staging/pentest capabilities were unavailable; see the relevant reports.

## Risk

The repository remains a very large uncommitted working tree. Any loss of the local workspace would lose the audited changes. No production release should be cut directly from this working tree without review and a controlled commit/PR process.

## Next action

Review the 713-path diff, split into reviewable commits on a feature branch, preserve the checkpoint, and re-run the full audit gates in CI.
