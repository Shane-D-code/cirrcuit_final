# CIRCUIT — Production Incident Response Runbook

**Audit date:** 2026-12-28/29
**Status:** DRAFT / NOT OPERATIONALLY VALIDATED. This consolidates existing incident guidance; contact rota, paging, staging verification, and tabletop exercise are not established.

## Severity classes

| Severity | Definition | Response target |
|---|---|---|
| SEV1 | Data breach/cross-tenant exposure, production outage, destructive data loss, active exploitation | Immediate page; incident commander assigned; exec/security/legal notified |
| SEV2 | Major feature degradation, worker/queue backlog, malware scanner unavailable in production, failed deployment | Page on-call; mitigate within hours |
| SEV3 | Minor degradation, single-tenant issue with workaround, non-critical job failure | Ticket + normal on-call response |
| SEV4 | Cosmetic/docs issue | Backlog |

## Detection sources

- Health/readiness alerts (`/api/v1/health`, `/api/v1/health/ready`), worker/queue backlog, outbox dead-letter, malware scanner unavailable, error-rate/latency alerts, audit/security alerts, backup failure alerts.
- Current gap: external monitoring/alert routing not configured/verified; only structured logs observed locally.

## First response checklist

1. Acknowledge incident; assign incident commander and scribe; open incident channel/timeline.
2. Confirm severity and affected tenants/systems; avoid destructive actions before preserving evidence.
3. Contain: disable ingestion if malware/abuse involved; revoke sessions/rotate credentials if auth compromise suspected; isolate compromised hosts/workers; block abusive IPs/keys at edge.
4. Communicate initial status internally; notify legal/privacy if personal/tenant data exposure is suspected.
5. Mitigate using known runbooks below; record commands/decisions/time stamps in timeline.
6. Verify recovery: health/readiness, auth/tenant probes, queue/outbox health, document scan status, failed-job replay, key business flows.
7. Post-incident: root-cause review within 5 business days, remediation tickets/owners/deadlines, update runbook/tests.

## Scenario quick guides

### Cross-tenant data exposure (CRITICAL — relevant to open RLS finding)
- Treat as SEV1 data breach until scope proven.
- Revoke compromised credentials; disable affected API routes if necessary; capture DB query/access logs; determine tenants/rows exposed.
- Do not rely on DB RLS (currently FAILS per `RLS_RUNTIME_VERIFICATION.md`); application scoping is the current barrier.
- Notify security/legal/privacy per contractual/regulatory obligations; rotate JWT/refresh secrets if token compromise possible.

### Auth/session compromise
- Revoke refresh-token families/user sessions; rotate `SECRET_KEY` (invalidates access tokens); force password/MFA reset; review audit events; block suspicious IPs.

### Worker/queue backlog or poison job
- Check `/api/v1/health/ready` queue depths and worker availability.
- Inspect `queued_jobs` status/attempts/errors; scale workers; retry failed jobs; move poison jobs to dead-letter; repair code/config before replay.
- Verify outbox relay progress and idempotency.

### Malware scanner unavailable / infected upload
- Scanning is fail-closed; ingestion will reject/block processing when scanner unavailable.
- Restore ClamAV service/signatures; check `/health`? verify scanner via test file; inspect `malware_scan_records` and quarantine; audit affected document IDs; notify security if a malicious file reached storage/processing.
- Re-scan documents before clearing quarantine.

### Database outage/corruption
- Follow `DISASTER_RECOVERY_PLAN.md`; restore to isolated DB first; run `scripts/restore_verify.sh`; validate migration revision/PostGIS/row counts; fail over only after verification.

### Failed deployment / bad migration
- Roll back to previous known-good image; if schema changed incompatibly, restore backup; verify `alembic check`/migration gates were run; document rollback.

### Dependency/security advisory exploited
- Identify affected component/version; isolate surface; apply patch/mitigation; rotate secrets if exfiltration suspected; verify with audit and regression tests.

## Notification and escalation

- Fill before production: primary/secondary on-call, security lead, DBA, platform lead, legal/privacy contact, customer communications owner; use approved channels; maintain incident log.
- Regulatory/contractual breach notification deadlines must be confirmed by legal (not available in audit).

## Evidence retention

Preserve logs (API/worker/audit), snapshots, affected records, commands run, timeline, and final report. Do not destroy forensic evidence.

## Open gaps

- No paging/on-call/status page configured.
- No tabletop exercise incident drill performed.
- No staging environment to rehearse.
- No legal/privacy notification matrix approved.
