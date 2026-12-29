# CIRCUIT — Production Backup & Restore Report

**Audit date:** 2026-12-28/29
**Status:** PASS for local unencrypted backup/restore roundtrip; BLOCKED for encrypted/offsite backup. Overall production backup gate: PARTIAL.

## Scripts reviewed and repaired

Files: `scripts/backup_db.sh`, `scripts/restore_verify.sh`.

Defects fixed:
- SQLAlchemy URL (`postgresql+psycopg://...`) now normalized to libpq URI; credentials parsed robustly via Python `urlsplit`/`unquote` in restore script (handles URL-encoded passwords).
- Credentials redacted from log output.
- `psql` restore and smoke commands use `-v ON_ERROR_STOP=1`; failures propagate under `set -euo pipefail`.
- Backup compressed with gzip and verified with `gzip -t`.
- Restore refuses unsafe database names and requires name contains `verify` before dropping.
- Backup fails if `BACKUP_ENCRYPTION_KEY` set but `age` missing, or `S3_BACKUP_BUCKET` set but `aws`/`gsutil` missing.
- Restore script restores into throwaway DB, checks connectivity, core tables (`organisations`, `users`, `refresh_tokens`, `audit_events`), PostGIS presence, then drops throwaway DB.

## Executed roundtrip

1. Inserted probe row into source disposable DB `circuit_migration_verify`: organisation `BACKUP PROBE ORG` / `backup-probe-org`.
2. Ran:
   ```bash
   bash scripts/backup_db.sh "postgresql://circuit_user:circuit_pass@localhost:5432/circuit_migration_verify" <backup-dir>
   ```
   Result: PASS — backup `circuit_backup_20261228T175359Z.sql.gz`, gzip verified, credentials redacted.
3. Ran:
   ```bash
   bash scripts/restore_verify.sh <backup-file> "postgresql://circuit_user:circuit_pass@localhost:5432/circuit_restore_verify"
   ```
   Result: PASS — `[restore-verify] OK: backup restored and verified (postgis 3.7.1)`.
4. Independent compare restore into `circuit_restore_compare_verify` and compared all public tables (evidence `backup-restore-evidence.json`).

## Compare results

| Metric | Source | Restored | Match |
|---|---|---|---|
| Tables compared | 136 | 136 | YES |
| Total rows | 8,503 | 8,503 | YES |
| Row-count mismatches | — | — | **0** |
| Probe row present | yes | yes | YES |
| `alembic_version` | `0040_malware_scanning` | `0040_malware_scanning` | YES |
| PostGIS version | 3.7.1 | 3.7.1 | YES |
| RLS-enabled tables | 62 | 62 | YES |
| `organisations` rows | 1 | 1 | YES |
| `match_scoring_configs` rows | 1 | 1 | YES |
| `spatial_ref_sys` rows | 8,500 | 8,500 | YES |

Non-zero tables in disposable DB: `alembic_version` (1), `match_scoring_configs` (1), `organisations` (1), `spatial_ref_sys` (8,500).

## Blocked / unverified

| Item | Status | Reason |
|---|---|---|
| Encrypted backup with `age` | BLOCKED | `age` not installed locally; script fails correctly when key set without age |
| Offsite object storage upload (S3/GCS) | BLOCKED | No credentials/bucket/tooling |
| Point-in-time recovery / WAL archiving | NOT VERIFIED | Local Postgres not configured for WAL archival |
| Restore into managed production-like PostgreSQL version | BLOCKED | No staging infrastructure |
| Key management/rotation for backup encryption | NOT IMPLEMENTED | No secrets manager/KMS |
| Automated scheduled backups + retention + monitoring | NOT VERIFIED | No scheduler/alerting infrastructure |
| Ransomware/immutability protection | NOT VERIFIED | No object-lock/versioning policy |

## Evidence

`/private/var/folders/d9/2l__tx31251fjff54rhrt1bc0000gn/T/opencode/backup-restore-evidence.json`, backup file under `.../opencode/backups/`.

## Next action

Install/configure `age` or cloud KMS, configure versioned object storage with least-privilege upload credentials, schedule backups, test encrypted restore and offsite restore on staging, and verify retention/immutability and monitoring alerts.
