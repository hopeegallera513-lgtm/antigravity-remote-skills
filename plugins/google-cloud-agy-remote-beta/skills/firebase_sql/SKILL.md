---
name: firebase-sql
description: >-
  Designs, provisions, migrates, queries, and troubleshoots relational
  PostgreSQL databases using Firebase SQL Connect. Do NOT use for general
  application or database persistence requests without an explicit
  SQL/relational requirement, or for NoSQL document use cases—Cloud Firestore
  (`firebase-integration`) is the default. Use ONLY if the user explicitly
  requests PostgreSQL, Postgres, MySQL, MariaDB, SQL Server, SQL, an RDBMS, a
  relational or managed relational database, Firebase SQL, Firebase SQL Connect,
  Cloud SQL, SQL tooling or extensions (Drizzle, Prisma, pgvector), SQL DDL
  schemas (tables, foreign keys, indexes, RLS policies), triaging Postgres or
  Cloud SQL logs/`ALERT` entries (`cloudsqladmin`, `firebasesuperuser`,
  `postgres.log`) or Cloud Logging filters for a Firebase SQL / Cloud SQL
  instance, or works with an existing Firebase SQL service or `sql/migrations/`
  directory.
---

# Firebase SQL

Use Firebase SQL Connect (`firebase/sql`) only for explicit SQL/relational
requests or workspaces already using Firebase SQL; otherwise default to Cloud
Firestore (`firebase-integration`). Use `gcloud alpha firebase sql`,
`firebasedataconnect.googleapis.com`, PostgREST, or `firebase/sql`—never
`sqladmin.googleapis.com` or `gcloud sql` admin ops unless shown below.

## Workflows

