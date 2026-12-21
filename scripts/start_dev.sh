#!/usr/bin/env bash
# CIRCUIT — start local backend and frontend in the background with health checks.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="$ROOT_DIR/.run"
BACKEND_PID_FILE="$RUN_DIR/backend.pid"
FRONTEND_PID_FILE="$RUN_DIR/frontend.pid"
BACKEND_LOG="$RUN_DIR/backend.log"
FRONTEND_LOG="$RUN_DIR/frontend.log"

log() { printf '\033[1;32m[circuit]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[circuit]\033[0m %s\n' "$*" >&2; }
fail() { printf '\033[1;31m[circuit] ERROR:\033[0m %s\n' "$*" >&2; exit 1; }

env_or_default() {
  local key="$1" default="$2" file="$ROOT_DIR/.env" value=""
  if [[ -n "${!key:-}" ]]; then
    printf '%s' "${!key}"
    return
  fi
  if [[ -f "$file" ]]; then
    value="$(grep -E "^${key}=" "$file" | tail -n 1 | cut -d= -f2- | tr -d '\r' || true)"
    value="${value%\"}"
    value="${value#\"}"
    value="${value%\'}"
    value="${value#\'}"
  fi
  printf '%s' "${value:-$default}"
}

cd "$ROOT_DIR"

for tool in curl lsof; do
  command -v "$tool" >/dev/null 2>&1 || fail "Required tool '$tool' is not installed."
done

[[ -x "$ROOT_DIR/backend/.venv/bin/python" ]] || fail "Backend virtual environment is missing. Run 'make setup' first."
[[ -x "$ROOT_DIR/frontend/node_modules/.bin/vite" ]] || fail "Frontend dependencies are missing. Run 'make setup' first."
[[ -f "$ROOT_DIR/backend/.env" ]] || fail "backend/.env is missing. Run 'make setup' first."
[[ -f "$ROOT_DIR/frontend/.env" ]] || fail "frontend/.env is missing. Copy frontend/.env.example or run 'make setup'."

BACKEND_HOST="$(env_or_default BACKEND_HOST 127.0.0.1)"
BACKEND_PORT="$(env_or_default BACKEND_PORT 8000)"
FRONTEND_HOST="$(env_or_default FRONTEND_HOST localhost)"
FRONTEND_PORT="$(env_or_default FRONTEND_PORT 5173)"

[[ "$BACKEND_PORT" =~ ^[0-9]+$ ]] || fail "BACKEND_PORT must be a number (got '$BACKEND_PORT')."
[[ "$FRONTEND_PORT" =~ ^[0-9]+$ ]] || fail "FRONTEND_PORT must be a number (got '$FRONTEND_PORT')."
[[ "$BACKEND_PORT" != "$FRONTEND_PORT" ]] || fail "BACKEND_PORT and FRONTEND_PORT must be different."

BACKEND_PROBE_HOST="$BACKEND_HOST"
[[ "$BACKEND_HOST" == "0.0.0.0" ]] && BACKEND_PROBE_HOST="127.0.0.1"
FRONTEND_PROBE_HOST="$FRONTEND_HOST"
[[ "$FRONTEND_HOST" == "0.0.0.0" ]] && FRONTEND_PROBE_HOST="127.0.0.1"

mkdir -p "$RUN_DIR"

service_pid_running() {
  local pid_file="$1" pid
  [[ -f "$pid_file" ]] || return 1
  pid="$(cat "$pid_file" 2>/dev/null || true)"
  [[ "$pid" =~ ^[0-9]+$ ]] || return 1
  kill -0 "$pid" 2>/dev/null
}

if service_pid_running "$BACKEND_PID_FILE" && service_pid_running "$FRONTEND_PID_FILE"; then
  log "CIRCUIT development services are already running."
  printf '  Frontend: http://%s:%s\n  Backend:  http://%s:%s\n  Swagger:  http://%s:%s/docs\n' \
    "$FRONTEND_HOST" "$FRONTEND_PORT" "$BACKEND_HOST" "$BACKEND_PORT" "$BACKEND_HOST" "$BACKEND_PORT"
  exit 0
fi

if service_pid_running "$BACKEND_PID_FILE" || service_pid_running "$FRONTEND_PID_FILE"; then
  fail "Only one CIRCUIT service appears to be running. Run './scripts/stop_dev.sh' and retry."
fi

# Clean stale pid files from interrupted runs.
rm -f "$BACKEND_PID_FILE" "$FRONTEND_PID_FILE"

port_in_use() {
  local port="$1"
  lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1
}

