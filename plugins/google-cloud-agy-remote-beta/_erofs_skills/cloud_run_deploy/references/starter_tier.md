# Starter Tier Cloud Run Deployment Guide

Rules and boundaries for Cloud Run on **free Starter Tier** projects (determined
via `starter-tier-state` / `get-project`).

## 1. Starter Tier Sandbox Architecture

Governed by Starter Tier IAM roles and free-tier quotas:

1.  **Pre-Enabled APIs**: `run.googleapis.com` is pre-enabled. **Never** run
    `gcloud services enable` (`serviceusage.services.enable` is denied).
2.  **Prebuilt Source & Direct Upload**: Bare `gcloud run deploy --source .`
    triggers Cloud Build, and omitting `--run-upload` stages to a GCS bucket
    (`403 Forbidden`: `storage.buckets.create` denied). Always use
    `gcloud alpha run deploy` with
    `--source . --no-build --base-image=<BASE_IMAGE> --run-upload`.
3.  **Fixed Quotas**: Max **10 Cloud Run services**, single canonical region
    (`canonical-location`), `--max=1`, `--no-cpu-boost`, `min-instances=0`,
    fixed CPU/RAM, no external container registries, `gcloud builds submit`, or
    server-side `Dockerfile` builds (`rm -f Dockerfile` if unused/broken).
    Exceeding any limit requires upgrading via `add-billing` Mode A.
4.  **Service-Level Max Scale (`--max=1`)**: Required on every create/update.
    Omitting it fails with `Operation denied by org policy:
    ["customConstraints/custom.enforceCloudRunServiceMaxScaleOne": "Cloud Run
    service level max scale can only be set to 1."]`. `--max-instances=1` sets
    only the revision-level limit and does **not** satisfy this policy.
5.  **No Startup CPU Boost (`--no-cpu-boost`)**: Required on every Starter Tier
    create/update. Cloud Run enables startup CPU boost by default on new
    services; omitting `--no-cpu-boost` fails with `Operation denied by org
    policy: ["customConstraints/custom.disallowCloudRunStartupCpuBoost": "Cloud
    Run startup CPU boost is disallowed."]`. Passing `--no-cpu-boost` is a
    **FIX**, not an upgrade (unless the user explicitly requires startup CPU
    boost).

## 2. Deployment Flow

1.  Resolve the single canonical region (`canonical-location`; never deploy to a
    second region) and reuse the existing service name on redeploys to avoid
    consuming the 10-service cap.
2.  Deploy using `../SKILL.md` §1 with `--max=1 --no-cpu-boost` appended:

    ```bash
    CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF gcloud alpha run deploy "${SERVICE_NAME}" \
      --project="${PROJECT_ID}" --source . --no-build --base-image=<BASE_IMAGE> \
      --run-upload --region="${REGION}" --allow-unauthenticated --max=1 \
      --no-cpu-boost --labels=managed-by=antigravity --quiet
    ```

3.  Verify health, authorize Firebase Auth domains if used, report the live
    `.run.app` URL, and offer 2 free `<subdomain>.cloud.run` URLs per
    `../SKILL.md` §2.

## 3. Supported vs. Requires Upgrade (`add-billing` Mode A)

On any Starter Tier failure, classify with
[`../../add_billing/references/starter_tier_errors.md`](../../add_billing/references/starter_tier_errors.md)
before retrying or suggesting an upgrade.

### Supported on Starter Tier

-   **Deploy / redeploy local source** (up to 10 services in canonical region,
    `--max=1 --no-cpu-boost`). Reuse existing service name unless a new service
    is explicitly requested.
-   **Non-scaling config updates**: `gcloud run services update` for
    `--update-env-vars` (non-secret), `--timeout`, `--concurrency`, or
    public/private IAM bindings without rebuilding source.
-   **List services & custom domains**: Run both `gcloud run services list` and
    `gcloud alpha run domain-mappings list` (`../SKILL.md` §2) and display
    mapped domains alongside `.run.app` URLs.
-   **Delete service**: Confirm first, check `domain-mappings list`, delete both
    service and attached mapping (`../SKILL.md` §2; `--domain=<DOMAIN>` flag is
    mandatory, never positional), and inform the user the domain is deleted and
    immediately available to others.
-   **Map `<subdomain>.cloud.run` custom URLs**: Follow `../SKILL.md` §5 (keep
    `--max=1 --no-cpu-boost` when passing `--domain` at deploy).

### Requires Project Upgrade (`add-billing` Mode A)

-   **Third-party custom domain (e.g., `example.com`)**: Do not run
    `domain-mappings create` or pass `--domain` for it. Explain it is
    unavailable on Starter Tier, delegate to `add-billing` Mode A
    (`https://console.cloud.google.com/welcome?project={PROJECT_ID}&utm_source=<agent_name>`),
    and offer a free `<subdomain>.cloud.run` URL (`../SKILL.md` §5) as an
    alternative.
-   **Scaling (`--max-instances > 1`, `--min-instances > 0`), CPU/RAM increases,
    more than 10 services, custom `Dockerfile`/container images, or Secret
    Manager**: Explain the Starter Tier boundary without running blocked
    mutations or auto-deleting user resources; delegate to `add-billing` Mode A
    (or ask before deleting an existing service for the 10-service cap). Use
    `--set-env-vars`/`--update-env-vars` strictly for non-secret config (only
    narrow exception: pre-provisioned, IP- and API-restricted Maps Demo Server
    Key per `google-maps-platform`); never offer plaintext env vars as a Secret
    Manager fallback.
