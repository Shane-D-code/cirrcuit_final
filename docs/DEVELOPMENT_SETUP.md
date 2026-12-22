# CIRCUIT Development Setup (macOS)

This guide covers native local development on macOS. Docker is **not** required. Containers or cloud
deployment can be added later without changing the application architecture.

## 1. Verified toolchain and compatibility

| Component | Verified in Batch 01 | Requirement / notes |
|---|---|---|
| macOS | Darwin arm64 | Apple Silicon or Intel macOS with Homebrew |
| Homebrew | 7.x | Required by the setup script |
| Python | **3.12.16** | Exactly Python 3.12 (`backend/requirements.txt` targets 3.12) |
| Node.js | **26.13.1** | Node.js **20 or newer**; npm comes with Node |
| npm | **11.x** | Lockfile `frontend/package-lock.json` is committed for `npm ci` |
| PostgreSQL | **18.7** (`postgresql@18`) | PostgreSQL 18 is the verified target. Other recent versions may work but are untested with this batch. |
| PostGIS | **3.7.0** | Required by migration `0001_initial` and readiness checks |
| Database driver | Psycopg 3 (`psycopg[binary]`) | URLs must start `postgresql+psycopg://` |
| Browser | Chrome 159 (screenshots) | Any current evergreen browser works |

Python 3.12 is installed as `/opt/homebrew/bin/python3.12` by the current Homebrew formula. If
`python3.12` is not on your `PATH`, call the keg path explicitly:
`/opt/homebrew/opt/python@3.12/bin/python3.12` or add
`export PATH="$(brew --prefix python@3.12)/libexec/bin:$PATH"` to your shell profile.

`psql`/`pg_isready` may come from a versioned `postgresql@18` keg. If they are not on your `PATH`, add
`export PATH="$(brew --prefix postgresql@18)/bin:$PATH"` for the current shell. `scripts/setup_macos.sh`
uses the keg path directly and does not depend on your shell profile.

## 2. Prerequisites

1. Install Homebrew from <https://brew.sh>.
2. Install the toolchain:

```bash
brew install python@3.12 node postgresql@18 postgis
brew services start postgresql@18
```

3. Verify the services and versions:

```bash
python3.12 --version            # Python 3.12.x
node --version                  # v20 or newer
npm --version
pg_isready                      # must report accepting connections
psql --version                  # psql (PostgreSQL) 18.x
```

Homebrew does not start PostgreSQL automatically after installation. Always start it explicitly
(`brew services start postgresql@18`) and confirm `pg_isready` before running the setup script or
migrations. On macOS Homebrew, the default socket lives in `/tmp`; `pg_isready` without arguments
checks it.

## 3. Automated setup (recommended)

From the repository root:

```bash
make setup
```

`scripts/setup_macos.sh` is idempotent and performs these steps:

1. Verifies macOS and Homebrew.
2. Installs missing formulae: `python@3.12`, `postgresql@18`, `postgis`; installs `node` if absent.
3. Validates Python 3.12 and Node.js ≥ 20.
4. Starts `postgresql@18` through `brew services` if `pg_isready` fails; waits up to 30 seconds and
   exits with a diagnostic if the service does not become ready.
5. Preserves an existing `backend/.env` instead of regenerating secrets. On first run it generates a
   random 32-hex-character database password and 64-hex-character JWT secret.
6. Creates/updates role `circuit_user` with the local DB password, creates databases `circuit` and
   `circuit_test` owned by that role, and enables `postgis` in both.
7. Copies `.env.example` to `.env` for the root and frontend if those files are absent; writes
   `backend/.env` with mode `600` if absent.
8. Creates `backend/.venv` with Python 3.12, installs `requirements.txt`.
9. Runs `alembic upgrade head` against the development database.
10. Runs `npm ci` in `frontend/` if `node_modules` is absent.

The script never commits or prints generated secret values. `.env` files are git-ignored.

Start and stop services:

```bash
make dev     # background backend + frontend, with port, migration, liveness and readiness checks
make stop    # stop services and verify ports are released
```

`make dev` refuses to start if a port is already occupied, if a recorded service is already running,
if dependencies/env files are missing, or if the development database is not migrated to `(head)`. If
startup fails, it prints the tail of the relevant log and cleans up any process it started.

Logs and PID files live in `.run/` (git-ignored): `.run/backend.log`, `.run/frontend.log`,
`.run/backend.pid`, `.run/frontend.pid`.

## 4. Manual setup

Use this if you prefer to manage every step yourself or need to understand what the script does.

### 4.1 Database

Generate a strong local password for the application role and use it in `backend/.env`:

```bash
openssl rand -hex 16
```

