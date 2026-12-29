# CIRCUIT backend image.
# Multi-stage: install dependencies, then run the app.
FROM python:3.12-slim AS builder

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Build dependencies for psycopg/argon2/cryptography wheels.
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        libffi-dev \
        libargon2-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN python -m venv /venv && /venv/bin/pip install -r requirements.txt

FROM python:3.12-slim AS runtime

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/venv/bin:$PATH"

COPY --from=builder /venv /venv

# Non-root runtime user.
RUN groupadd -r circuit && useradd -r -g circuit circuit

COPY backend/app ./app
COPY backend/alembic ./alembic
COPY backend/alembic.ini .

USER circuit

# The container orchestrator must supply DATABASE_URL, REDIS_URL, JWT_SECRET_KEY
# and other settings via environment (see docs/environment-configuration.md).
EXPOSE 8000

# Do NOT run migrations here: schema changes are applied by a separate migration
# job (Module D). The app starts without touching the database.
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
