# Cloud Logging & LQL Query Reference (`gcloud logging read`)

Reference for LQL filters and querying Cloud Run revision logs and Cloud Audit
Logs via `gcloud logging read`.

## 1. Execution Invariants

-   **Troubleshooting & Explicit Requests Only**: Never run
    `gcloud logging read` on healthy HTTP 200 services; query only on
    deploy/startup failure, 4xx/5xx/latency issues, or explicit user request.
-   **Mandatory Flags**: Always pass
    `--project=$(gcloud config get project --quiet)` (or
    `--project="${PROJECT_ID}"`), `--limit=<N>` (e.g. `--limit=20`), and
    `--quiet`.
-   **Structured Output**: Use
    `--format="json(timestamp,severity,textPayload,jsonPayload,httpRequest,protoPayload,trace)"`
    (or `--format=json`) when parsing structured fields.
-   **Lookback Window**: Defaults to `--freshness=1d` (`--order=desc`). Use
    `--freshness=1h` (or `30m`/`1d`) OR explicit RFC 3339 UTC bounds
    (`timestamp >= "2026-01-15T00:00:00Z"`). Never combine `--freshness` and
    `timestamp` (mutually exclusive; rejected by `gcloud`).

## 2. Core LQL Syntax

-   **Quotes & Booleans**: Double-quote (`"`) string literals inside LQL (use
    outer single quotes in bash). Uppercase booleans (`AND`, `OR`, `NOT`, or
    `-`), grouped with `(...)`.
-   **Operators**: `=`, `!=`, `>`, `>=`, `<`, `<=`; `:` (has/substring—avoid on
    `protoPayload.methodName` to prevent false positives); `=~` / `!~`
    (case-sensitive unanchored RE2; prefix `"(?i)"` for case-insensitive).
-   **Value Lists**: `severity=("ERROR" OR "CRITICAL")`,
    `httpRequest.requestMethod=("POST" OR "PUT")`.
-   **Nulls & Presence**: `field:*` checks presence (`jsonPayload.error:*`). On
    absent fields, `missingField!="val"` is `FALSE`, while
    `NOT missingField="val"` is `TRUE`. Explicit JSON null:
    `jsonPayload.field=NULL_VALUE`.
-   **Case & Special Chars**: `jsonPayload.*` and `labels.*` are case-sensitive;
    quote keys with `/` or `.` (`labels."run.googleapis.com/execution_name"`).
-   **`SEARCH()`**: Case-insensitive token search: `SEARCH("tok1 tok2")` or
    `SEARCH(textPayload, "tok1 tok2")`. Never put booleans inside `SEARCH()`;
    combine calls (`SEARCH("OOM") OR SEARCH("Out of memory")`). Exact phrase:
    ``SEARCH("`connection refused`")``.

## 3. Cloud Run Log Streams (`resource.type="cloud_run_revision"`)

Filter with `resource.type="cloud_run_revision"` and
`resource.labels.service_name="<SERVICE_NAME>"`:

-   `log_id("run.googleapis.com/requests")`: HTTP gateway logs
    (`httpRequest.status`, `requestMethod`, `requestUrl`, `latency`, `remoteIp`,
    `userAgent`).
-   `log_id("run.googleapis.com/stdout")` /
    `log_id("run.googleapis.com/stderr")`: Container output (`textPayload` or
    `jsonPayload`).
-   **Trace Correlation**: Filter
    `trace="projects/<PROJECT_ID>/traces/<TRACE_ID>"` to isolate all container
    logs for one concurrent HTTP request.

### Canonical Cloud Run Queries

```bash
# Startup failures, crashes, app errors (stderr or ERROR+):
gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="<SERVICE_NAME>" AND (log_id("run.googleapis.com/stderr") OR severity>=ERROR)' --project=$(gcloud config get project --quiet) --limit=20 --quiet

# Failing HTTP 5xx requests:
gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="<SERVICE_NAME>" AND log_id("run.googleapis.com/requests") AND httpRequest.status>=500' --project=$(gcloud config get project --quiet) --limit=20 --quiet

# Slow HTTP requests (> 2s):
gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="<SERVICE_NAME>" AND log_id("run.googleapis.com/requests") AND httpRequest.latency>"2s"' --project=$(gcloud config get project --quiet) --limit=20 --quiet

# Correlate all logs for a single HTTP request trace:
gcloud logging read 'resource.type="cloud_run_revision" AND trace="projects/<PROJECT_ID>/traces/<TRACE_ID>"' --project=$(gcloud config get project --quiet) --limit=50 --quiet
```

## 4. Cloud Audit Logs (`cloudaudit.googleapis.com`)

-   **Streams**: `log_id("cloudaudit.googleapis.com/activity")` (Admin Activity
    mutations), `log_id("cloudaudit.googleapis.com/policy")` (Org/security
    policy denials), `log_id("cloudaudit.googleapis.com/system_event")` (system
    events).
-   **Key `protoPayload` Fields**: `status.code!=0`, `status.message`,
    `authenticationInfo.principalEmail`, `authorizationInfo.permission`,
    `authorizationInfo.granted`, `methodName` (use `=` for full name or
    `SEARCH(protoPayload.methodName, "SetIamPolicy")`),
    `serviceData.policyDelta.bindingDeltas` (`action="ADD"`/`"REMOVE"`, `role`,
    `member`).

### Canonical Audit Log Queries

```bash
# Failed admin / deploy calls:
gcloud logging read 'log_id("cloudaudit.googleapis.com/activity") AND protoPayload.status.code!=0' --project=$(gcloud config get project --quiet) --limit=20 --quiet

# Org / security policy denials:
gcloud logging read 'log_id("cloudaudit.googleapis.com/policy") AND severity>=ERROR' --project=$(gcloud config get project --quiet) --limit=20 --quiet

# Project IAM modifications (SetIamPolicy):
gcloud logging read 'log_id("cloudaudit.googleapis.com/activity") AND resource.type="project" AND protoPayload.methodName="SetIamPolicy"' --project=$(gcloud config get project --quiet) --limit=20 --quiet
```
