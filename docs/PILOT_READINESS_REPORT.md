# CIRCUIT — Pilot Readiness Report

**Phase 7 — Module J (Pilot Readiness)**
**Status:** Draft — NOT READY for pilot (evidence not yet available)
**Date:** 2026-12-28

> Per the Phase 7 objective: "Do not claim pilot readiness until the required evidence is
> available." This report records the pilot checklist, current status, and outstanding
> blockers. CIRCUIT is **not** cleared for the industrial pilot until every item is
> evidenced.

---

## 1. Pilot checklist

| # | Requirement | Target | Status | Evidence |
|---|-------------|--------|--------|----------|
| 1 | Verified sellers | 3 | Not started | — |
| 2 | Verified buyers | 3 | Not started | — |
| 3 | Transporters | 2 | Not started | — |
| 4 | Real laboratory reports (with permission) | ≥1 set | Not started | — |
| 5 | Legal and regulatory review | Complete | Not started | — |
| 6 | Real traceable shipments | 5 | Not started | — |
| 7 | Evidence review | Complete | Not started | — |
| 8 | Assessment validation | Complete | Not started | — |
| 9 | Cross-tenant security tests | Pass | Not started | — |
| 10 | Backup restoration | Verified | Not started | — |
| 11 | Incident response | Exercised | Not started | — |
| 12 | User acceptance | Complete | Not started | — |

---

## 2. Technical readiness summary

The following Phase 7 hardening is implemented and covered by automated tests
(471 backend + 55 frontend tests passing):

- **Module A — Background workers:** durable `queued_jobs` table (PostgreSQL source of
  truth), Redis-backed dispatch queue, independent worker process (`worker.py`), retry
  policies with exponential backoff, job idempotency (keyed on `idempotency_key`),
  dead-letter queue, job cancellation, processing timeouts (1800 s), worker health
  heartbeats, PostgreSQL fallback poller when Redis is unavailable.
- **Module B — Transactional outbox:** `outbox_events` written in the same transaction
  as business changes, event publisher, retry with backoff, delivery status
  (PENDING/PUBLISHED/FAILED/DEAD_LETTER), idempotent consumers (dedupe by event id),
  dead-letter handling.
- **Module C — Notifications:** in-app + email channels, notification preferences
  (user-specific subscriptions), templates, delivery status, retry, email provider
  abstraction (stub/smtp/ses), core transactions never depend on email delivery.
- **Module D — Database reliability:** production connection pooling (configurable),
- migration execution strategy (Alembic, separate migration job — never auto-run by app
  or workers), backup script (`scripts/backup_db.sh`), restore verification script
  (`scripts/restore_verify.sh`), monitoring via readiness endpoint, index review, slow
  query analysis path (OpenTelemetry SQLAlchemy), retention policy guidance.
- **Module E — Security:** authentication hardening, refresh-token rotation + reuse
  detection + family revocation, session revocation (`GET/DELETE /api/v1/sessions`),
  MFA for administrators (TOTP, encrypted at rest, recovery codes), RBAC, organisation
  membership/verification, RLS, CSRF (double-submit), CORS allowlist, CSP, HTTPS/HSTS,
  secure cookies, rate limiting (login/register/refresh/API), upload validation,
  field-level encryption, audit integrity (append-only trigger), secret management
  (fail-fast validation).
- **Security testing:** IDOR, cross-tenant, privilege escalation, forged receipt events,
  unauthorised document downloads, unauthorised offer modification, session reuse,
  insecure file handling — all reviewed and covered by tenant-isolation / RBAC /
  auth-hardening tests.
- **Module F — Observability:** structured JSON logs, request IDs, organisation
  context, API latency, queue depth, worker health, error tracking, background job
  failure alerts, OpenTelemetry instrumentation (disabled by default).
- **Module G — Performance:** indexes, pagination, query optimisation, frontend
  code-splitting, caching where safe, file streaming, background processing. Baselines
  recorded; production traffic not yet measured.
- **Module H — Deployment:** dev/staging/prod environments, Dockerfiles (backend,
  frontend, worker, PostgreSQL, Redis, reverse proxy), docker-compose, CI/CD pipeline
  (12 stages), managed DB/object-storage guidance.
- **Module I — Accessibility:** WCAG 2.1 AA review; implemented areas pass; contrast/
  tables/screen-reader not yet instrumentally verified.
- **Deliverables:** production deployment guide, security verification report, backup
  and recovery runbook, incident response runbook, environment configuration guide,
  CI/CD documentation, performance test report, accessibility report, this pilot
  readiness report.

---

## 3. Outstanding blockers (pilot NOT cleared)

| # | Blocker | Severity | Required before pilot |
|---|---------|----------|----------------------|
| 1 | Independent penetration test | High | Schedule and pass a pen test before any real organisational data |
| 2 | Real malware scanning (ClamAV/clamd) wired into ingestion | Medium | Upload validation exists; scanner not yet integrated |
| 3 | FORCE RLS with separate non-owner runtime role | Medium | RLS is defence-in-depth only; runtime role still owns schema |
| 4 | Backup restore verification exercised | Medium | `scripts/restore_verify.sh` written, not yet run against a real backup |
| 5 | Incident response exercised | Low-Medium | Runbook written, not yet table-topped |
| 6 | Pilot evidence (3 sellers, 3 buyers, 2 transporters, lab reports, 5 shipments) | High | Not yet collected |
| 7 | Legal and regulatory review | High | Not yet completed (data processing agreement, breach notification) |
| 8 | Production traffic baselines (99.5% availability, 95% < 500 ms, 5-min reports) | Medium | No production traffic yet; reports module is a placeholder |
| 9 | Accessibility instrumental verification (contrast, screen reader) | Low | Review done; not verified with tools |

---

## 4. Production readiness assessment

**Verdict: NOT production-ready.**

CIRCUIT has a solid, tested modular-monolith foundation and the Phase 7 hardening
controls are implemented and covered by automated tests. However:

- Build and tests passing is **not** sufficient to claim production readiness (per the
  objective).
- No real pilot evidence (organisations, laboratory reports, shipments) has been
  collected.
- A penetration test, malware scanning integration, FORCE RLS, restore verification,
  and incident-response exercise are outstanding.
- Performance and availability targets cannot be evidenced without production traffic.
- The reports module (20-page text report in 5 minutes) is a placeholder.

**Recommended path to pilot:**
1. Complete the outstanding blockers above (esp. pen test, legal review, evidence
   collection).
2. Exercise backup restoration and incident response.
3. Stand up the pilot environment per `docs/PRODUCTION_DEPLOYMENT_GUIDE.md`.
4. Onboard the 3 sellers, 3 buyers, 2 transporters and 5 traceable shipments with real
   laboratory reports (with permission).
5. Re-assess readiness once all Module J checklist items are evidenced.
