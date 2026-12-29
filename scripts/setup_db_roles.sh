#!/usr/bin/env bash
set -euo pipefail

# Provision least-privilege PostgreSQL roles for CIRCUIT.
# Usage:
#   PGUSER=postgres ./scripts/setup_db_roles.sh [db_name ...]
# Defaults to databases: circuit circuit_test

PGHOST="${PGHOST:-localhost}"
PGPORT="${PGPORT:-5432}"
PGUSER="${PGUSER:-$(whoami)}"

MIGRATOR_PASSWORD="${CIRCUIT_MIGRATOR_PASSWORD:-circuit_migrator_dev}"
APP_PASSWORD="${CIRCUIT_APP_PASSWORD:-circuit_app_dev}"
WORKER_PASSWORD="${CIRCUIT_WORKER_PASSWORD:-circuit_worker_dev}"
READONLY_PASSWORD="${CIRCUIT_READONLY_PASSWORD:-circuit_readonly_dev}"
BACKUP_PASSWORD="${CIRCUIT_BACKUP_PASSWORD:-circuit_backup_dev}"

if [[ $# -gt 0 ]]; then
  DATABASES=("$@")
else
  DATABASES=("circuit" "circuit_test")
fi

echo "==> Creating CIRCUIT PostgreSQL roles (host=${PGHOST}:${PGPORT}, admin=${PGUSER})"

psql -h "${PGHOST}" -p "${PGPORT}" -U "${PGUSER}" -d postgres -v ON_ERROR_STOP=1 <<SQL
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_migrator') THEN
    CREATE ROLE circuit_migrator WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD '${MIGRATOR_PASSWORD}';
  ELSE
    ALTER ROLE circuit_migrator WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD '${MIGRATOR_PASSWORD}';
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_app') THEN
    CREATE ROLE circuit_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT PASSWORD '${APP_PASSWORD}';
  ELSE
    ALTER ROLE circuit_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT PASSWORD '${APP_PASSWORD}';
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_worker') THEN
    CREATE ROLE circuit_worker WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT PASSWORD '${WORKER_PASSWORD}';
  ELSE
    ALTER ROLE circuit_worker WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT PASSWORD '${WORKER_PASSWORD}';
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_readonly') THEN
    CREATE ROLE circuit_readonly WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT PASSWORD '${READONLY_PASSWORD}';
  ELSE
    ALTER ROLE circuit_readonly WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT PASSWORD '${READONLY_PASSWORD}';
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_backup') THEN
    CREATE ROLE circuit_backup WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE BYPASSRLS NOINHERIT PASSWORD '${BACKUP_PASSWORD}';
  ELSE
    ALTER ROLE circuit_backup WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE BYPASSRLS NOINHERIT PASSWORD '${BACKUP_PASSWORD}';
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'circuit_definer') THEN
    CREATE ROLE circuit_definer WITH NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE BYPASSRLS;
  ELSE
    ALTER ROLE circuit_definer WITH NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE BYPASSRLS;
  END IF;
  GRANT circuit_definer TO circuit_migrator WITH INHERIT FALSE, SET TRUE;
END
\$\$;
SQL

for db in "${DATABASES[@]}"; do
  if ! psql -h "${PGHOST}" -p "${PGPORT}" -U "${PGUSER}" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='${db}'" | grep -q 1; then
    echo "==> Database '${db}' does not exist yet; skipping per-database grants."
    continue
  fi
  echo "==> Configuring ownership and least-privilege grants on database '${db}'"
  psql -h "${PGHOST}" -p "${PGPORT}" -U "${PGUSER}" -d "${db}" -v ON_ERROR_STOP=1 <<SQL
ALTER DATABASE "${db}" OWNER TO circuit_migrator;
ALTER SCHEMA public OWNER TO circuit_migrator;

-- Transfer ownership of existing tables, sequences, and views (excluding PostGIS extension tables)
DO \$\$
DECLARE
  r record;
BEGIN
  FOR r IN
    SELECT c.relname, c.relkind
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND c.relkind IN ('r', 'p', 'v', 'm', 'S')
      AND c.relname <> 'spatial_ref_sys'
      AND NOT EXISTS (
        SELECT 1 FROM pg_depend d
        WHERE d.objid = c.oid AND d.deptype = 'e'
      )
  LOOP
    IF r.relkind = 'S' THEN
      EXECUTE format('ALTER SEQUENCE public.%I OWNER TO circuit_migrator', r.relname);
    ELSE
      EXECUTE format('ALTER TABLE public.%I OWNER TO circuit_migrator', r.relname);
    END IF;
  END LOOP;

  -- Transfer ownership of non-extension functions in public
  FOR r IN
    SELECT p.proname, pg_get_function_identity_arguments(p.oid) AS args
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND NOT EXISTS (
        SELECT 1 FROM pg_depend d
        WHERE d.objid = p.oid AND d.deptype = 'e'
      )
  LOOP
    EXECUTE format('ALTER FUNCTION public.%I(%s) OWNER TO circuit_migrator', r.proname, r.args);
  END LOOP;

  -- Transfer ownership of non-extension enum/composite types in public
  FOR r IN
    SELECT t.typname
    FROM pg_type t
    JOIN pg_namespace n ON n.oid = t.typnamespace
    WHERE n.nspname = 'public'
      AND t.typtype = 'e'
      AND NOT EXISTS (
        SELECT 1 FROM pg_depend d
        WHERE d.objid = t.oid AND d.deptype = 'e'
      )
  LOOP
    EXECUTE format('ALTER TYPE public.%I OWNER TO circuit_migrator', r.typname);
  END LOOP;
END
\$\$;

REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO circuit_migrator, circuit_definer;
GRANT USAGE ON SCHEMA public TO circuit_app, circuit_worker, circuit_readonly, circuit_backup;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO circuit_app, circuit_worker;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO circuit_readonly, circuit_backup, circuit_definer;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO circuit_app, circuit_worker;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO circuit_app, circuit_worker;

-- Prevent runtime roles from modifying alembic_version (read-only SELECT allowed for health/test checks)
DO \$\$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname='alembic_version') THEN
    REVOKE ALL ON TABLE public.alembic_version FROM circuit_app, circuit_worker, circuit_readonly;
    GRANT SELECT ON TABLE public.alembic_version TO circuit_app, circuit_readonly;
  END IF;
END
\$\$;

-- Ensure future tables created by circuit_migrator automatically grant DML to runtime roles
ALTER DEFAULT PRIVILEGES FOR ROLE circuit_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO circuit_app, circuit_worker;
ALTER DEFAULT PRIVILEGES FOR ROLE circuit_migrator IN SCHEMA public
  GRANT SELECT ON TABLES TO circuit_readonly, circuit_backup, circuit_definer;
ALTER DEFAULT PRIVILEGES FOR ROLE circuit_migrator IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO circuit_app, circuit_worker;
ALTER DEFAULT PRIVILEGES FOR ROLE circuit_migrator IN SCHEMA public
  GRANT EXECUTE ON FUNCTIONS TO circuit_app, circuit_worker;
SQL
done

echo "==> PostgreSQL roles and grants configured."
