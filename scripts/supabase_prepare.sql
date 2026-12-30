-- Supabase setup, part 1: run before "alembic upgrade head". The circuit_app role must already exist.
do $$ begin
  if not exists (select 1 from pg_roles where rolname='circuit_user') then create role circuit_user nologin; end if;
  if not exists (select 1 from pg_roles where rolname='circuit_worker') then create role circuit_worker nologin; end if;
end $$;
grant usage, create on schema public to circuit_app;
alter default privileges in schema public revoke all on tables from anon, authenticated;
alter default privileges in schema public revoke all on sequences from anon, authenticated;
alter default privileges in schema public revoke all on functions from anon, authenticated;