Connect as your local superuser (Homebrew's default superuser is your macOS username) and run:

```sql
psql -d postgres
CREATE ROLE circuit_user LOGIN PASSWORD '<STRONG_DB_PASSWORD>';
CREATE DATABASE circuit OWNER circuit_user;
CREATE DATABASE circuit_test OWNER circuit_user;
\c circuit
CREATE EXTENSION IF NOT EXISTS postgis;
\c circuit_test
CREATE EXTENSION IF NOT EXISTS postgis;
\q
```

If the role or databases already exist, do not recreate them; instead align the role password with
the password in `backend/.env` and ensure `circuit_user` owns both databases. PostGIS is a trusted
extension on PostgreSQL 13+, so a database owner can also enable it; using the superuser here avoids
permission surprises.

### 4.2 Environment files

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
chmod 600 backend/.env
```

Edit `backend/.env`:

- Replace `CHANGE_ME` in both `DATABASE_URL` and `TEST_DATABASE_URL` with the database password.
- Generate `JWT_SECRET_KEY` with `openssl rand -hex 32` (64 hex characters, ≥ 32 required).
- Keep `TEST_DATABASE_URL` pointing to a database whose name ends in `_test`.
- Leave `REFRESH_COOKIE_SECURE=false` for plain-HTTP local development. Production validation
  requires it to be `true`.
- Update `FRONTEND_URL` and `CORS_ORIGINS` if the frontend origin is not
  `http://localhost:5173`.
- Optionally override ingestion defaults: `DOCUMENT_STORAGE_PATH` (must live outside the
  frontend tree; default `<project>/storage/documents`), `MAX_UPLOAD_PDF_BYTES` (25 MB),
  `MAX_UPLOAD_DOCX_BYTES` (20 MB), `MAX_UPLOAD_XLSX_BYTES` (20 MB), `MAX_UPLOAD_CSV_BYTES`
  (10 MB), `INGESTION_MAX_ATTEMPTS` (3) and `INGESTION_AUTO_PROCESS` (true).

Never commit a real `backend/.env`, `frontend/.env`, or root `.env`. They are listed in `.gitignore`.

### 4.3 Backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
alembic upgrade head
alembic current          # expect: 0002_ingestion (head)
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The ingestion storage directory (`DOCUMENT_STORAGE_PATH`, default `<project>/storage/documents`) is
created automatically on first upload; it is git-ignored and never served over HTTP.
```

Without activating the venv, the equivalent commands are `.venv/bin/python -m pip ...`,
`.venv/bin/alembic ...` and `.venv/bin/python -m uvicorn ...`.

### 4.4 Frontend

In a second terminal:

```bash
cd frontend
npm ci                   # reproducible install from package-lock.json
npm run dev
```

### 4.5 Default URLs

| Service | Default URL |
|---|---|
| Frontend | <http://localhost:5173> |
| Backend API root | <http://localhost:8000> |
| API base | <http://localhost:8000/api/v1> |
| Swagger UI | <http://localhost:8000/docs> |
| ReDoc | <http://localhost:8000/redoc> |
| OpenAPI JSON | <http://localhost:8000/api/v1/openapi.json> |
| Liveness | <http://localhost:8000/api/v1/health> |
| Readiness | <http://localhost:8000/api/v1/health/ready> |

Open the frontend and register an organisation account. Registration creates the organisation and an
`ADMIN` user; there are no seeded or hardcoded accounts.

## 5. Configurable hosts and ports

Three places must stay aligned when changing addresses:

| File | Variable | Purpose |
|---|---|---|
| Root `.env` | `BACKEND_HOST`, `BACKEND_PORT`, `FRONTEND_HOST`, `FRONTEND_PORT` | Used by `scripts/start_dev.sh` |
| `backend/.env` | `FRONTEND_URL`, `CORS_ORIGINS` | Browser origin allowed by CORS |
| `frontend/.env` | `VITE_API_BASE_URL` | API base the browser calls |

Example: run backend on 8010 and frontend on 5183:

```env
# root .env
BACKEND_HOST=127.0.0.1
BACKEND_PORT=8010
FRONTEND_HOST=localhost
FRONTEND_PORT=5183
```

```env
# backend/.env
FRONTEND_URL=http://localhost:5183
CORS_ORIGINS=http://localhost:5183
```

```env
# frontend/.env
VITE_API_BASE_URL=http://localhost:8010/api/v1
VITE_APP_NAME=CIRCUIT
```

Then `make dev` prints the overridden URLs. Foreground targets accept Make overrides too:
`make backend BACKEND_PORT=8010` and `make frontend FRONTEND_PORT=5183`; in that case Vite reads
`frontend/.env` for the API URL and the backend must allow the frontend origin through
`CORS_ORIGINS`.

> **This machine note:** during Batch 01 verification, ports 8000 and 5173 were already occupied by
> unrelated EventOps services. The local (git-ignored) `.env` files in this workspace were therefore
> set to **8010** / **5183** for live verification and screenshot capture. The committed examples keep
> 8000 / 5173. `start_dev.sh` detected the occupied ports and exited with a clear diagnostic without
> touching the other processes. If you want the defaults, stop whatever owns 8000/5173 (for example
> via `lsof -nP -iTCP:8000 -sTCP:LISTEN` and `lsof -nP -iTCP:5173 -sTCP:LISTEN`), then restore the
> three `.env` files from their `.env.example` templates.

## 6. Testing and quality commands

From repository root:

```bash
make test        # backend pytest then frontend vitest
make lint        # ruff check, ruff format --check, eslint --max-warnings 0
make typecheck   # tsc --noEmit (strict)
make build       # python compileall + frontend tsc + vite build
make migrate     # alembic upgrade head on development DB
make migrate-test
```

Or directly:

```bash
# backend
cd backend
.venv/bin/pytest -q
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/alembic check

# frontend
cd frontend
npm run test
npm run lint
npm run typecheck
npm run build
```

### Test database safety

- `pytest` reads `TEST_DATABASE_URL` (from the environment or `backend/.env`).
- It forces `DATABASE_URL` to that test URL before importing the app, so tests cannot touch the
  development database even if a dependency override is missed.
- It refuses to run unless the database name ends with `_test`.
- At session start it disposes the pool and runs `alembic downgrade base` then `alembic upgrade head`
  on the test database, then wraps every test in an outer transaction that is rolled back.
- Never point `TEST_DATABASE_URL` at production or at the development `circuit` database.

The backend suite currently has 32 tests; the frontend suite has 14. Frontend tests use Vitest + jsdom
+ React Testing Library with service modules mocked, so they do not require a running backend.

## 7. Troubleshooting

| Symptom | Diagnosis and fix |
|---|---|
| `Port 8000 is already in use ...` from `make dev` | Another process owns the port. Inspect with `lsof -nP -iTCP:8000 -sTCP:LISTEN`. Stop that process only if it belongs to you, or set different ports as in section 5. The script intentionally does not kill unrelated processes. |
| `Port 5173`/`5183` occupied | Same approach with `lsof -nP -iTCP:5173 -sTCP:LISTEN` or your override port. |
| `Database migrations are not at head` | Run `make migrate`. If PostgreSQL is down, start it with `brew services start postgresql@18` and check `pg_isready`. |
| `PostgreSQL is not accepting connections` | `brew services list`, `brew services info postgresql@18`, then `brew services start postgresql@18`. Wait for `pg_isready`. |
| `psql: command not found` | Add the keg to `PATH`: `export PATH="$(brew --prefix postgresql@18)/bin:$PATH"`. |
| `password authentication failed for user "circuit_user"` | Re-run `make setup` (it aligns the role password to the value in existing `backend/.env`), or reset the role password and update both URLs in `backend/.env`. |
| `extension "postgis" is not available` | Install PostGIS (`brew install postgis`). If PostgreSQL was upgraded after installing PostGIS, reinstall PostGIS so it builds against the running server. |
| `JWT_SECRET_KEY must be at least 32 characters...` / `CHANGE_ME` validation error | Generate `openssl rand -hex 32` and update `backend/.env` (or remove `backend/.env` and re-run `make setup`, which rotates the DB password consistently). |
| `Database URLs must use the postgresql+psycopg:// driver` | Fix `DATABASE_URL`/`TEST_DATABASE_URL` scheme. `postgresql://` and `postgres://` are rejected. |
| `Refusing to run tests: the test database name must end with '_test'` | Point `TEST_DATABASE_URL` to `circuit_test` or another `_test`-suffixed database. |
| Frontend shows "Unable to reach the CIRCUIT API" | Backend is not running, the port in `VITE_API_BASE_URL` is wrong, or CORS is blocking the frontend origin. Check `curl http://localhost:8000/api/v1/health` and `CORS_ORIGINS`. Restart Vite after editing `frontend/.env` (Vite only reads env at startup). |
| Sign-in succeeds but refresh fails with CORS/cookie issues | Frontend and API must be same-site (for example both `localhost`) and `CORS_ORIGINS` must exactly match the frontend origin. `withCredentials` is enabled in `frontend/src/services/api.ts`. |
| `python3.12: command not found` | `brew install python@3.12`; use `/opt/homebrew/bin/python3.12` or add the keg's `libexec/bin` to `PATH`. |
| `Node.js 20 or newer is required` | Upgrade Node (`brew upgrade node` or a version manager) and re-run. |
| Swagger `/docs` is blank/offline | FastAPI's default Swagger UI loads JS/CSS from jsDelivr; internet access is required for the stock docs page. The API and `/api/v1/openapi.json` work offline. |
| `make dev` succeeds but services die after closing the terminal/harness | Services are started with `nohup` in your login session; some sandboxed execution harnesses reap child processes when the launching command exits. In that case run `make backend` and `make frontend` in two terminals, or run `make dev` directly in your own terminal. |

## 8. After a successful start

1. Open the frontend URL.
2. Choose **Create an organisation account**, complete registration, then sign in.
3. Confirm Overview shows the live platform status (`All checks passing`) and your recent activity.
4. Try Settings to update your display name and organisation details.
5. Open the labelled module pages from the sidebar; note that they explicitly state they are not
   implemented yet.
6. Sign out from the account menu and confirm further protected navigation redirects to login.

For API details see [API_CONTRACTS.md](API_CONTRACTS.md). For why certain things are not yet
production-ready see [SECURITY.md](SECURITY.md).
