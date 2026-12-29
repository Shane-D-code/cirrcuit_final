# RC4 full-stack E2E report

## Environment

- Backend: Python 3.12 virtual environment, FastAPI, PostgreSQL development database and Redis.
- Frontend: Vite/React/TypeScript.
- Worker: current backend worker process used the PostgreSQL fallback; Redis claim attempts intermittently logged socket timeouts.
- File storage: local configured document storage, including the actual 24,594,021-byte steel slag PDF.
- Browser: no Playwright Chromium executable was installed. A fresh browser launch failed with `Executable doesn't exist`; installing it was not possible in this restricted network environment.

No production DB was changed, no database was dropped, no history was rewritten, and no commit/push occurred. No migration was added by RC4.

## Executed evidence

| Journey/check | Result |
|---|---|
| Authentication login/refresh/logout for a newly registered development user | VERIFIED in earlier browser check; valid rotation succeeded, logout invalidated refresh. This does not identify why an unspecified pre-existing user's password/login failed. |
| Actual queued steel slag document, durable queue worker | VERIFIED for job-state completion after fixing double claim; document/job reached `COMPLETED` |
| OCR on the actual document | PARTIALLY_VERIFIED: 88 image pages; 87 had OCR text under default path; inspected source pages and found table extraction misses/low-confidence candidates |
| Empty supply listing submission | VERIFIED client-side prevention in earlier browser check: required messages shown, no POST |
| Standards filter | VERIFIED by source correction and backend regression; frontend now sends lowercase value |
| Circular resource SVG | VERIFIED by React property fixes and frontend build |
| Backend full suite | VERIFIED: 629 passed, 4 skipped |
| Frontend lint/typecheck/build | VERIFIED: all passed |
| Frontend test suite | PARTIALLY_VERIFIED: 53 passed, 2 failed |
| Standards-to-assessment, Network CRUD, valid match-to-receipt, all Intelligence pages | BLOCKED: no complete browser E2E run in this environment |

## Test commands and results

```bash
cd backend && .venv/bin/pytest -q
# 629 passed, 4 skipped

cd frontend && npm run lint
# passed
npm run typecheck
# passed
npm run test
# 53 passed, 2 failed
npm run build
# passed; bundle-size and dependency annotation warnings
```

The full backend run is the authoritative run. A later separate test invocation could not connect to `circuit_test` during fixture setup; it failed before running those targeted tests. No tests were disabled or weakened.

## Blockers

1. ClamAV is not usable because the local signature directory has no database; malware-clean status cannot be asserted.
2. OCR/table extraction is not accurate enough to persist candidate chemical/physical values without human correction. The inspected source table was not recovered as structured measurements.
3. The two frontend test failures need isolated repair: stale mocked ingestion methods in a document test and navigation expectation in the already-modified app test.
4. Browser-based journeys for standards, policy, Network, matching, transaction fulfilment and Intelligence remain unverified.
5. Current Network list pages lack create/edit UI; the facility update API route is missing.
