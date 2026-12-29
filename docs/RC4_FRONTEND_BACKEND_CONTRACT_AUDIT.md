# RC4 frontend/backend contract audit

## Verified mismatches repaired

| Frontend file | HTTP/API contract | Defect | Repair and result |
|---|---|---|---|
| `frontend/src/features/overview/useOverviewMetrics.ts` | `GET /api/v1/standards?verification_status=...` | Sent uppercase `UNVERIFIED`; backend filter accepts lowercase `unverified`/`verified` | Sends `unverified`; backend suite passes |
| `frontend/src/features/listings/CreateSupplyListingPage.tsx` | `POST /api/v1/listings/supply` | Read stale `errors` state after `setErrors`; sent blank required IDs and got 422 | Validate `nextErrors`, render field-level backend errors; browser check produced no POST for invalid form |
| `frontend/src/features/listings/CreateDemandListingPage.tsx` | Demand listing create | Same stale-state validation defect | Same repair and field-level API error display |
| `frontend/src/assets/illustrations/circular-resource-cycle.tsx` | React SVG DOM attributes | `marker-end`, `letter-spacing` warnings | React camelCase property names |

## Contracts requiring further verification

| Area | Contract shape | Status |
|---|---|---|
| Authentication | `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`; refresh cookie plus access session | Earlier browser check: login, refresh rotation and logout behaved correctly for a newly registered development user. User's specific account was not supplied, so its 401 cause is unknown. |
| Documents | `/ingestion/documents`, `/ingestion/jobs/{id}`, stage/retry/download routes | Queue state repair verified; browser polling/download and error presentation not fully checked |
| Standards | `/standards` list returns an array, lowercase verification filter | Filter mismatch repaired; remaining CRUD not browser-tested |
| Network | `/knowledge-graph/facilities`, `/processes`, `/resource-flows` return arrays | List routes exist; facility update route absent; create/edit UIs absent on current list pages |
| Exchange | `/listings/supply` and demand create accept backend schemas | Invalid form behavior fixed; valid body not exercised end-to-end |
| Intelligence | API families include `/materials`, `/forecasts`, `/recommendations`, `/exchange`, `/drift`, `/predictions` | Full page request audit blocked by unavailable browser executable |

FastAPI returns structured validation details. Listing form handlers now map the backend's field details via `extractFieldErrors`; standards filter is corrected at the source. The existing Axios auth client excludes login/register/refresh from refresh retries and limits retry behavior; valid-cookie rotation was observed in an earlier browser run.

## Verification

`npm run lint`: passed. `npm run typecheck`: passed. `npm run build`: passed, with upstream Zod PURE-comment and large-chunk warnings. `npm run test`: 53 passed, 2 failed. The browser request audit could not be repeated because Playwright's Chromium binary is missing; install/launch was not possible in the restricted environment. No OpenAPI-generated client was introduced.