1.  **Schema Design & DDL**:

    -   Always write PostgreSQL DDL (`CREATE TABLE`, `PRIMARY KEY`, explicit
        `FOREIGN KEY ... REFERENCES`, `CREATE INDEX`) to workspace
        `sql/migrations/<YYYYMMDDHHMMSS>_<name>.sql` (14-digit UTC,
        `^[0-9]{14}_[A-Za-z0-9_-]+\.sql$`; never root `schema.sql` or scratch),
        even for design-only requests; for design-only, present schema and ask
        before `services create`.
    -   `auth.uid()` is `TEXT` (never `UUID`); never store passwords. Omit
        `users` for unauthenticated apps or private-only rows
        (`user_id TEXT NOT NULL DEFAULT auth.uid()` on user-owned tables); add
        `users (id TEXT PRIMARY KEY DEFAULT auth.uid())` only for shared
        profiles/joins. Follow
        [Data Access & Security](#data-access-and-security) on all DDL changes.

2.  **Provision & Delete Services**:

    -   `<service-id>` = `<app-name>` (fallback `<project-id>` if unnamed).
        Resolve `${PROJECT_ID}` (`get-project`) and `${REGION}`
        (`canonical-location`; `--location="${REGION}"`, not `--region`).
    -   **Default**: omit `--cloud-sql-instance-id`/`--database-id` (created as
        `<service-id>`). App provisioning: scaffold
        `sql/migrations/<YYYYMMDDHHMMSS>_init.sql` first +
        `--sql-source-dir=sql/`: `gcloud alpha firebase sql services create
        <service-id> --project="${PROJECT_ID}" --location="${REGION}"
        [--sql-source-dir=sql/] --quiet`
    -   **P4SA delay**: If first `services create` fails with
        `Could not validate the Cloud SQL instance`,
        `cannot access Cloud SQL as P4SA`, `cannot access PostgreSQL as P4SA`,
        or `[p4sa not ready]`, wait 30s and retry up to 5x without asking,
        adding `--cloud-sql-instance-id=<service-id> --database-id=<service-id>`
        (unless set); report after 5 failures.

    -   **Pass both
        `--cloud-sql-instance-id=<instance-id> --database-id=<database-id>` ONLY
        for** (default `<database-id>`: `<app-name>-database` or
        `<project-id>-database`): **instance collision** (Cloud SQL
        `<service-id>` exists—don't auto-retry; ask reuse vs new
        `<service-id>`); **explicit reuse** (or post-quota—if unnamed, run
        `gcloud sql instances list --project="${PROJECT_ID}"
        --format="value(name)" --limit=50 --quiet`, wait); **explicit custom
        IDs**.

    -   **Instance quota reached**: Don't retry; invoke `add-billing`
        ([`../add_billing/references/starter_tier_errors.md`](../add_billing/references/starter_tier_errors.md)).

    -   **Delete** (only when asked): Warn instance deletion permanently deletes
        all data and breaks apps, confirm first (no `--validate-only`), run
        `gcloud alpha firebase sql services delete <service-id>
        --project="${PROJECT_ID}" --location="${REGION}" --quiet`, then run the
        printed instance-delete command (`--quiet`) if confirmed.

3.  **Migrations & Updating Services**:

    -   **Inspect**: List `sql/migrations/` directly (don't stop at `sql/`) and
        check app code (`src/`, `.from()`), then run `gcloud alpha firebase sql
        services describe <service-id> --project="${PROJECT_ID}"
        --location="${REGION}"` (`schemaDdl`, `migrations`).
    -   **Immutable applied files**: Never edit/overwrite/rename/delete applied
        `sql/migrations/` files (restore via `services describe` only if missing
        locally/reported missing; keep restored + new migrations in workspace
        `sql/migrations/`, never scratch). Add changes in
        `sql/migrations/<YYYYMMDDHHMMSS>_<name>.sql` (`date -u +%Y%m%d%H%M%S` >
        latest applied); fix *unapplied* failing files in place.
    -   **Apply & update app code** (`--sql-source-dir=sql/`, never
        `sql/migrations` which no-ops): `gcloud alpha firebase sql services
        update <service-id> --project="${PROJECT_ID}" --location="${REGION}"
        --sql-source-dir=sql/ --quiet`. On exit 0, run
        [Schema Lints](#schema-lints) and update affected queries/UI (`src/`).
    -   **Confirmation rules**: **Apply directly**: additive/security
        (`CREATE TABLE`, `ADD COLUMN`, `CREATE INDEX`, `GRANT`, `REVOKE`, RLS)
        even for feature requests; explicit column splits/refactors with
        in-migration `UPDATE ... SET` backfill (after `ADD COLUMN`, before
        `DROP COLUMN`), then update app code. **Confirm before
        `services update`**: unbackfilled data loss (`DROP TABLE`,
        `DROP COLUMN`, `TRUNCATE`, incompatible type change, even if requested)
        and implicit refactors (split/reshape/rename/drop) from UI/app-only
        requests. **UI-only removals**: update app/SDK without dropping the DB
        column; note it was preserved.
    -   **Ledger conflicts (`FAILED_PRECONDITION`)**: **Stale unapplied
        timestamp**
        (`is not applied and is not newer than the latest applied version`) →
        rename unapplied `.sql` to current 14-digit UTC > latest applied (keep
        applied untouched). **Missing remotely-applied migration**
        (`applied migration <version>_<name> is missing from migration_steps` /
        `Query _postgres.migrations via IntrospectGraphql`) → read `migrations`
        via `services describe`, restore `sql/migrations/<version>_<name>.sql`
        from `statements`, re-run `services update --sql-source-dir=sql/`.

4.  **Managing & Querying Data**:

    -   **Console link**: For general browsing without PostgREST, resolve
        `<project-id>`, `<location>`, and `<service-id>`
        (`services list`/`describe`) and share
        `https://console.firebase.google.com/project/<project-id>/dataconnect/locations/<location>/services/<service-id>/data?utm_source=<agent_name>`.
    -   **`gcloud alpha firebase sql rest`**: Check `services describe` or
        `sql/migrations/` for names, then pass relative `<path>` under
        `/postgrest/`. Runs as `service_role` (bypasses RLS) billing
        `--project`; never direct HTTP, raw tokens, or `Authorization`. Need a
        new column? Run `services update --sql-source-dir=sql/` **first**, then
        `PATCH`. Base command: `gcloud alpha firebase sql rest "<path>"
        --service=<service-id> --location="${REGION}" --project="${PROJECT_ID}"
        --quiet [flags]`
        -   **GET**: `"<table_name>?select=*"` (`?<col>=eq.<val>`). **Count**:
            `"<table_name>?<filter_col>=eq.<filter_val>"` +
            `--head --header="Prefer: count=exact"` (`Content-Range`, no
            aggregates).
        -   **POST** (default w/ `--json`/`--data`): `"<table_name>"` +
            `--header="Prefer: return=representation" --json='{"<column>":
            "<value>"}'`. **RPC**: `"rpc/<function_name>"` +
            `--json='{"<arg>": "<value>"}'`.
        -   **PATCH/DELETE** (filter mandatory):
            `"<table_name>?<filter_col>=eq.<filter_val>"` + `--request=PATCH
            --header="Prefer: return=representation" --json='{"<column>":
            "<new_value>"}'` or `--request=DELETE`.
        -   **Test RLS live** (always live for `authenticated`/`anon`; never
            from `sql/migrations/` alone):
            `--impersonate-auth-claims='{"sub":"<uid>"}'` or
            `--impersonate-unauthenticated` (omit for `service_role`; never
            `X-Firebase-Auth-Impersonate`).
    -   **Seeding**: Put `INSERT INTO ...` in a new timestamped
        `sql/migrations/<YYYYMMDDHHMMSS>_<name>.sql` (never `sql/seed.sql`),
        apply via `services update --sql-source-dir=sql/` (no PostgREST check).

5.  **Creating Apps**:

    -   For Firebase SQL Connect apps with users, "my" data, or visitor writes
        (not external MySQL/`pg`), add Google Sign-In via `firebase-integration`
        even if unasked (show main screen, prompt on first save); scope
        writes/private reads to `authenticated`
        (`user_id = (select auth.uid())`), `anon` only `SELECT` public or
        `INSERT` anonymous forms.
    -   Use Firebase client SDKs only—never PostgreSQL drivers/raw TCP (even
        server-side) or middleware APIs.
    -   Web only (assume web if unspecified; stop and say unsupported for
        mobile/Android/iOS). Read `./references/web.md` only when
        scaffolding/installing a web frontend (skip
        schema/migration/provisioning-only).

## Data Access and Security

Read `./references/security.md` **only** for grants, RLS policies, views,
functions, or `42501` (skip simple `ADD/DROP COLUMN`/index, seeding, ledger
fixes, or schema-less provisioning). Internal roles (`firebasesuperuser`
setup/Dev Edition pooling; `firebaseowner_*` migrations) appear in logs
(`./references/cloud_sql_logs.md`). Per transaction: clients run as `anon` or
`authenticated` (incl. Firebase anonymous sign-in; RLS enforced, no initial
grants); OAuth admin backends run as `service_role` bypassing RLS (no
`service_role` grants/policies in `public`; never expose admin creds). Add no
unrequested tables, columns, roles, self-service/self-removal policies, or
status checks; never privatize public/shared rows. Always: enable RLS on every
table; never `GRANT ALL`, `PUBLIC` grants, role membership, or `ALTER`/`CREATE`
roles; column-scope `INSERT`/`UPDATE`; one policy per command with explicit
`TO`, `(select auth.uid())`, `WITH CHECK` on `INSERT` (never looser on
`UPDATE`), self-sufficient `UPDATE`/`DELETE` `USING`; `security_invoker = true`
views; `SECURITY INVOKER` + `SET search_path = ''` functions.

## PostgREST Configuration

Most apps need no changes. Aggregates (`count()`, `sum()`, `avg()`, `min()`,
`max()` in `select`) need `pgrst.db_aggregates_enabled` in
`postgrest.pre_config()`. Read `./references/postgrest_config.md` only for
Supabase/PostgREST migration, extra schemas, `search_path`, aggregates, row
caps, or RPC timeouts.

## Schema Lints

Run only after `services update` applies a migration, or on deployed-service
review requests (skip design-only or plain `services create`; stop if `lints` is
empty or `INFO`-only without review): `gcloud alpha firebase sql services
describe <service-id> --project="${PROJECT_ID}" --location="${REGION}"
--format="json(lints)"`

-   Keep app behavior, logic, and table structure unchanged; treat `remediation`
    as a hint and check `.from()`/`.rpc()` and `sql/migrations/` first.
-   Enabling RLS blocks commands without policies (add policies for queries);
    revoking `PUBLIC` `EXECUTE` requires re-granting callers; fix mutable
    `search_path` on invoker/trigger functions with
    `SET search_path = public, pg_temp`.
-   Fix lints on this task's migrations (or reviews) preserving access; on older
    objects fix only if behavior stays identical else report; leave
    behavior-changing lints open and ask.
-   Batch fixes in one `sql/migrations/` file, apply via one `services update`,
    run one `services describe --format="json(lints)"` (skip separate
    full/`schemaDdl`/`migrations` describe; fix only new items), and report
    fixed/kept/open in one line.

## Cloud SQL Logs

Cloud SQL maps PostgreSQL `FATAL` terminations to Cloud Logging `ALERT` (managed
pause/resume resets and pre-creation probes appear as `ALERT` on healthy
instances). Read `./references/cloud_sql_logs.md` before reporting logs as DB
issues or writing Firebase SQL Connect filters/dashboards.
