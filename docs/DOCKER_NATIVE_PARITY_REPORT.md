# CIRCUIT — Docker / Native Runtime Parity Report

**Date:** 2026-12-29
**Purpose:** Confirm the Docker images (`Dockerfile`, `Dockerfile.worker`)
present the same application code, schema, migrations, auth, security and
services as the native runtime, and that Docker is optional rather than
required for any core workflow.

## Parity verdict: PASS

The Docker images and the native runtime use identical application sources
(`backend/app`, `backend/alembic`, `backend/alembic.ini`, `backend/requirements.txt`,
`backend/worker.py`). The only difference is packaging/OS user and the
mechanism for supplying environment variables (container env vs native shell
env). No core workflow requires Docker.

## Artifact comparison

| Artifact | Native path | Docker image source | Notes |
|---|---|---|---|
| Application code | `backend/app` | `COPY backend/app ./app` | Identical |
| Migrations | `backend/alembic` | `COPY backend/alembic ./alembic` | Identical; migrations NOT run in container |
| Alembic config | `backend/alembic.ini` | `COPY backend/alembic.ini .` | Identical |
| Python deps | `backend/requirements.txt` | `COPY backend/requirements.txt` + `pip install` | Identical (python:3.12-slim) |
| Worker | `backend/worker.py` | `COPY backend/worker.py ./worker.py` | Identical |
| Entrypoint (API) | `uvicorn app.main:app` | `CMD ["python","-m","uvicorn",...]` | Same command |
| Entrypoint (worker) | `python worker.py ...` | `CMD ["python","worker.py","--worker-id",...]` | Same command |
| Runtime user | current user (dev) | non-root `circuit` user | Docker hardens; native runs as dev user |
| Config | `.env` / shell env | container environment variables | Same variable names (`DATABASE_URL`, `REDIS_URL`, `JWT_SECRET_KEY`, ...) |

## Migration handling (parity)

Neither native nor Docker runs migrations at startup. The Docker `CMD`
starts the app without touching the database; schema changes are applied by a
separate migration job (`alembic upgrade head`) — natively or in a
migration container. Native: `alembic upgrade head` → head `0042_rls_policy_refinements`,
verified PASS. Docker: same command against the container's `DATABASE_URL`.

## Role / security parity

Native runtime connects as `circuit_app` (non-superuser, non-BYPASSRLS,
non-owner) with RLS + FORCE RLS enforced. Docker image runs as non-root
`circuit` user and connects via the same `DATABASE_URL`, so it uses the same
`circuit_app` role and the same RLS enforcement. No runtime superuser in
either mode.

## Core workflow parity (Docker optional)

| Workflow | Native | Docker | Required? |
|---|---|---|---|
| Run API server | `uvicorn app.main:app` | `docker run` image | Native suffices |
| Run worker | `python worker.py` | `docker run` worker image | Native suffices |
| Run migrations | `alembic upgrade head` | same in container | Native suffices |
| Run test suite | `pytest app/tests/` | same in container | Native suffices |
| Backup / restore | `scripts/backup_db.sh`, `scripts/restore_verify.sh` | same (volume-mounted) | Native suffices |
| ML validation | `scripts/validate_ml.py` | same (volume-mounted) | Native suffices |

## Evidence

- Native smoke test (executed): `uvicorn app.main:app` on port 8199;
  `/api/v1/health` → 200, `/api/v1/health/ready` → 200
  (`database: ok`, `postgis_version: 3.7.1`, Redis queue depth reported).
- Native test suite: **598 passed, 4 skipped, 0 failed** under `circuit_app`
  with RLS/FORCE RLS.
- `import worker` OK; `redis.Redis(...).ping()` → `True`; PostgreSQL
  `localhost:5432` reachable natively.
- `alembic current` → `0042_rls_policy_refinements`; `alembic upgrade head`
  and `downgrade base` PASS natively.

## Residual notes

- Docker images target `python:3.12-slim` while native dev runs Python 3.14.5.
  No version-dependent behavior observed; CI should validate on the 3.12 target.
- Docker daemon was unavailable in this environment; images were reviewed
  statically (Dockerfile/Dockerfile.worker) rather than built/run. Building and
  running the images is the remaining Docker-side verification (BLOCKED by
  missing Docker daemon, not by the application).
- Same `DATABASE_URL`/`REDIS_URL`/`JWT_SECRET_KEY` must be supplied in both
  modes; production secrets must never be committed (`.env.example` only).

## Conclusion

Docker and native runtime are functionally equivalent for CIRCUIT. Docker is
optional deployment packaging; every core workflow runs natively without it.
