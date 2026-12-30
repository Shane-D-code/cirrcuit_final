-- Supabase setup, part 2: run after "alembic upgrade head" so that login works under row-level security.
do $$ begin
  if not exists (select 1 from pg_roles where rolname='circuit_definer') then create role circuit_definer nologin bypassrls; end if;
end $$;
grant circuit_app to current_user with inherit true, set true;
grant circuit_definer to current_user with inherit true, set true;
grant usage, create on schema public to circuit_definer;
grant select on all tables in schema public to circuit_definer;
do $$ declare f record; begin
  for f in select p.oid::regprocedure::text as sig from pg_proc p where p.pronamespace='public'::regnamespace and p.prosecdef and p.proname like 'circuit\_%' loop
    execute format('alter function %s owner to circuit_definer', f.sig);
    execute format('revoke all on function %s from public', f.sig);
    execute format('grant execute on function %s to circuit_app, circuit_worker', f.sig);
  end loop;
end $$;
revoke create on schema public from circuit_definer;
alter default privileges for role circuit_app in schema public grant select on tables to circuit_definer;
revoke circuit_app from current_user;
revoke circuit_definer from current_user;
