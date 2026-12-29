# CIRCUIT — Performance Baseline

**Measurement date:** 2026-12-28  
**Environment:** Local development (macOS), PostgreSQL 18 + PostGIS, Redis, Python 3.14 venv, Node 26.  
**Note:** Baselines are local measurements only — not a claim of production scalability.

## 1. Test-suite performance

| Suite | Result | Duration |
|-------|--------|----------|
| Backend tests (`pytest`) | 588 passed, 3 skipped, 0 failed | ~2 min 30 s |
| Frontend tests (`vitest run`) | 55 passed, 0 failed | ~2 s |
| Backend lint (`ruff check`) | 44 pre-existing non-blocking errors | — |
| Backend format (`ruff format --check`) | clean | — |
| Frontend typecheck (`tsc --noEmit`) | clean | — |
| Frontend lint (`eslint --max-warnings 0`) | clean | — |
| Frontend build (`vite build`) | succeeds | ~2 s |

## 2. Frontend bundle

| Asset | Size | Gzip |
|-------|------|------|
| `index-CBhMO7f7.js` | 537 kB | 164 kB |
| `maplibre-gl-B0g_JXbY.js` | 1,059 kB | 285 kB |

> Two chunks exceed the 500 kB warning threshold (maplibre-gl is a map library — expected). Consider manual code-splitting for the map library before production.

## 3. Areas to measure (not yet measured)

The following baselines were not instrumented in this environment and should be established against a staging environment:

- API latency (p50/p95/p99) per endpoint
- Database query latency (N+1 detection, slow query log)
- Background job duration (ingestion extraction, matching runs, forecasts)
- Document processing time (per format/size)
- Memory & CPU usage under concurrent load
- Concurrent request handling
- Queue depth and worker throughput

## 4. Performance guardrails

- No unbounded queries: all list endpoints support pagination with capped `page_size`.
- No N+1 introduced by design (services eager-load where needed; repositories build filtered queries).
- Large JSON responses paginated.
- Rate limiting (API 300/min) protects against abusive request volume.

## 5. Known gap

No production-scale load test has been performed. "Do not claim scalability based on a successful local build" — see mission rule. Load testing against staging is a pre-production requirement.
