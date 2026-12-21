#!/usr/bin/env bash
# CIRCUIT — local macOS development setup.
# Creates the local PostgreSQL role/databases, generates local secrets, installs
# Python and Node dependencies, and applies Alembic migrations.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
BACKEND_ENV="$BACKEND_DIR/.env"

log() { printf '\033[1;32m[circuit]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[circuit]\033[0m %s\n' "$*" >&2; }
fail() { printf '\033[1;31m[circuit] ERROR:\033[0m %s\n' "$*" >&2; exit 1; }

cd "$ROOT_DIR"

[[ "$(uname -s)" == "Darwin" ]] || fail "This setup script supports macOS. Follow docs/DEVELOPMENT_SETUP.md for other platforms."

command -v brew >/dev/null 2>&1 || fail "Homebrew is required. Install it from https://brew.sh and re-run 'make setup'."

install_formula_if_missing() {
  local formula="$1"
  if ! brew list --versions "$formula" >/dev/null 2>&1; then
    log "Installing $formula with Homebrew..."
    brew install "$formula"
  fi
}

log "Checking Homebrew prerequisites..."
install_formula_if_missing "python@3.12"
install_formula_if_missing "postgresql@18"
install_formula_if_missing "postgis"

PYTHON_BIN="$(brew --prefix python@3.12)/bin/python3.12"
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="$(command -v python3.12 || true)"
fi
[[ -x "$PYTHON_BIN" ]] || fail "Python 3.12 is required but was not found after installation."
"$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)' \
  || fail "Expected Python 3.12 at $PYTHON_BIN."

if ! command -v node >/dev/null 2>&1; then
  install_formula_if_missing "node"
fi
command -v node >/dev/null 2>&1 || fail "Node.js was not found. Install Node.js 20 or newer (for example: brew install node)."
NODE_MAJOR="$(node -p 'Number(process.versions.node.split(".")[0])')"
(( NODE_MAJOR >= 20 )) || fail "Node.js 20 or newer is required. Found $(node --version). Upgrade Node.js and re-run."
command -v npm >/dev/null 2>&1 || fail "npm was not found alongside Node.js."

PG_BIN="$(brew --prefix postgresql@18)/bin"
[[ -x "$PG_BIN/psql" ]] || fail "PostgreSQL 18 client tools were not found in $PG_BIN."
export PATH="$PG_BIN:$PATH"

log "Checking PostgreSQL service..."
if ! pg_isready -q >/dev/null 2>&1; then
  log "PostgreSQL is not accepting connections. Starting postgresql@18 via Homebrew services..."
  brew services start postgresql@18 >/dev/null
  READY=false
  for _ in $(seq 1 30); do
    if pg_isready -q >/dev/null 2>&1; then
      READY=true
      break
    fi
    sleep 1
  done
  if [[ "$READY" != "true" ]]; then
    fail "PostgreSQL did not become ready. Inspect 'brew services list' and 'brew services info postgresql@18', then retry."
  fi
fi
pg_isready >/dev/null 2>&1 || fail "PostgreSQL is not accepting connections on the default socket."

# ---------------------------------------------------------------------------
# Environment files and local secrets
# ---------------------------------------------------------------------------
if [[ -f "$BACKEND_ENV" ]]; then
  log "Preserving existing backend/.env (secrets are not regenerated)."
  DB_PASSWORD="$(sed -n 's#^DATABASE_URL=postgresql+psycopg://circuit_user:\([^@]*\)@.*#\1#p' "$BACKEND_ENV" | head -n 1)"
  [[ -n "$DB_PASSWORD" ]] || fail "backend/.env exists but DATABASE_URL does not match the expected postgresql+psycopg://circuit_user:...@host/db format. Fix it or remove the file and re-run."
  [[ "$DB_PASSWORD" != "CHANGE_ME" ]] || fail "backend/.env still contains CHANGE_ME credentials. Remove backend/.env and re-run 'make setup' to generate local secrets."
