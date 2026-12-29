# CIRCUIT — Disaster Recovery Plan

**Audit date:** 2026-12-28/29
**Status:** PLAN DOCUMENTED / NOT TESTED END-TO-END. Local unencrypted restore is verified; infrastructure failover, offsite/encrypted restore, and RTO/RPO drills are not performed.

## Recovery objectives (proposed — require business approval)

| Tier | Component | Proposed RPO | Proposed RTO | Current capability |
|---|---|---|---|---|
| Critical | PostgreSQL + PostGIS (tenants, documents metadata, compliance, orders) | <=15 min via continuous WAL/PITR + daily snapshot | <=4 hours | Daily logical dump script verified locally; **no WAL/PITR** |
| Critical | Uploaded document objects | <=15 min | <=4 hours | Local filesystem only; no replication/versioning verified |
| High | Redis queues / outbox | <=5 min replayable from DB outbox/jobs | <=2 hours | DB outbox/jobs tables persist state; worker restart untested in staging |
| High | API/worker compute | Stateless redeploy | <=1 hour | Dockerfiles exist but Docker daemon unavailable; no IaC manifests verified |
| Medium | ML model/data artifacts | daily snapshot | <=24 hours | No model artefacts in registry; datasets absent |
| Medium | Audit logs | <=15 min | <=8 hours | Append-only DB table; backup included in dump |

## Scenarios and runbooks

### 1. Database corruption / accidental data loss
1. Stop writes/API (or put in maintenance mode).
2. Snapshot damaged instance for forensics.
3. Restore latest verified logical backup or PITR backup to a new instance.
4. Validate: `alembic current`, PostGIS extension, key table counts, tenant probes, append-only audit trigger.
5. Run `scripts/restore_verify.sh <backup> <verify-db-url>` first in isolated DB.
6. Point API via secrets/config to restored DB; monitor errors; document incident.

### 2. Hosted region outage
1. Declare incident; notify stakeholders per `PRODUCTION_INCIDENT_RESPONSE_RUNBOOK.md`.
2. Provision recovery region from IaC/container images (not yet implemented/verified).
3. Restore DB from offsite encrypted backup/PITR; restore object storage from replica.
4. Deploy API/worker/frontend; rotate credentials if compromise suspected.
5. Verify readiness/health, tenant isolation probes, critical workflows; redirect traffic via DNS.
6. *Gap: no multi-region infrastructure, offsite backups, or restored staging drill exists yet.*

### 3. Ransomware / malicious document incident
1. Isolate affected workers/storage; preserve evidence.
2. Disable ingestion; scan quarantine records; identify affected documents via `malware_scan_records`.
3. Restore from immutable/offsite backup to clean environment; rotate all secrets.
4. Re-enable scanning with updated ClamAV signatures; re-scan stored documents before release.

### 4. Failed deployment / bad migration
1. Roll back application to previous image tag (pipeline/automation not implemented).
2. If migration is backward-incompatible, restore DB or run verified downgrade only on disposable/staging first.
3. Validate health/readiness + key flows; record rollback timeline.

## Backup policy (target)

- Daily full logical backup (or managed snapshot) + continuous WAL/PITR.
- Encrypted at rest (age/KMS) and in transit; offsite in versioned/immutable bucket.
- Retention: e.g., daily 14 days, weekly 8 weeks, monthly 12 months (requires legal/business approval).
- Quarterly restore drill including full application smoke and tenant-isolation verification.
- Monitor backup job success, backup age, restore test status; alert on failure/missing.

## Communication and roles

- Incident commander, DB recovery owner, security lead, communications owner, legal/compliance contact (names/contacts must be filled before production).
- Status updates at defined cadence; post-incident review within 5 business days.

## Verification status

| Drill | Status |
|---|---|
| Local dump/restore + count compare | PASS (`PRODUCTION_BACKUP_RESTORE_REPORT.md`) |
| Encrypted/offsite restore | BLOCKED (no age/object storage) |
| PITR/WAL restore | NOT CONFIGURED / NOT TESTED |
| Full staging failover/DR drill | BLOCKED (no staging) |
| RTO/RPO measured in drill | NOT MEASURED |

**Production DR readiness: NOT READY.**
