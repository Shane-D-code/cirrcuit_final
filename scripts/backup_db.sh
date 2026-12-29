#!/usr/bin/env bash
#
# CIRCUIT PostgreSQL backup automation (Module D — Database Reliability).
#
# Creates a compressed, encrypted backup of the CIRCUIT database (including
# PostGIS extension metadata) and writes it to a local directory or an
# object-storage bucket (via `aws s3` / `gsutil` if configured).
#
# Usage:
#   ./scripts/backup_db.sh [DB_URL] [BACKUP_DIR]
#
# Environment:
#   DATABASE_URL       SQLAlchemy URL (postgresql+psycopg://...) or plain pg URL
#   BACKUP_DIR         local directory (default: ./backups)
#   BACKUP_ENCRYPTION_KEY  if set, encrypts the backup with age
#   S3_BACKUP_BUCKET   if set, also uploads to this bucket
set -euo pipefail
umask 077

DB_URL="${1:-${DATABASE_URL:-postgresql://circuit_user:circuit_pass@localhost:5432/circuit}}"
BACKUP_DIR="${2:-${BACKUP_DIR:-./backups}}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP_FILE="${BACKUP_DIR}/circuit_backup_${TIMESTAMP}.sql.gz"

# Normalise SQLAlchemy driver URL to a libpq-compatible URI. The URI carries
# the (URL-encoded) password so libpq handles special characters correctly.
if [[ "${DB_URL}" == postgresql+psycopg://* ]]; then
  PG_URL="postgresql://${DB_URL#postgresql+psycopg://}"
else
  PG_URL="${DB_URL}"
fi

# Never print credentials to logs.
DISPLAY_URL="$(printf '%s' "${PG_URL}" | sed -E 's#^([a-z]+://)[^/@]*@#\1***@#')"

mkdir -p "${BACKUP_DIR}"

echo "[backup] Starting backup of ${DISPLAY_URL} -> ${BACKUP_FILE}"

# pg_dump plain SQL (custom format would prevent text grepping in restore verification).
# --no-owner --no-privileges keeps the backup portable across roles.
pg_dump \
  --dbname="${PG_URL}" \
  --no-owner \
  --no-privileges \
  --verbose \
  | gzip > "${BACKUP_FILE}"

# Verify the compressed output is readable before keeping it.
gzip -t "${BACKUP_FILE}"

# Optional encryption at rest.
if [[ -n "${BACKUP_ENCRYPTION_KEY:-}" ]]; then
  if ! command -v age >/dev/null 2>&1; then
    echo "[backup] ERROR: BACKUP_ENCRYPTION_KEY is set but age is not installed" >&2
    exit 1
  fi
  enc_file="${BACKUP_FILE}.age"
  printf '%s\n' "${BACKUP_ENCRYPTION_KEY}" | age -p -o "${enc_file}" "${BACKUP_FILE}"
  rm -f "${BACKUP_FILE}"
  BACKUP_FILE="${enc_file}"
fi

# Optional upload to object storage.
if [[ -n "${S3_BACKUP_BUCKET:-}" ]]; then
  if command -v aws >/dev/null 2>&1; then
    aws s3 cp "${BACKUP_FILE}" "s3://${S3_BACKUP_BUCKET}/backups/$(basename "${BACKUP_FILE}")"
  elif command -v gsutil >/dev/null 2>&1; then
    gsutil cp "${BACKUP_FILE}" "gs://${S3_BACKUP_BUCKET}/backups/$(basename "${BACKUP_FILE}")"
  else
    echo "[backup] ERROR: S3_BACKUP_BUCKET is set but neither aws nor gsutil found" >&2
    exit 1
  fi
fi

echo "[backup] Complete: ${BACKUP_FILE}"
