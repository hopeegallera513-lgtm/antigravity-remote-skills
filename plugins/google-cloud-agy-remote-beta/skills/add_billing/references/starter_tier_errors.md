# Starter Tier Error Triage (Starter Tier Projects Only)

Read only **after** a `gcloud`, Firebase, or SDK call fails on a Starter Tier
project. Classify every failure before retrying:

-   **WAIT**: Transient; tell user, wait, retry once.
-   **FIX**: Wrong Starter Tier command, goal achievable; correct and retry.
-   **UPGRADE**: Outside Starter Tier; stop and follow Section 3.

After a **WAIT** or **FIX** retry succeeds (e.g., `--max=1`, `--no-cpu-boost`,
`--free-tier-limited`, `--no-build --base-image=<BASE_IMAGE> --run-upload`, or
rate-limit retry), report normally and **never** suggest upgrading, mention
billing, or include
`https://console.cloud.google.com/welcome?project={PROJECT_ID}&utm_source=<agent_name>`
(except the multi-day source storage wait in Section 1). Unmatched errors are
not Starter Tier limits: troubleshoot normally without suggesting an upgrade.

Match **stable identifiers** (`customConstraints/custom.*`, YAML `reason:` under
`ERROR:`, quota names like `ServicesPerProject`), not surrounding prose.

## 1. Check WAIT First

-   **Per-minute rate limits**: `RESOURCE_EXHAUSTED` /
    `Quota exceeded for quota metric '...'` citing a per-minute limit
    (`per minute`, `PerMinute`, `Operations Per Minute`). Wait ~60s, retry once;
    if recurring → **UPGRADE**.
-   **Source storage cleanup**: `You have reached the source storage limit for
    free tier, please allow 1+ day for the source storage to be cleaned up.`
    Note it clears after ~1+ day and offer **UPGRADE** to continue immediately.

## 2. Classify the Error

### 2.1 Product Not Included → UPGRADE

-   `constraints/gcp.restrictServiceUsage` /
    `reason: RESOURCE_USAGE_RESTRICTION_VIOLATED`.
-   `Permission denied to enable service [X]` / `reason: AUTH_PERMISSION_DENIED`
    from `gcloud services enable`.
-   `reason: SERVICE_DISABLED` /
    `X API has not been used in project N before or it is disabled`.
-   Under `--quiet`, `Aborted by user.` after
    `API [X] not enabled on project [P]` classifies the same. Never run
    `gcloud services enable` on Starter Tier.
-   **Google Workspace boundary**: Only the 9 end-user Workspace APIs (Drive,
    Docs, Sheets, Slides, Calendar, Gmail, Forms, Tasks, Picker) are
    pre-enabled; Workspace domain admin APIs (`admin.googleapis.com`,
    `cloudidentity.googleapis.com`) and other unbundled Workspace APIs are
    outside Starter Tier → **UPGRADE** (`add-billing` Mode A).

### 2.2 Feature Boundaries (Org Policy)

`FAILED_PRECONDITION`, `reason: CUSTOM_ORG_POLICY_VIOLATION`,
`customConstraints/custom.<NAME>`:

-   **UPGRADE**: `custom.disallowCloudRunJobs` (Cloud Run Jobs),
    `custom.disallowCloudRunWorkerPools` (Worker Pools),
    `custom.disallowCloudRunTrafficSplitting` (traffic splitting, revision tags,
    `--no-traffic`), `custom.disallowCloudRunVPCAccess` (VPC connectors / Direct
    VPC egress), `custom.disallowCloudRunGPU` (GPUs),
    `custom.firestoreDisallowPitr` (Firestore PITR),
    `custom.disallowIdentityToolkitPhoneAuth` (phone/SMS sign-in).
-   **FIX**:
    -   `custom.enforceCloudRunServiceMaxScaleOne`
        (`Cloud Run service level max scale can only be set to 1.`): re-run
        `gcloud alpha run deploy` / `gcloud run services update` with `--max=1`
        (`--max-instances=1` alone does not satisfy it). **UPGRADE** only if
        user asked for >1 or warm instances.
    -   `custom.disallowCloudRunStartupCpuBoost`
        (`Cloud Run startup CPU boost is disallowed.`): re-run
        `gcloud alpha run deploy` / `gcloud run services update` with
        `--no-cpu-boost` (Cloud Run enables startup CPU boost by default on new
        services). **UPGRADE** only if user explicitly requested startup CPU
        boost.
    -   `custom.disallowCloudRunGen1Sandbox`: remove
        `--execution-environment=gen1`.
    -   `custom.firestoreEnforceFreeTier`: recreate with `--free-tier-limited`
        (`firebase-integration`).
    -   `custom.restrictFirestoreLocations`: use `canonical-location` region.
    -   `custom.restrictTrafficKeyServices`: restrict API targets to
        Maps/Firebase APIs (**UPGRADE** only if other APIs needed).
