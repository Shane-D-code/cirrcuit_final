# CIRCUIT — Production Frontend Acceptance Report

**Audit date:** 2026-12-28/29
**Status:** PARTIAL / NOT PRODUCTION ACCEPTED — static quality gates and unit tests pass; full browser route acceptance on staging not performed.

## Commands and results

| Gate | Command | Result |
|---|---|---|
| Dependency install state | `cd frontend` (existing `node_modules`, package-lock updated) | zod `^4.6.7`, `@hookform/resolvers ^7.0.37` |
| Typecheck | `npm run typecheck` (`tsc --noEmit`) | **PASS** |
| Lint | `npm run lint` (`eslint . --max-warnings 0`) | **PASS** |
| Unit/component tests | `npm test -- --run` | **PASS** — 9 files, 55 tests |
| Production build | `npm run build` | **PASS** — built in 2.70s |
| Production dependency audit | `npm audit --omit=dev --json` | **PASS** — 0 vulnerabilities (118 prod deps) |
| Full audit incl. dev | `npm audit --audit-level=moderate` | **FAIL** — 5 dev-only vulnerabilities (jsdom/parse5, vitest/tinypool) |

## Build output highlights

- Main bundle `dist/assets/index-BGbNy3tz.js`: 568.87 kB (gzip 177.06 kB) — exceeds 500 kB warning threshold.
- Map bundle `dist/assets/maplibre-gl-B0g_JXbY.js`: 1,059.41 kB (gzip 285.05 kB).
- Route declarations: 165 `<Route path=...>` occurrences across 26 feature directories; app includes `/login`, `/register`, dashboard/overview, resources/materials/documents/evidence, commercial/exchange/listings/orders, matching, fulfilment/disputes, standards, policy, assessments, knowledge graph, ML intelligence (forecasting/anomalies/predictive), administration/settings.

## Test coverage

9 test files / 55 tests focus on login/register validation, app shell, resources, commercial pages, material intelligence pages, and related components. There is no fresh browser-driven E2E/route-by-route suite, no staging API integration run, and no current accessibility audit in this pass. Prior screenshots under `docs/screenshots/` and earlier docs are historical context, not acceptance evidence for this build.

## Risks

- MEDIUM: 156+ routes lack direct automated UI test coverage.
- MEDIUM: Dev-only tooling vulnerabilities (critical Tinypool prototype pollution/RCE advisories in test tooling) remain; not shipped in production bundle (`--omit=dev` clean) but CI/dev environments need upgrade planning.
- LOW/MEDIUM: bundle-size warning affects load performance; consider code-splitting and map lazy loading.

## Next action

1. Upgrade vitest/jsdom toolchain in a controlled branch and re-run tests.
2. Add Playwright/Cypress smoke for all critical journeys on staging (auth, onboarding, material profile/observation, document upload+scan, matching, order/fulfilment, ML views).
3. Run Lighthouse/axe accessibility and real-device checks.
4. Re-run this report after staging deployment.
