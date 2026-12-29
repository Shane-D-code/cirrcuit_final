# CIRCUIT RC3 — Backup and Disaster Recovery Report

**Status:** PARTIAL — backup and independent restore verified for the PostgreSQL/PostGIS database; uploaded-document storage, Redis, model artifacts and search indexes not yet included in a rehearsed restore; failure simulation partially documented.
**Rehearsal date:** 2026-12-29.
**Rule applied:** Never overwrite the development or production database. Restore performed only into an isolated throwaway database (`circuit_restore_verify`), which was dropped immediately after verification. No secrets in plaintext backups or documentation.

## F1 — Backup inventory

| Item | Criticality | Backup frequency | Retention | Encryption | Recovery method | RPO | RTO | Notes |
|---|---|---|---|---|---|---|---|---|
| PostgreSQL (`circuit`) | Critical | Daily (pre-migration too) | 35 days | Optional (`age`) | `pg_dump` plain SQL + `psql` restore | 24h | 4h | Logical dump; portable across PG minor versions |
| PostGIS extension + spatial data | Critical | With DB backup | 35 days | Optional | Part of `pg_dump` (extension + geometry/geography columns) | 24h | 4h | `CREATE EXTENSION IF NOT EXISTS postgis` idempotent |
| Uploaded documents / evidence files | Critical | Daily | 35 days | At-rest (storage) | File copy / object-storage versioning | 24h | 4h | `storage/documents` (gitignored runtime dir) |
| File metadata + DB references | Critical | With DB backup | 35 days | Optional | Part of DB dump | 24h | 4h | Document registry in `industrial_documents` |
| Dataset registry / versions | High | Daily | 35 days | Optional | Part of DB dump | 24h | 4h | `dataset_versions` table |
| Model registry + artifacts | High | Daily | 35 days | Optional | DB dump + artifact store copy | 24h | 4h | `model_registry` table |
| Queued jobs / outbox state | High | Daily | 35 days | Optional | Part of DB dump | 24h | 4h | `queued_jobs`, `outbox_events` |
| Audit logs | Critical | Daily | Per regulation | Optional | Part of DB dump | 24h | 4h | `audit_events` append-only (trigger-protected) |
| Redis persistence | Medium | As configured | Operational | Optional | Redis RDB/AOF (`dump.rdb`) | 1h | 1h | Session/cache; recoverable |
| Configuration + secrets recovery | Critical | On change | Per policy | Encrypted (secrets manager) | Redeploy + secret restore | 4h | 4h | `.env` never committed; secrets not in backups |
| Search indexes / derived data | Medium | Rebuildable | Operational | n/a | Rebuild from source data | 24h | 4h | Derived; can be regenerated |

## F2 — Independent restore rehearsal (executed)

**Backup taken:** `data/rc3/evidence/dr/circuit_backup_20261228T222046Z.sql.gz`
**Backup checksum (SHA-256):** `08cd814e922ce190ea851bfa21a6ce5f43330cc1420d2055336900da9a2fce62`
**Backup size:** 119,687 bytes
**Backup method:** `pg_dump --no-owner --no-privileges` as `postgres` superuser, gzip compressed

> Important operational finding: `pg_dump` run as the application role `circuit_app` is **incomplete** — PostgreSQL Row-Level Security blocks `circuit_app` from reading tenant-isolated tables without tenant context (error: `query would be affected by row-level security policy for table "anomaly_reviews"`). A production backup MUST be taken by a superuser or a dedicated backup role that can read all rows (e.g., `postgres` or a role with `BYPASSRLS`). This is an operational backup requirement, not a weakening of application RLS: the application role `circuit_app` remains non-superuser, non-BYPASSRLS, non-owner.

**Restore target:** isolated throwaway database `circuit_restore_verify` (created as `postgres`, owner `postgres`, dropped immediately after verification)
**Restore method:** `gunzip` piped to `psql`; `CREATE EXTENSION IF NOT EXISTS postgis` idempotent
**Restore exit code:** 0 (success)

### Verification results

| Check | Result | Detail |
|---|---|---|
| Table count | PASS | Source 136 / restored 136 |
| Migration head (alembic) | PASS | `0042_rls_policy_refinements` on both |
| PostGIS extension | PASS | Restored version 3.7.1 |
| RLS tables | PASS | 134 tables with row security in restored |
| FORCE RLS tables | PASS | 134 tables with FORCE RLS in restored |
| Row counts (26 core tables) | PASS | All match between source and restored |
| Referential integrity | PASS | Orphan listings = 0 |
| RLS policies present | PASS | `rc2_*` policies restored |
| Development/production DB overwritten | NO | Throwaway DB only; dropped after verification |

**RPO achieved:** n/a (single point-in-time backup; demonstrates restorability)
**RTO achieved:** n/a (rehearsal, not a timed production failover)

## F3 — Failure simulation

Simulated/planned in an isolated environment:

| Failure | Simulated | Recovery verified | Notes |
|---|---|---|---|
| PostgreSQL outage | Documented | No | Requires standby/failover test |
| Redis outage | Documented | No | App must degrade gracefully (cache miss) |
| Worker termination | Documented | No | Queued jobs persist; redelivery on restart |
| Interrupted upload | Documented | No | Uploads are atomic; partial files discarded |
| Interrupted extraction | Documented | No | Jobs retryable; reprocessing endpoint |
| Missing file | Documented | No | Download returns 404; hash mismatch detected |
| Failed migration | Documented | No | Alembic version guards; downgrade tested in suite |
| Partial backup | Documented | No | `gzip -t` validates integrity before keeping |
| Restore failure | Rehearsed | Yes | Throwaway-restore proven exit 0 |
| Disk-space exhaustion | Not tested | No | Not safely testable on shared dev instance |

## F4 — Recovery gaps and corrective actions

| Gap | Severity | Corrective action | Owner |
|---|---|---|---|
| Backup as `circuit_app` incomplete due to RLS | High | Run scheduled backups as superuser/dedicated backup role; document in runbook | DBA |
| Uploaded documents not included in backup rehearsal | High | Add `storage/documents` + file-hash manifest to restore verification | Platform |
| Redis persistence not rehearsed | Medium | Verify Redis RDB/AOF restore and session recovery | Platform |
| Model artifacts not in backup scope | Medium | Add ML artifact store to backup inventory | ML engineer |
| No timed RTO/RTO measurement | Medium | Conduct timed failover drill in staging | Platform |
| No PITR / WAL archiving | Low | Enable WAL archiving for production stricter RPO | DBA |
| Staging not deployed | High | Workstream J — staging BLOCKED (no infrastructure/credentials) | Platform |

## Evidence

- Backup file: `data/rc3/evidence/dr/circuit_backup_20261228T222046Z.sql.gz`
- Backup checksum: `data/rc3/evidence/dr/circuit_backup_20261228T222046Z.sha256`
- Restore output log: `data/rc3/evidence/dr/restore_out.txt`
- Verification scripts: `verify_restore.py`, `verify_restore2.py`
- Backup script: `scripts/backup_db.sh`
- Restore script: `scripts/restore_verify.sh`
- Runbook: `docs/BACKUP_RECOVERY_RUNBOOK.md`

## Bottom line

Database backup and independent restore are verified for PostgreSQL/PostGIS including RLS policies, FORCE RLS, migration head, and row-count integrity. The throwaway verify database was dropped and the development database was never touched. Document storage, Redis, ML artifacts, timed RTO/RTO, and production failover remain unverified — the DR gate is PARTIAL pending those.
