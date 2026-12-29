# CIRCUIT — Production Performance Report

**Audit date:** 2026-12-28/29
**Status:** PARTIAL — local single-host benchmark completed; no staging/production load test possible. NOT production capacity acceptance.

## Environment and method

- Host: macOS arm64; local PostgreSQL 18.7 + PostGIS 3.7.1; local Redis.
- Server: real FastAPI app via `uvicorn app.main:app --host 127.0.0.1 --port 8011 --workers 1`, `APP_ENV=development`, `DATABASE_URL=postgresql+psycopg://.../circuit_migration_verify`, rate limits raised via env for measurement only (`RATE_LIMIT_API_PER_MINUTE=100000`, login/register 1000).
- Client: same-host Python threads opening a new TCP connection per request (urllib); warmup 5 requests per endpoint.
- Loads: concurrency 1 (30 req), 10 (60 req), 25 (100 req); sequential 10 registrations.
- Full JSON evidence: `/private/var/folders/d9/2l__tx31251fjff54rhrt1bc0000gn/T/opencode/performance-benchmark.json`.

## Results (latency ms, all 2xx)

### `GET /api/v1/health`

| Concurrency | RPS | p50 | p95 | p99 | mean | max |
|---|---|---|---|---|---|---|
| 1 | 1208.31 | 0.64 | 0.71 | 0.81 | 0.66 | 0.85 |
| 10 | 2496.81 | 3.58 | 5.57 | 5.81 | 3.77 | 5.83 |
| 25 | 2829.40 | 8.18 | 9.56 | 10.40 | 8.01 | 10.66 |

### `GET /api/v1/health/ready` (DB SELECT + PostGIS query + Redis queue depth)

| Concurrency | RPS | p50 | p95 | p99 | mean | max |
|---|---|---|---|---|---|---|
| 1 | 423.03 | 2.26 | 2.64 | 3.69 | 2.35 | 4.11 |
| 10 | 806.17 | 11.92 | 15.99 | 18.47 | 11.79 | 20.08 |
| 25 | 808.06 | 28.79 | 37.32 | 41.06 | 28.83 | 41.36 |

### `GET /api/v1/auth/me` (JWT auth + DB user lookup)

| Concurrency | RPS | p50 | p95 | p99 | mean | max |
|---|---|---|---|---|---|---|
| 1 | 399.92 | 1.90 | 4.50 | 4.89 | 2.48 | 4.99 |
| 10 | 857.49 | 11.01 | 14.25 | 16.10 | 11.11 | 16.47 |
| 25 | 869.85 | 26.61 | 35.02 | 39.50 | 26.99 | 39.63 |

### `GET /api/v1/users/me`

| Concurrency | RPS | p50 | p95 | p99 | mean | max |
|---|---|---|---|---|---|---|
| 1 | 534.07 | 1.78 | 1.95 | 4.73 | 1.85 | 5.84 |
| 10 | 867.94 | 11.05 | 13.61 | 14.46 | 11.02 | 14.81 |
| 25 | 846.13 | 28.56 | 37.78 | 38.16 | 27.69 | 38.24 |

### `POST /api/v1/auth/register` sequential x10 (password hashing + DB writes)

| Status | p50 | p95 | mean |
|---|---|---|---|
| 201 x10 | 27.23 ms | 29.11 ms | 27.12 ms |

## Observations / gaps

1. These are local loopback numbers with same-host load generator and one uvicorn worker; they do NOT represent staging/production latency, network, TLS, proxy, DB pool contention under realistic traffic, or multi-worker behavior.
2. Readiness does DB + PostGIS + two Redis queue-depth calls; p99 41 ms at c=25 is acceptable locally but readiness should not be hit at high frequency by external monitors.
3. No load test was performed for ingestion/document upload, matching, ML endpoints, exports, or large list endpoints.
4. No soak test, memory leak test, DB connection-pool exhaustion test, or failure/degradation test.
5. Frontend bundle size warning (main 568.87 kB / map 1,059.41 kB) needs staging Lighthouse/Core Web Vitals measurement.
6. Redis queue had non-empty backlog (`default: 10`, `ingestion: 498`) and no active workers in shared local Redis; production isolation/monitoring required.

## Next action

Run k6/Locust against staging with production-like DB/Redis/topology and object storage; cover write-heavy, upload, matching, ML, and list endpoints; define SLOs, verify autoscaling and alerts, and run soak/failure tests.
