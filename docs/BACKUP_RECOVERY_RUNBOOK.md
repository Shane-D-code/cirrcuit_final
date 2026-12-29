# CIRCUIT — Backup and Recovery Runbook

**Phase 7 — Module D (Database Reliability)**
**Status:** Draft for industrial pilot
**Database:** PostgreSQL 18 + PostGIS 3.7

---

## 1. Backup strategy

| Item | Policy |
|------|--------|
| Full backup frequency | Daily (off-peak), plus before every migration |
| Retention | 35 days daily, 4 weekly, 1 monthly (adjust per regulatory need) |
| Encryption | Optional age encryption via `BACKUP_ENCRYPTION_KEY` |
| Storage | Local `./backups` and/or object storage (`S3_BACKUP_BUCKET`) |
| Verification | Weekly restore verification (`scripts/restore_verify.sh`) |
| What is backed up | Full `circuit` database including PostGIS extension and all schemas |

Backups are logical (`pg_dump` plain SQL) so they are portable across PostgreSQL minor
versions and can be inspected/restored selectively.

---

## 2. Taking a backup

```bash
# Local (development / single-node)
./scripts/backup_db.sh

# With explicit database URL and destination
./scripts/backup_db.sh \
  "postgresql://circuit_user:PASS@db.example.com:5432/circuit" \
  /mnt/backups

# Encrypted + object storage
BACKUP_ENCRYPTION_KEY=... S3_BACKUP_BUCKET=circuit-backups ./scripts/backup_db.sh
```

Output: `circuit_backup_<UTC>.sql.gz` (or `.sql.gz.age` when encrypted).

---

## 3. Restoring a backup

### 3.1 Full restore to a new database

```bash
# Create the target database
createdb -h <host> -U circuit_user circuit_recovery

# Decompress / decrypt then pipe to psql
gunzip -c circuit_backup_20260101T000000Z.sql.gz \
  | psql -h <host> -U circuit_user -d circuit_recovery
```

If encrypted with age:
```bash
age -d circuit_backup_...sql.gz.age | gunzip | psql -h <host> -U circuit_user -d circuit_recovery
```

### 3.2 Restore verification (recommended before promoting)

```bash
./scripts/restore_verify.sh circuit_backup_20260101T000000Z.sql.gz \
  "postgresql://circuit_user:PASS@localhost:5432/circuit_restore_verify"
```

This restores into a throwaway database, asserts core tables and PostGIS exist, then drops
the throwaway database. Exit code 0 = verified.

---

## 4. Point-in-time recovery (PITR)

For the pilot, logical daily backups are sufficient. For production with stricter RPO,
enable PostgreSQL WAL archiving (`archive_mode`, `archive_command`) and take periodic base
backups (`pg_basebackup`), then recover to a specific timestamp with `pg_receivewal` /
`recovery_target_time`.

---

## 5. Retention and cleanup

Retention is operational (not automated in this script). Example cleanup cron:

```bash
# Keep 35 days of daily backups
find ./backups -name "circuit_backup_*.sql.gz*" -mtime +35 -delete
```

Object-storage lifecycle rules should expire old versions per the same policy.

---

## 6. Recovery point / recovery time objectives (pilot)

| Objective | Target | Notes |
|-----------|--------|-------|
| RPO | 24 hours | Daily backup; more frequent if transaction volume grows |
| RTO | 4 hours | Restore + verification + DNS cutover |
| Verification | Weekly | `scripts/restore_verify.sh` |

---

## 7. Responsibilities

- **DBA:** schedule backups, monitor backup success, test restores, manage retention.
- **Platform:** operate backup scripts, object-storage lifecycle, alerting on backup failure.
- **Security:** manage `BACKUP_ENCRYPTION_KEY`, ensure backups do not leak to public buckets.

---

## 8. Incident: backup failure

1. Check the backup script logs and cron/systemd status.
2. Verify database connectivity and `pg_dump` access.
3. Take a manual backup immediately.
4. Alert on-call; do not proceed with schema migrations until a verified backup exists.

---

## 9. Incident: data loss / corruption

1. Stop write traffic (scale backend to 0 or enable read-only mode).
2. Identify the corruption point (binlog/application logs).
3. Restore the most recent verified backup to a new database.
4. Verify with `scripts/restore_verify.sh` and application smoke tests.
5. Cut over application to the restored database; rotate credentials.
6. Write a post-incident report (see incident response runbook).
