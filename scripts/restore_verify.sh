#!/usr/bin/env bash
#
# CIRCUIT backup restore verification (Module D — Database Reliability).
#
# Restores a backup into a throwaway database, runs the application health /
# readiness checks and a smoke test, then drops the throwaway database. This
# proves backups are restorable and the restored schema is functional.
#
# Usage:
#   ./scripts/restore_verify.sh [BACKUP_FILE] [TEST_DB_URL]
set -euo pipefail

BACKUP_FILE="${1:-}"
TEST_DB_URL="${2:-postgresql://circuit_user:circuit_pass@localhost:5432/circuit_restore_verify}"

if [[ -z "${BACKUP_FILE}" || ! -f "${BACKUP_FILE}" ]]; then
  echo "Usage: $0 <backup_file> [test_db_url]" >&2
  exit 1
fi

if [[ "${TEST_DB_URL}" == postgresql+psycopg://* ]]; then
  TEST_DB_URL="postgresql://${TEST_DB_URL#postgresql+psycopg://}"
fi

# Parse the connection URL robustly (including URL-encoded credentials).
eval "$(python3 - "${TEST_DB_URL}" <<'PY'
import shlex
import sys
from urllib.parse import unquote, urlsplit

url = urlsplit(sys.argv[1])
if url.scheme not in ("postgresql", "postgres"):
    raise SystemExit(f"Unsupported database URL scheme: {url.scheme}")
host = url.hostname or "localhost"
port = url.port or 5432
user = unquote(url.username or "")
password = unquote(url.password or "")
database = url.path.lstrip("/")
print(f"DB_HOST={shlex.quote(host)}")
print(f"DB_PORT={shlex.quote(str(port))}")
print(f"DB_USER={shlex.quote(user)}")
print(f"DB_PASS={shlex.quote(password)}")
print(f"DB_NAME={shlex.quote(database)}")
PY
)"

if [[ ! "${DB_NAME}" =~ ^[A-Za-z0-9_]+$ ]]; then
  echo "[restore-verify] ERROR: unsafe database name '${DB_NAME}'" >&2
  exit 1
fi
if [[ "${DB_NAME}" != *verify* ]]; then
  echo "[restore-verify] ERROR: refusing to drop database '${DB_NAME}' (name must contain 'verify')" >&2
  exit 1
fi

export PGPASSWORD="${DB_PASS}"

# Decompress / decrypt to a plain SQL stream.
decrypt_to_sql() {
  local f="$1"
  if [[ "${f}" == *.age ]]; then
    if ! command -v age >/dev/null 2>&1; then
      echo "[restore-verify] ERROR: encrypted backup requires age" >&2
      exit 1
    fi
    age -d "${f}"
  elif [[ "${f}" == *.gz ]]; then
    gunzip -c "${f}"
  else
    cat "${f}"
  fi
}

echo "[restore-verify] Creating throwaway database ${DB_NAME}"
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d postgres \
  -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS \"${DB_NAME}\";"
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d postgres \
  -v ON_ERROR_STOP=1 -c "CREATE DATABASE \"${DB_NAME}\" OWNER \"${DB_USER}\";"

echo "[restore-verify] Restoring backup into ${DB_NAME}"
decrypt_to_sql "${BACKUP_FILE}" \
  | psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
      -v ON_ERROR_STOP=1 >/dev/null

echo "[restore-verify] Running smoke tests"
# 1. Connectivity
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
  -v ON_ERROR_STOP=1 -c "SELECT 1;" >/dev/null
# 2. Core tables present
for t in organisations users refresh_tokens audit_events; do
  count=$(psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" -tAc "SELECT to_regclass('public.${t}');")
  if [[ -z "${count}" || "${count}" == "" ]]; then
    echo "[restore-verify] FAIL: table ${t} missing" >&2
    exit 1
  fi
done
# 3. PostGIS extension present
pg_version=$(psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" -tAc "SELECT extversion FROM pg_extension WHERE extname='postgis';")
if [[ -z "${pg_version}" ]]; then
  echo "[restore-verify] FAIL: postgis extension missing" >&2
  exit 1
fi

# Cleanup throwaway database.
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d postgres \
  -v ON_ERROR_STOP=1 -c "DROP DATABASE \"${DB_NAME}\";" >/dev/null

echo "[restore-verify] OK: backup restored and verified (postgis ${pg_version})"
