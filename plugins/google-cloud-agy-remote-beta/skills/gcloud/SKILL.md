---
name: gcloud
description: >-
  Provides safety-critical validation, guardrails, and data reduction for Google
  Cloud SDK (gcloud) CLI operations across Google Cloud Platform (GCP) services
  and infrastructure. Use when planning, generating, constructing, proposing,
  describing, writing, or executing any gcloud CLI commands or shell scripts
  (such as deploy.sh) - including when answering questions about gcloud syntax,
  flags, field projections (--format, --filter, --sort-by, --limit), non-interactive
  execution (--quiet), or headless auth recovery. Don't use when writing client
  library code or raw REST/gRPC requests, or for third-party non-Google Cloud
  CLIs or pure local source code or firestore.rules edits that do not invoke
  gcloud.
---

# `gcloud` CLI Execution Guide

Commands run in headless shells with no stdin, bounded output buffers, and large
projects. Apply these rules to **every** `gcloud` command you run, propose, or
write into scripts/CI configs (even unexecuted ones), including commands from
other skills.

Run `gcloud` directly. Read [references/cli-usage.md](references/cli-usage.md)
only for ADC, service account keys/impersonation, Workload Identity Federation,
or named configs.

## 1. Always pass `--quiet`

Pass `--quiet` (`-q`) on every command you run or write into a script so
`gcloud` never hangs on interactive prompts. `--quiet` only suppresses CLI
prompts—never skip chat confirmation for risky changes (Section 6).

On long-running commands (`deploy`, `create`, `providers enable`), prefix
`CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF` (uppercase; `off` errors) to suppress
progress spinners.

## 2. Bound every `list` and `logging read`

Pass `--limit=<N>` (typically 20–50) on **every** `gcloud ... list` and
`gcloud logging read` command, including inside scripts (`gcloud --help` omits
`--limit`). Filter and sort server-side before limiting, and bound log reads by
resource and timestamp:

```bash
gcloud run revisions list --project="${PROJECT_ID}" --service="${SERVICE_NAME}" \
  --region="${REGION}" --sort-by="~metadata.creationTimestamp" --limit=5 \
  --format="value(metadata.name)" --quiet

gcloud logging read \
  "resource.type=cloud_run_revision AND resource.labels.service_name=${SERVICE_NAME} AND timestamp>=\"${SINCE}\"" \
  --project="${PROJECT_ID}" --limit=20 --quiet
```

Unknown field names? Inspect one item:
`gcloud <group> <resource> list --limit=1 --format=json --quiet`.

## 3. Deterministic output

When parsing output, use `--format="value(field)"` (single value) or
`--format="json(fieldA,fieldB)"` (structured data)—never the default table.

## 4. Explicit project and location

Pass `--project="${PROJECT_ID}"` (from `get-project`; preserve any user
`--project`) on every project-scoped command.

-   **`gcloud alpha express` exceptions**:
    `gcloud alpha express projects create` rejects `--project` and all
    `gcloud alpha express` commands reject `--billing-project`; pass
    `--project="${PROJECT_ID}"` to `gcloud alpha express projects add-billing`.

Resolve `${REGION}` via `canonical-location` and match each surface's flag:

-   `--region="${REGION}"`: Cloud Run (`gcloud [alpha] run ...`) and Starter
    Tier onboarding (`gcloud alpha express projects create --region=...`).
-   `--location="${REGION}"`: Firestore (`gcloud firestore databases create`)
    and Firebase SQL Connect (`gcloud alpha firebase sql services ...`). List
    valid locations with `gcloud <group> locations list --limit=50 --quiet`.

## 5. Non-Starter-Tier commands and plans: mandatory `gcloud help <leaf_command>`

Run or write routine commands covered by this skill and Starter Tier plugin
skills directly (`config`, `projects`, `alpha express`, `auth`, `logging read`,
`run services list/describe/delete`, `run revisions list`,
`run domain-mappings list/create/delete`, `services list`, and routine Starter
Tier `run deploy` commands in `cloud-run-deploy`).

For **every** other `gcloud` command (including non-Starter-Tier `run deploy`,
`run jobs`, `quotas`, `compute`, `container`, `spanner`, `alloydb`, `sql`,
`iam`, `privileged-access-manager`, `network-security`, `billing`, or other
`alpha`/`beta` surfaces), pre-existing flag memory is **stale**: you **MUST**
run `gcloud help <full leaf command>` before writing (including scripts like
`deploy.sh`), proposing, or executing it:

-   Validate the exact leaf command (parent-group help is not transitive). Never
    guess flags from memory or web search.
-   Always add `--quiet`, `--limit` (on `list`/`logging read`), `--project`, and
    location flags even when `gcloud help` omits them.
-   If a command, flag, or `gcloud help` fails with `Invalid choice:`,
    `unrecognized arguments:`, or a Terms of Service error, check
    `gcloud --version --quiet` per Section 7 Step 1 before concluding it is
    unavailable.
-   Preview live mutations with `--dry-run` or `--validate-only` when supported.

