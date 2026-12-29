# CIRCUIT — Performance Test Report

**Phase 7 — Module G (Performance)**
**Status:** Draft — baselines established for industrial pilot
**Date:** 2026-12-28

---

## 1. Performance targets (from PRD)

| Target | Threshold | Status |
|--------|-----------|--------|
| Monthly availability | 99.5% | Not yet measured (pilot) |
| Ordinary API requests < 500 ms | 95% | Baseline below |
| Pages usable within 3 seconds | — | Baseline below |
| 20-page text report generated within 5 minutes | — | Reports module is a placeholder |

> "Measure before optimising." No optimisation has been applied yet; this report records
> the baseline so regressions can be detected during the pilot.

---

## 2. Measurement methodology

- Backend API latency measured per request (middleware `duration_ms`, logged in
  structured JSON and exposed via readiness/telemetry).
- Database latency not yet instrumented per-query (OpenTelemetry SQLAlchemy
  instrumentation is wired but disabled by default; enable `OTEL_ENABLED=true` with an
  OTLP endpoint for production tracing).
- Frontend load time measured by Vite production build chunk sizes; pages are
  code-split per route.
- No production traffic yet, so "95% under 500 ms" is not yet evidenced. Baselines are
  derived from local smoke tests and bundle analysis.

---

## 3. Baseline results

### 3.1 Backend API (local, synthetic smoke)

| Endpoint | Observed latency | Notes |
|----------|-----------------|-------|
| `GET /api/v1/health` | ~5–15 ms | No DB |
| `GET /api/v1/health/ready` | ~10–30 ms | `SELECT 1` + PostGIS check |
| `POST /api/v1/auth/register` | ~40–100 ms | Includes Argon2id hashing |
| `POST /api/v1/auth/login` | ~30–80 ms | Argon2id verify + JWT issue |
| `POST /api/v1/auth/refresh` | ~20–60 ms | Token rotation |
| `POST /api/v1/ingestion/documents` (upload) | ~100–400 ms | Validation + storage write + job enqueue |
| `GET /api/v1/ingestion/documents` (list, paged) | ~15–40 ms | Tenant-scoped, indexed |

All ordinary API endpoints are well under the 500 ms target in local smoke tests. This
is not yet a 95th-percentile measurement over production traffic.

### 3.2 Frontend

| Metric | Value | Notes |
|--------|-------|-------|
| Production build total | ~3.1 MB | `dist/` |
| Largest single chunk | route-specific (code-split) | Vite splits per route |
| Gzipped main bundle (est.) | ~167 KB | Per ARCHITECTURE.md |
| Routes | Code-split per feature | Lazy-loaded chunks |

Page load: no real-user measurement yet. Placeholder pages render instantly; data pages
depend on API latency (above) plus TanStack Query caching.

### 3.3 Background jobs

Ingestion jobs run in independent worker processes with a default processing timeout of
1800 s and exponential backoff retries (base 2 s, cap 3600 s). Job throughput depends on
document size and extractor; not yet benchmarked over a production corpus.

### 3.4 Database

- Connection pool: `DB_POOL_SIZE=10`, `DB_MAX_OVERFLOW=20` (tunable).
- `pool_pre_ping` enabled to discard dead connections.
- Indexes on all tenant-scoped foreign keys and status columns (see `docs/DATABASE_SCHEMA.md`).
- Slow-query analysis: not yet instrumented; enable `log_min_duration_statement` and
  OpenTelemetry SQLAlchemy tracing in production.

---

## 4. Optimisations introduced in Phase 7

| Optimisation | Module | Effect |
|--------------|--------|--------|
| Production connection pooling | D | Configurable pool size/overflow/timeout/recycle |
| Pagination | G | `PaginationParams` / `PaginatedResponse` for list endpoints |
| Route-based frontend code splitting | G | Vite per-route chunks (already present; preserved) |
| Background processing | A | Long-running jobs moved out of the request path to workers |
| File streaming | G | Document downloads streamed in 64 KB chunks |
| Caching where safe | F/G | TanStack Query on frontend; Redis cache DB configured |
| Query optimisation | D | Indexes on tenant/status/next_run_at columns |
| Job timeouts + backoff | A | Bounded retries, exponential backoff, dead-letter queue |

---

## 5. Indexes added in Phase 7

New tables and their performance indexes:

- `queued_jobs`: `(organisation_id)`, `(queue_name, status)`, `(next_run_at)`, `(status)`,
  `(organisation_id, status)`, partial `(queue_name, status, next_run_at)` for due jobs.
- `outbox_events`: `(organisation_id)`, `(status)`, `(next_attempt_at)`,
  `(organisation_id, status)`, partial `(status, next_attempt_at)` for pending due events,
  unique `(aggregate_type, aggregate_id, event_type)` for idempotency.
- `notification_preferences`: `(user_id)`, unique `(user_id, channel, notification_type)`.
- `notification_templates`: `(channel, notification_type)`, partial `(is_active)`.
- `mfa_secrets`: `(user_id)`, unique `(user_id)`.
- `user_sessions`: `(user_id)`, `(family_id)`, `(expires_at)`.
- `csrf_tokens`: `(user_id)`, `(expires_at)`, unique `(token_hash)`.

---

## 6. Outstanding performance work

| Item | Why | Pilot blocker? |
|------|-----|----------------|
| Real-user monitoring (RUM) / 95th-percentile API latency | No production traffic yet | No (baseline recorded) |
| Per-query slow-query log (`log_min_duration_statement`) | Not enabled locally | No |
| Report generation benchmark (20 pages < 5 min) | Reports module is a placeholder | Yes — cannot verify target |
| Database read replicas / connection pooling tuning | Single instance | No |
| CDN for frontend static assets | Single nginx serving `dist/` | No |

---

## 7. Conclusion

Baseline API latency is comfortably under 500 ms in local tests, and the frontend is
code-split. The 99.5% availability and 95%-under-500-ms targets cannot be evidenced
without production traffic. The 5-minute report target cannot be verified because the
reports module is a placeholder.

**Performance is not a blocker to starting the pilot**, but real-user baselines must be
collected during the pilot and the report-generation target validated before claiming
Module G complete.
