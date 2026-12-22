# SQL Connect PostgREST Configuration

SQL Connect provides a `postgrest` schema, an empty `postgrest.pre_config()`
(never overwritten once edited), and a DDL trigger that auto-reloads PostgREST
on function changes. Configure PostgREST via `CREATE OR REPLACE FUNCTION` in a
new `sql/migrations/` file. Never set `pgrst.*` via `ALTER ROLE` or
`ALTER DATABASE` (Cloud SQL returns `permission denied`).

```sql
CREATE OR REPLACE FUNCTION postgrest.pre_config()
RETURNS void LANGUAGE sql AS $$
  SELECT set_config('pgrst.db_schemas', 'public, app', true),
         set_config('pgrst.db_max_rows', '500', true);
$$;
```

Always pass `true` as the third `set_config` argument. `pre_config()` runs in a
`READ ONLY` transaction (writes fail); keep only plain `set_config` calls. On
error, all settings revert to defaults; unparseable numbers/booleans revert that
key; invalid schema lists keep previous config.

`services describe` shows only `public` in `schemaDdl` and omits `pre_config()`.
Before editing `pre_config()`, read all `sql/migrations/` files and
`services describe` `migrations` statements, preserve every active `set_config`,
and write only in a new timestamped file (leave existing files untouched). Omit
a key (never `''`) to reset default; use empty `SELECT` (never `DROP FUNCTION`)
to clear all overrides.

Connection, pool, JWT, CORS, and `pgrst.db_pre_config` are managed and silently
ignored. Set only keys below unless the user names another upstream setting:

-   `pgrst.db_schemas` (default `'public'`): comma-separated API-exposed
    schemas; replaces full list, so keep `public` first (e.g., `'public, app'`)
    and never expose internal/system schemas. Clients use `Accept-Profile`
    (reads) / `Content-Profile` (writes). Grant `USAGE` on exposed schemas,
    object grants + RLS for `anon`/`authenticated`, and `service_role` grants if
    admin queries use that schema.
-   `pgrst.db_extra_search_path` (default `'public'`): comma-separated schemas
    appended to `search_path` without exposing endpoints; keep `public` first
    (e.g., `'public, app_helpers'`), grant `USAGE` to calling roles, keep client
    extensions in `public`.
-   `pgrst.db_aggregates_enabled` (default `'false'`): `'true'` enables
    `count()`, `sum()`, `avg()`, `min()`, `max()` in `select` (enforces grants
    and RLS).
-   `pgrst.db_max_rows` (default unlimited): recommended row cap (e.g.,
    `'500'`).

## Slow RPC Timeouts

Default `statement_timeout`: `3s` (`anon`), `8s` (`authenticated`), none
(`service_role`). Never raise role timeouts globally. For one slow RPC, set
`statement_timeout` (< `90s` API limit) on that function in a migration
(auto-reloads PostgREST and applies only to that RPC):

```sql
CREATE OR REPLACE FUNCTION public.monthly_report()
RETURNS bigint LANGUAGE sql STABLE SECURITY INVOKER
SET search_path = '' SET statement_timeout = '15s' AS $$
  SELECT COALESCE(SUM(amount_cents), 0)::bigint FROM public.invoices;
$$;
```