else
  log "Generating local database password and JWT secret for backend/.env..."
  DB_PASSWORD="$(openssl rand -hex 16)"
  JWT_SECRET="$(openssl rand -hex 32)"
fi

[[ -f "$ROOT_DIR/.env" ]] || cp "$ROOT_DIR/.env.example" "$ROOT_DIR/.env"
[[ -f "$FRONTEND_DIR/.env" ]] || cp "$FRONTEND_DIR/.env.example" "$FRONTEND_DIR/.env"

# ---------------------------------------------------------------------------
# PostgreSQL role, databases, PostGIS
# ---------------------------------------------------------------------------
log "Ensuring PostgreSQL role 'circuit_user' and databases exist..."
psql -d postgres -v ON_ERROR_STOP=1 -v pw="$DB_PASSWORD" >/dev/null <<'SQL'
SELECT format('CREATE ROLE circuit_user LOGIN PASSWORD %L', :'pw')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'circuit_user')\gexec
ALTER ROLE circuit_user WITH LOGIN PASSWORD :'pw';
SQL

for db in circuit circuit_test; do
  if ! psql -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname = '${db}'" | grep -q 1; then
    createdb -O circuit_user "$db"
    log "Created database $db."
  fi
  psql -d postgres -v ON_ERROR_STOP=1 -c "ALTER DATABASE ${db} OWNER TO circuit_user;" >/dev/null
  psql -d "$db" -v ON_ERROR_STOP=1 -c "CREATE EXTENSION IF NOT EXISTS postgis;" >/dev/null
  POSTGIS_VERSION="$(psql -d "$db" -Atqc "SELECT extversion FROM pg_extension WHERE extname = 'postgis';")"
  [[ -n "$POSTGIS_VERSION" ]] || fail "PostGIS could not be enabled in database $db."
done
log "PostgreSQL 18 and PostGIS $POSTGIS_VERSION are ready."

if [[ ! -f "$BACKEND_ENV" ]]; then
  cat > "$BACKEND_ENV" <<EOF
APP_NAME=CIRCUIT
APP_ENV=development
DEBUG=true

API_PREFIX=/api/v1

DATABASE_URL=postgresql+psycopg://circuit_user:${DB_PASSWORD}@localhost:5432/circuit
TEST_DATABASE_URL=postgresql+psycopg://circuit_user:${DB_PASSWORD}@localhost:5432/circuit_test

JWT_SECRET_KEY=${JWT_SECRET}
JWT_ALGORITHM=HS256

ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
REFRESH_COOKIE_SECURE=false

FRONTEND_URL=http://localhost:5173

CORS_ORIGINS=http://localhost:5173
EOF
  chmod 600 "$BACKEND_ENV"
  log "Wrote backend/.env with generated local-only secrets (git-ignored)."
fi

# ---------------------------------------------------------------------------
# Python environment and migrations
# ---------------------------------------------------------------------------
log "Setting up the Python 3.12 virtual environment..."
cd "$BACKEND_DIR"
if [[ ! -x ".venv/bin/python" ]]; then
  "$PYTHON_BIN" -m venv .venv
fi
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -r requirements.txt
log "Applying Alembic migrations to the development database..."
.venv/bin/alembic upgrade head

# ---------------------------------------------------------------------------
# Frontend dependencies
# ---------------------------------------------------------------------------
cd "$FRONTEND_DIR"
if [[ ! -d "node_modules" ]]; then
  log "Installing frontend dependencies with npm ci..."
  if [[ -f "package-lock.json" ]]; then
    npm ci --no-audit --no-fund
  else
    npm install --no-audit --no-fund
  fi
else
  log "Frontend dependencies are already installed (run 'npm install' in frontend/ to refresh)."
fi

log "Setup complete."
printf '\nNext steps:\n'
printf '  make dev        # start backend (http://localhost:8000) and frontend (http://localhost:5173)\n'
printf '  make test       # run backend and frontend test suites\n'
printf '  open http://localhost:8000/docs\n'
