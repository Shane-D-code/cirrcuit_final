#!/usr/bin/env bash
# CIRCUIT — stop local background development services started by start_dev.sh.
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="$ROOT_DIR/.run"

log() { printf '\033[1;32m[circuit]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[circuit]\033[0m %s\n' "$*" >&2; }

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
  fi
  printf '%s' "${value:-$default}"
}

stop_service() {
  local name="$1" pid_file="$RUN_DIR/$1.pid" expected_pattern="$2" pid command_line
  if [[ ! -f "$pid_file" ]]; then
    log "$name: no PID file (not started by start_dev.sh)."
    return 0
  fi

  pid="$(cat "$pid_file" 2>/dev/null || true)"
  if [[ ! "$pid" =~ ^[0-9]+$ ]]; then
    warn "$name: invalid PID file; removing it."
    rm -f "$pid_file"
    return 1
  fi

  if ! kill -0 "$pid" 2>/dev/null; then
    log "$name: process $pid is not running; removing stale PID file."
    rm -f "$pid_file"
    return 0
  fi

  command_line="$(ps -p "$pid" -o command= 2>/dev/null || true)"
  if [[ "$command_line" != *"$expected_pattern"* ]]; then
    warn "$name: PID $pid does not look like the expected CIRCUIT process; refusing to stop it."
    warn "Expected pattern '$expected_pattern', found: $command_line"
    return 1
  fi

  log "Stopping $name (PID $pid)..."
  # Stop child processes first (Uvicorn reload worker, Vite/esbuild helpers).
  pkill -TERM -P "$pid" 2>/dev/null || true
  kill -TERM "$pid" 2>/dev/null || true

  local stopped=false
  for _ in $(seq 1 30); do
    if ! kill -0 "$pid" 2>/dev/null; then
      stopped=true
      break
    fi
    sleep 0.25
  done

  if [[ "$stopped" != "true" ]]; then
    warn "$name: process $pid did not stop after 7.5s; sending SIGKILL."
    pkill -KILL -P "$pid" 2>/dev/null || true
    kill -KILL "$pid" 2>/dev/null || true
    sleep 0.5
  fi

  rm -f "$pid_file"
  log "$name: stopped."
  return 0
}

status=0
stop_service "frontend" "vite" || status=1
stop_service "backend" "uvicorn app.main:app" || status=1

BACKEND_PORT="$(env_or_default BACKEND_PORT 8000)"
FRONTEND_PORT="$(env_or_default FRONTEND_PORT 5173)"

if command -v lsof >/dev/null 2>&1; then
  for entry in "backend:$BACKEND_PORT" "frontend:$FRONTEND_PORT"; do
    name="${entry%%:*}"
    port="${entry#*:}"
    if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
      warn "$name port $port is still listening:"
      lsof -nP -iTCP:"$port" -sTCP:LISTEN >&2 || true
      status=1
    fi
  done
fi

if [[ "$status" -eq 0 ]]; then
  log "CIRCUIT development services are stopped."
fi
exit "$status"