if port_in_use "$BACKEND_PORT"; then
  fail "Port $BACKEND_PORT is already in use (PID/command: $(lsof -nP -iTCP:"$BACKEND_PORT" -sTCP:LISTEN | tail -n 1)). Stop that process or set BACKEND_PORT in .env."
fi
if port_in_use "$FRONTEND_PORT"; then
  fail "Port $FRONTEND_PORT is already in use (PID/command: $(lsof -nP -iTCP:"$FRONTEND_PORT" -sTCP:LISTEN | tail -n 1)). Stop that process or set FRONTEND_PORT in .env."
fi

log "Checking database migrations..."
if ! MIGRATION_STATE="$(cd "$ROOT_DIR/backend" && .venv/bin/alembic current 2>&1)"; then
  printf '%s\n' "$MIGRATION_STATE" >&2
  fail "Could not read the database migration state. Is PostgreSQL running? Try 'make migrate'."
fi
if ! grep -q '(head)' <<<"$MIGRATION_STATE"; then
  printf '%s\n' "$MIGRATION_STATE" >&2
  fail "Database migrations are not at head. Run 'make migrate' before starting the services."
fi

BACKEND_PID=""
FRONTEND_PID=""

cleanup_failed_start() {
  for pid in "$BACKEND_PID" "$FRONTEND_PID"; do
    if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
      pkill -TERM -P "$pid" 2>/dev/null || true
      kill -TERM "$pid" 2>/dev/null || true
    fi
  done
  rm -f "$BACKEND_PID_FILE" "$FRONTEND_PID_FILE"
}

: >"$BACKEND_LOG"
: >"$FRONTEND_LOG"

log "Starting backend on http://$BACKEND_HOST:$BACKEND_PORT ..."
(
  cd "$ROOT_DIR/backend"
  exec nohup .venv/bin/python -m uvicorn app.main:app \
    --host "$BACKEND_HOST" --port "$BACKEND_PORT" --reload \
    >>"$BACKEND_LOG" 2>&1
) &
BACKEND_PID=$!
printf '%s\n' "$BACKEND_PID" >"$BACKEND_PID_FILE"

BACKEND_READY=false
for _ in $(seq 1 60); do
  if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
    break
  fi
  if curl -fsS --max-time 2 "http://${BACKEND_PROBE_HOST}:${BACKEND_PORT}/api/v1/health/ready" >/dev/null 2>&1; then
    BACKEND_READY=true
    break
  fi
  sleep 0.5
done

if [[ "$BACKEND_READY" != "true" ]]; then
  warn "Backend failed to become ready. Last backend log lines:"
  tail -n 40 "$BACKEND_LOG" >&2 || true
  cleanup_failed_start
  fail "Backend did not pass the readiness check at http://${BACKEND_PROBE_HOST}:${BACKEND_PORT}/api/v1/health/ready."
fi

log "Starting frontend on http://$FRONTEND_HOST:$FRONTEND_PORT ..."
(
  cd "$ROOT_DIR/frontend"
  exec nohup ./node_modules/.bin/vite \
    --host "$FRONTEND_HOST" --port "$FRONTEND_PORT" --strictPort \
    >>"$FRONTEND_LOG" 2>&1
) &
FRONTEND_PID=$!
printf '%s\n' "$FRONTEND_PID" >"$FRONTEND_PID_FILE"

FRONTEND_READY=false
for _ in $(seq 1 60); do
  if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
    break
  fi
  if curl -fsS --max-time 2 "http://${FRONTEND_PROBE_HOST}:${FRONTEND_PORT}/" >/dev/null 2>&1; then
    FRONTEND_READY=true
    break
  fi
  sleep 0.5
done

if [[ "$FRONTEND_READY" != "true" ]]; then
  warn "Frontend failed to become ready. Last frontend log lines:"
  tail -n 40 "$FRONTEND_LOG" >&2 || true
  cleanup_failed_start
  fail "Frontend did not respond at http://${FRONTEND_PROBE_HOST}:${FRONTEND_PORT}/."
fi

log "CIRCUIT development services are running."
printf '  Frontend: http://%s:%s\n' "$FRONTEND_HOST" "$FRONTEND_PORT"
printf '  Backend:  http://%s:%s\n' "$BACKEND_HOST" "$BACKEND_PORT"
printf '  Swagger:  http://%s:%s/docs\n' "$BACKEND_HOST" "$BACKEND_PORT"
printf '  ReDoc:    http://%s:%s/redoc\n' "$BACKEND_HOST" "$BACKEND_PORT"
printf '  Logs:     %s and %s\n' "$BACKEND_LOG" "$FRONTEND_LOG"
printf '  Stop:     ./scripts/stop_dev.sh\n'
