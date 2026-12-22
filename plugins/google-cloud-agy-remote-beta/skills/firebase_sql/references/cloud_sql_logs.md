# Cloud SQL Logs for Firebase SQL Connect

Cloud SQL maps PostgreSQL `FATAL` messages to Cloud Logging `ALERT` severity
(`PANIC` to `EMERGENCY`, `ERROR` to `ERROR`, `WARNING` to `WARNING`, and
`LOG`/`INFO` to `INFO`). In PostgreSQL, `FATAL` ends a single backend session,
not the instance. Do not treat Cloud SQL `ALERT` severity alone as an outage or
report the benign lifecycle noise below as a root cause.

## Benign Lifecycle & Setup Noise

-   **Managed pause, resume, and maintenance (`ALERT` / `ERROR` / `INFO`)**:
    `db=cloudsqladmin,user=cloudsqladmin` emits
    `FATAL: terminating connection due to administrator command` (`57P01`,
    `ALERT`), `FATAL: the database system is shutting down` / `starting up`
    (`ALERT`), and `ERROR: canceling statement due to user request` (`ERROR`),
    alongside `received fast shutdown request`,
    `aborting any active transactions`, and
    `logical replication launcher ... exited with exit code 1` (`INFO`).
    Developer Edition instances pause after ~15 minutes of inactivity and wake
    on the next query (`gcloud sql instances describe` displays `state: STOPPED`
    with `settings.activationPolicy: NEVER`, while the Cloud SQL Admin REST API
    reports `state: RUNNABLE` with `settings.activationPolicy: NEVER`). Managed
    maintenance restarts also issue a fast shutdown and can emit `57P01` on
    `firebasesuperuser` or
    `service-<project-number>@gcp-sa-firebasedataconnect.iam` connections.
    Earlier timestamps on pre-provisioned managed instances are normal.
-   **One-time pre-creation database probe (`ALERT`)**: `db=<db>` with
    `FATAL: database "<db>" does not exist` (PostgreSQL emits two spaces after
    `FATAL:`) under `user=firebasesuperuser` (Developer Edition) or
    `user=service-<project-number>@gcp-sa-firebasedataconnect.iam` (Cloud SQL
    Enterprise / Enterprise Plus). Emitted once right before creating a new
    database; investigate only if `services create` fails or it repeats after
    the service is live.
-   **Initial role-setup membership warnings (`WARNING`)**:
    `WARNING: role "..." has not been granted membership in role "..."` under
    `user=firebasesuperuser` or
    `user=service-<project-number>@gcp-sa-firebasedataconnect.iam` during
    idempotent permission setup (`REVOKE`) on newly provisioned databases.
-   **Managed startup and TLS reload noise (`WARNING` / `INFO`)**: Unprefixed
    managed-extension STDERR startup warnings (lines without `db=`/`user=`) and
    `LOG: could not access private key file "server.key"` /
    `could not load root certificate file "root.crt"` /
    `SSL configuration was not reloaded` (`INFO`) during managed setup (TLS is
    terminated by Cloud SQL's managed proxy).
-   **Unrelated policy denials (`ERROR`)**:
    `log_id("cloudaudit.googleapis.com/policy")` `ERROR` entries from
    non-database services (such as `securitycenter.googleapis.com` or
    `cloudaicompanion.googleapis.com`) on Starter Tier projects are unrelated to
    Cloud SQL or Firebase SQL Connect (scope `policy` queries to the database
    services below).

## Actionable Errors & Cloud Logging Filter

-   **Provisioning, deploy, and migration failures**: Check
    `log_id("cloudaudit.googleapis.com/activity")` and
    `log_id("cloudaudit.googleapis.com/policy")` with `severity>=ERROR`
    (non-zero `protoPayload.status.code`) for
    `protoPayload.serviceName=("firebasedataconnect.googleapis.com" OR
    "cloudsql.googleapis.com" OR "sqladmin.googleapis.com")` (Cloud SQL admin
    activity logs emit `cloudsql.googleapis.com`, including routine `NOTICE`
    entries for `cloudsql.instances.connect` excluded by `severity>=ERROR`,
    while `cloudsql.instances.login` logs to `data_access`; `policy` with
    `sqladmin.googleapis.com` catches VPC-SC and org-policy denials). Matching
    migration SQL errors appear in `postgres.log` at `severity=ERROR` under
    `user=firebaseowner_<db>_<schema>`.
-   **Application query, grant, and RLS errors**: Check `4xx`/`5xx` responses
    from `firebasedataconnect.googleapis.com` (`42501`, `42703`, `57014`,
    `PGRST*`) and `postgres.log` `severity=ERROR` lines on `db=<db>`. Developer
    Edition pools connections as `user=firebasesuperuser` and switches roles per
    transaction (`SET LOCAL ROLE`), so real app errors (`permission denied`, RLS
    violations, missing columns, statement timeouts) log under
    `user=firebasesuperuser` with `STATEMENT: WITH pgrst_source AS ...` —
    **never blanket-exclude `user=firebasesuperuser`**. On Cloud SQL Enterprise
    / Enterprise Plus, they log under
    `user=service-<project-number>@gcp-sa-firebasedataconnect.iam`.
-   **Capacity, auth, and instance crashes**: Watch `postgres.log` for
    `remaining connection slots are reserved` or `too many clients already`
    (`53300`), `password authentication failed` (`28P01`), `out of memory`
    (`53200`), `could not extend file` (`53100`), and `PANIC:` (`EMERGENCY`).
    Instance-level crashes (`PANIC:`) and background-worker errors can log with
    `db=,user=,host=`, so exclude `db=cloudsqladmin` rather than filtering
    strictly to `db=<db>`.
-   **Triage and dashboard filter**: Use the filter below for noise-free triage
    and dashboards (for production alerts, threshold on repeated
    `database "<db>" does not exist` occurrences instead of dropping them
    permanently; `FATAL: +database` matches PostgreSQL's two-space spacing):

```text
(
  resource.type="cloudsql_database"
  AND log_id("cloudsql.googleapis.com/postgres.log")
  AND severity>=ERROR
  AND NOT textPayload:"user=cloudsqladmin"
  AND NOT textPayload:"db=cloudsqladmin"
  AND NOT (
    textPayload=~"user=(firebasesuperuser|service-[0-9]+@gcp-sa-firebasedataconnect[.]iam)[, ]"
    AND textPayload=~"FATAL: +database \"[^\"]+\" does not exist"
  )
)
OR (
  (log_id("cloudaudit.googleapis.com/activity") OR log_id("cloudaudit.googleapis.com/policy"))
  AND protoPayload.serviceName=("firebasedataconnect.googleapis.com" OR "cloudsql.googleapis.com" OR "sqladmin.googleapis.com")
  AND severity>=ERROR
)
```
