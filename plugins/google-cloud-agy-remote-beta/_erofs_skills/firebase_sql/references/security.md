# SQL Connect Security

Write grants, RLS policies, views, and functions in `sql/migrations/`.
`auth.uid()` returns the Firebase UID as `TEXT` (`NULL` for `anon`);
`auth.jwt()` returns claims as `jsonb`. Grant `anon` only when unauthenticated
access is requested.

## Grants & Columns

-   Enable RLS on every table in exposed schemas. Backend-only tables: RLS
    enabled, zero client grants/policies (`service_role` bypasses RLS and has
    `public` privileges).
-   Use identity columns or UUID defaults instead of `SERIAL` (avoids needing
    sequence grants).
-   Grant only needed commands per role—never `GRANT ALL` or grant to `PUBLIC`.
    Use column-level `INSERT`/`UPDATE` grants to exclude protected columns
    (generated IDs, `created_at`, counters, role flags, owner/FK on updates,
    third-party status/flags). If an owner column defaulted to `auth.uid()` is
    omitted from `INSERT` grant, omit it from client writes too.
-   Filtered updates/deletes and `RETURNING` require `SELECT` grant and policy.
-   RLS filters rows, not columns: move private profile fields (`phone`,
    `email`) to a separate owner-only table (column-level `SELECT` breaks
    `select('*')` and hides fields from owners).
-   `GRANT` only on objects (tables, columns, sequences, functions); never grant
    role membership or `ALTER`/`CREATE` roles.

## RLS Policies

-   One policy per command with explicit `TO anon` or `TO authenticated` (never
    `FOR ALL`, `auth.role()`, or omitted `TO`). Wrap `(select auth.uid())` /
    `(select auth.jwt())` for per-query caching; index FKs and policy columns.
-   `INSERT` needs `WITH CHECK`. On `UPDATE`, omitted `WITH CHECK` reuses
    `USING`—never write looser `WITH CHECK (true)` (allows forging/reassigning
    owners). Unauthenticated forms: grant `anon` `INSERT` on submitted columns
    only (no `SELECT`), add non-empty/length checks in `WITH CHECK`, and omit
    `.select()` on client insert.
-   Unfiltered `UPDATE`/`DELETE` skips `SELECT` policies—`USING` alone must
    restrict rows.
-   `USING (true)` for `authenticated` exposes all rows to every signed-in
    user—use only for shared catalogs, never private rows or restricted groups
    (e.g., staff). Authorize restricted roles/multi-party rows via `auth.uid()`
    against non-client-writable tables/columns or backend `auth.jwt()` claims,
    never client-writable columns or query filters.
-   Child tables: check parent ownership/privacy via `EXISTS` on parent (and
    grant `SELECT` on parent). Two-party workflows (approvals, check-ins):
    constrain starting status in `INSERT` `WITH CHECK`, grant column-level
    `UPDATE` only on status, restrict `UPDATE` policy to approving party.
-   Owner-managed tables (e.g., team memberships, group rosters): restrict
    `INSERT`, `UPDATE`, and `DELETE` to the owner/admin; do not add unrequested
    self-removal or self-service clauses (`OR (select auth.uid()) = user_id`)
    unless asked.
-   Avoid mutual policy recursion: keep one table subquery-free, or use a
    `STABLE SECURITY DEFINER` helper in an unexposed schema (e.g., `private`)
    checking `auth.uid()`, with `PUBLIC` `EXECUTE` revoked and `EXECUTE` granted
    to `authenticated`.

```sql
CREATE TABLE notes (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id TEXT NOT NULL DEFAULT auth.uid(),
  body TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX notes_user_id_idx ON notes (user_id);
ALTER TABLE notes ENABLE ROW LEVEL SECURITY;
GRANT SELECT, DELETE ON notes TO authenticated;
GRANT INSERT (user_id, body), UPDATE (body) ON notes TO authenticated;
CREATE POLICY notes_select ON notes FOR SELECT TO authenticated
  USING ((select auth.uid()) = user_id);
CREATE POLICY notes_insert ON notes FOR INSERT TO authenticated
  WITH CHECK ((select auth.uid()) = user_id);
CREATE POLICY notes_update ON notes FOR UPDATE TO authenticated
  USING ((select auth.uid()) = user_id) WITH CHECK ((select auth.uid()) = user_id);
CREATE POLICY notes_delete ON notes FOR DELETE TO authenticated
  USING ((select auth.uid()) = user_id);
```

## Views & Functions

-   Views run as owner by default: set `security_invoker = true`, grant callers
    base-table access/policies, never expose materialized views or foreign
    tables to clients.
-   Default functions/triggers to `SECURITY INVOKER`, `SET search_path = ''`,
    schema-qualified names. Never wrap readable rows in `SECURITY DEFINER`.
-   Use `SECURITY DEFINER` only when `INVOKER` cannot model the access (public
    totals over private rows, counter increments on non-updatable rows, breaking
    policy recursion): mark `STABLE` (read) or `VOLATILE` (write),
    `SET search_path = ''`, schema-qualify all objects, no dynamic SQL,
    authorize via `auth.uid()` inside body (not a user ID param), return only
    aggregates/booleans/`void`, `REVOKE EXECUTE ... FROM PUBLIC`, and grant
    `EXECUTE` only to callers.

```sql
CREATE VIEW note_bodies WITH (security_invoker = true) AS SELECT id, body FROM notes;
GRANT SELECT ON note_bodies TO authenticated;

CREATE FUNCTION public.increment_views(p_id BIGINT) RETURNS void
LANGUAGE sql VOLATILE SECURITY DEFINER SET search_path = '' AS $$
  UPDATE public.products SET view_count = view_count + 1 WHERE id = p_id;
$$;
REVOKE EXECUTE ON FUNCTION public.increment_views(BIGINT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.increment_views(BIGINT) TO anon, authenticated;
```

## Troubleshooting (`42501`)

`permission denied` = missing grant or ungranted write column;
`new row violates row-level security policy` = policy rejected row; `0 rows` =
RLS filtered rows (including filtered writes lacking `SELECT` policy). Treat API
grant hints (e.g., granting `anon`) as pointers only—scope grants to exact role
and columns in a new `sql/migrations/` file, or omit ungranted columns from
client writes. Never fix by disabling RLS, granting `anon`, `USING (true)` on
private rows, `SECURITY DEFINER`, or altering roles.