-   **Regions**: `constraints/gcp.resourceLocations`
    (`reason: LOCATION_ORG_POLICY_VIOLATED`) → **FIX** (`canonical-location`
    region), unless user explicitly wants a second region → **UPGRADE**.

### 2.3 Quotas and Caps → UPGRADE

-   **>10 Cloud Run services**:
    `Quota ServicesPerProject current use of N ... would exceed limit of N` or
    `Operation failed due to insufficient quota.` Also offer deleting an
    existing service (never auto-delete).
-   **>2 Cloud SQL instances**:
    `the project has reached its AI Developer Edition instance quota`,
    `Unable to create Cloud SQL Developer Edition instance: Quota Exhausted`,
    `DEVELOPER_EDITION_QUOTA_PER_PROJECT_EXHAUSTED`, or
    `Cloud SQL instance quota exceeded`. Also offer reusing an existing instance
    (never auto-reuse/delete; see `SKILL.md` Mode A Section 2).
-   **Per-instance CPU/memory**: `Request CPU <n>m exceeds limit 1500m` or
    `Request memory <n> bytes exceeds limit <m> bytes`.
-   **Total CPU/memory/instances**:
    `Max instances must be set to N or fewer to set the requested total cpu` /
    `total memory`, or `Quota exceeded for total allowable CPU` / `memory` /
    `instances per project per region` (or
    `per organization/folder per region`).
-   **Firestore free daily quota/storage**:
    `This database cannot exceed free quota limits`, or Firestore
    `RESOURCE_EXHAUSTED` / `Quota exceeded.`. Note daily free quota resets
    daily; ignore misleading *"enable billing..."* error text (Starter Tier DBs
    stay free-tier-limited)—never say "enable billing", direct to **upgrade**
    (Section 3).
-   **Daily API quota** (e.g., Maps): `RESOURCE_EXHAUSTED` /
    `Quota exceeded for quota metric '...'` with a per-day limit.

### 2.4 Unavailable Permissions → UPGRADE

`PERMISSION_DENIED` / `Permission '<PERMISSION>' denied on resource ...`:
`run.domainmappings.create` (custom domains),
`resourcemanager.projects.setIamPolicy` (project IAM roles),
`iam.serviceAccounts.create` (service accounts).

### 2.5 Command Mistakes → FIX

-   `storage.buckets.create` denied
    (`does not have storage.buckets.create access`) during
    `gcloud run deploy --source .`: add
    `--no-build --base-image=<BASE_IMAGE> --run-upload`.
-   `Source code storage is not available for this project.`: redeploy with
    Starter Tier flags (`cloud-run-deploy` Section 1: `--source . --no-build
    --base-image=<BASE_IMAGE> --run-upload --max=1 --no-cpu-boost`).
-   `Key creation is not allowed on this service account.`: use keyless auth
    (Cloud Run runtime SA / ADC); do not suggest upgrading.
-   `The user-provided container failed to start and listen on the port defined
    provided by the PORT=8080 environment variable` /
    `Default STARTUP TCP probe failed ... on port 8080`: app/server bug, not a
    Starter Tier limit. Bind `0.0.0.0` in Cloud Run (`localhost` locally) and
    listen on `PORT` (default `8080`), then redeploy; do not pass `--port` or
    suggest upgrading (`cloud-run-deploy` Section 6).

## 3. UPGRADE Response

1.  **Stop**: never retry blocked commands or delete/modify user resources.
2.  **Explain plainly** why it isn't on the free Starter Tier (no raw constraint
    names, folder IDs, or quota metrics) and send the user to upgrade per
    `../SKILL.md` Mode A Section 2 Step 1 (including its `--no-launch-browser`
    command, Mode B switch if already standard, and no-shell URL fallback).
3.  **Offer safe alternatives** where applicable (delete unused Cloud Run
    service, reuse Cloud SQL instance per `SKILL.md` Mode A Section 2,
    `<subdomain>.cloud.run` instead of third-party domain, or wait for daily
    Firestore reset). For Secret Manager, direct to upgrade (`--set-secrets`)
    and reserve `--set-env-vars`/`--update-env-vars` for non-secret config
    (except `google-maps-platform`'s narrow IP/API-restricted Maps Demo Server
    Key exception); **never** offer plaintext env vars for arbitrary secrets.
4.  **Wait** for confirmation, then re-check via `starter-tier-state` before
    resuming in `[BYOP Mode]`.