### Planning non-routine `gcloud` operations

Preserve all user-specified flags (e.g., `--project=<project_id>`) and cover:

1.  **Syntax validation**: run `gcloud help <leaf_command>` for unfamiliar
    surfaces.
2.  **Parameter check**: confirm required/optional flags and
    `--dry-run`/`--validate-only` support.
3.  **Dry-run preview**: propose or run `--dry-run`/`--validate-only` before
    live execution when supported.
4.  **Execution & authorization**: follow Section 6 for Prohibited Operations;
    otherwise execute/propose under all constraints in this skill.

## 6. Safety guardrails & Prohibited Operations denylist

Never execute any **Prohibited Operation** below without separate, explicit chat
confirmation—**even when the user's prompt directly requests it or names the
exact command** (unless already explicitly confirmed, e.g., "Yes, I confirm").
Read-only checks (`gcloud help`, `gcloud config list`) are permitted. Stop,
present the exact proposed command (`--project`, location, `--quiet`), state the
security/blast-radius risk (e.g., granting `roles/run.invoker` to `allUsers`
exposes a service publicly without auth), and wait for confirmation:

-   **IAM policy, role, or binding changes** (`add-iam-policy-binding`,
    `set-iam-policy`, `remove-iam-policy-binding`, service account keys, public
    firewall rules): privilege escalation, lockout, disruption, or data
    exposure. (Starter Tier exception: removing `allUsers` via
    `remove-iam-policy-binding` per `cloud-run-deploy` Section 3 when asked to
    make a service private.)
-   **Proactive API enabling (`gcloud services enable`)**: on Starter Tier,
    never run it (core APIs are pre-enabled; `serviceusage.services.enable` is
    denied). On billed `BYOP`, for new app provisioning (`starter-tier-state`),
    check enabled APIs upfront
    (`gcloud services list --enabled --limit=500 --quiet`) and confirm before
    batch-enabling missing APIs; for other `BYOP` ops, assume enabled unless an
    error shows otherwise, and confirm before enabling.
-   **`gcloud * delete`** (and any `destroy` or data-wiping command, including
    `projects delete`): irreversible destruction or data loss.
-   **`gcloud billing *`**: disruption or unbounded cost (`add-billing` owns
    this; never link billing directly on Starter Tier).
-   **`gcloud organizations *`**: org-wide security impact.
-   **`gcloud kms *`**: permanent lockout of encrypted data.
-   **`gcloud infra-manager deployments apply`**: autonomous IaC can destroy
    managed resources.
-   **Unrequested paid infrastructure**: GKE clusters, Cloud SQL/Spanner, VMs.

Routine non-prohibited creates/updates explicitly requested (e.g., "deploy my
app", or writing an unexecuted script) are approved by the request. Classify
Starter Tier errors with
[`../add_billing/references/starter_tier_errors.md`](../add_billing/references/starter_tier_errors.md)
before retrying.

## 7. Remote host SDK and sign in

Check configured project via
`gcloud config list --format="json(core.account,core.project)" --quiet`, and
verify credentials per `remote-env-auth.md`:

1.  **Missing or outdated (`< 595.0.0`)**: requires Google Cloud SDK `595.0.0`+
    (`HEAD` builds satisfy this floor) for Starter Tier onboarding, Firebase SQL
    Connect, and Cloud Run unified-build flags. If `gcloud` is missing
    (`command not found`), or on `Invalid choice:`, `unrecognized arguments:`,
    `'Invalid Terms of Service ID(s): firebase'`,
    `Terms of Service not supported by this gcloud version`, or version-check
    errors, run `gcloud --version --quiet` (when present) and report if `gcloud`
    is missing or below `595.0.0` without installing or updating it autonomously
    (see `remote-env-auth.md`).
2.  **Components** (e.g., `alpha`): `gcloud alpha` is preinstalled on remote
    hosts (and bundled by APT/DNF). Never install `universal-maker` or
    `google-cloud-cli-universal-maker`, and never autonomously install `gcloud`
    or modify OS packages on remote hosts.
3.  **No active account (`core.account` unset)**: check `remote-env-auth.md`
    first; if no injected `gcloud` credential is active, reuse a stored
    credential (skip after `Reauthentication required` or `RefreshError`):

    ```bash
    ACCOUNT=$(gcloud auth list --format="value(account)" --limit=1 --quiet)
    gcloud config set account "${ACCOUNT}" --quiet
    ```

    If multiple accounts exist (`gcloud auth list --limit=10 --quiet`) and the
    choice is unclear, ask the user. Do not run `gcloud auth login` when a
    stored credential or injected credential is active.
4.  **Unauthenticated or reauthentication required**: follow
    `remote-env-auth.md` rather than running
    `gcloud auth login --no-launch-browser`.
5.  **Client libraries / local code**: use `GOOGLE_APPLICATION_CREDENTIALS`
    (ADC) when set; see [references/cli-usage.md](references/cli-usage.md) for
    service account, impersonation, and WIF flows.
