# CIRCUIT — Incident Response Runbook

**Phase 7 — Production Hardening**
**Status:** Draft for industrial pilot

This runbook defines how CIRCUIT detects, responds to, and recovers from security and
operational incidents during the pilot. It is intentionally concise; expand it after the
first incident review.

---

## 1. Severity levels

| Severity | Definition | Response time | Escalate to |
|----------|-----------|---------------|-------------|
| **Critical** | Data breach, credential leak, full service outage, cross-tenant data exposure | < 15 min | CISO + platform lead |
| **High** | Auth failure, failed backups, worker queue stuck, degraded API (>500 ms p95) | < 1 hour | Platform lead |
| **Medium** | Minor bug, non-critical feature broken, single-user issue | < 4 hours | On-call engineer |
| **Low** | Cosmetic, documentation | Next business day | Team |

---

## 2. Detection

Sources of detection:
- Application logs (structured JSON) — errors, `auth.refresh_token_reuse_detected`,
  `job_dead_letter`, `request_failed`.
- Health/readiness endpoint (`GET /api/v1/health/ready`) returning 503.
- Queue depth and worker health in readiness `checks.queue_depth` / `checks.active_workers`.
- Backup failure alerts (`scripts/backup_db.sh` exit code).
- User reports via support channel.

---

## 3. Response process

### 3.1 Declare
- Open an incident record (timestamp, severity, reporter, affected systems).
- Assign an incident commander.

### 3.2 Contain
- **Compromised credentials:** rotate `JWT_SECRET_KEY`, revoke all refresh tokens
  (`DELETE /api/v1/sessions` per user or rotate JWT secret which invalidates access tokens),
  force password reset.
- **Cross-tenant / data leak:** identify affected organisations, revoke their sessions,
  preserve audit logs for forensics.
- **Service outage:** roll back the backend/worker/frontend image to the previous tag.
- **Malicious upload:** quarantine the document (set `industrial_documents.status` to
  `ARCHIVED`/soft-delete), revoke access grants.

### 3.3 Investigate
- Query `audit_events` (append-only, tamper-evident) for the actor, organisation, action,
  entity, and time window.
- Review structured logs correlated by `X-Request-ID`.
- Check `refresh_tokens` for reuse events (`auth.refresh_token_reuse_detected`).
- Check `queued_jobs`/`outbox_events` for stuck or dead-lettered items.

### 3.4 Eradicate
- Remove malicious code/config, rotate exposed secrets, patch vulnerabilities.
- Re-run `alembic check` and the security test suite before redeploy.

### 3.5 Recover
- Restore service from the previous known-good image or verified backup.
- Verify `GET /api/v1/health` and `/health/ready` return ok.
- Confirm affected organisations can authenticate and their data is intact.

### 3.6 Post-incident
- Write a post-mortem: timeline, root cause, impact, corrective actions.
- Update runbooks and test coverage.
- Track corrective actions to closure.

---

## 4. Specific playbooks

### 4.1 Refresh-token reuse detected
- Event: `auth.refresh_token_reuse_detected`.
- Action: the entire token family is already revoked. Force the user to re-authenticate
  (login). Investigate whether the token was stolen (log location, user agent).
- If widespread: rotate `JWT_SECRET_KEY` and advise all users to re-login.

### 4.2 Cross-tenant access (IDOR) attempt
- Action: `GET /organisations/{id}` / document endpoints return `404` without leaking
  existence. Log the attempt with `X-Request-ID`. Alert on repeated 404s from one actor.
- Review the actor's audit trail; revoke their sessions if malicious.

### 4.3 Worker queue stuck / dead-letter spike
- Check `GET /api/v1/health/ready` → `checks.queue_depth`, `checks.active_workers`.
- If Redis down: jobs remain durable in PostgreSQL; the worker's PG fallback poller
  processes them once Redis returns.
- If dead-lettered: inspect `queued_jobs.error_code`/`error_message`, fix the root cause,
  then manually requeue (`status = 'PENDING'`, `next_run_at = now()`).

### 4.4 Backup failure
- Run `scripts/backup_db.sh` manually.
- If failing, check credentials, object-storage permissions, disk space.
- Do not run schema migrations until a verified backup exists.

### 4.5 Suspected data breach
- Treat as Critical. Preserve `audit_events` (append-only). Rotate all secrets.
- Notify affected organisations per legal/regulatory obligations (see pilot readiness).
- Engage legal counsel before any external disclosure.

---

## 5. Communication

- Internal: incident channel + on-call paging.
- Affected organisations: notify within the timeframe required by the pilot's data
  processing agreement (recommend ≤ 72 hours for confirmed personal-data breaches).
- Regulatory: per applicable industrial/environmental reporting obligations (pilot legal
  review must define these).

---

## 6. Post-incident checklist

- [ ] Incident record completed with timeline and severity.
- [ ] Root cause identified and documented.
- [ ] Corrective actions created and assigned.
- [ ] Audit logs preserved and reviewed.
- [ ] Customers/organisations notified (if required).
- [ ] Runbook updated based on lessons learned.
- [ ] Test coverage added for the failure mode.
