---
name: cloud-run-deploy
description: >-
  Deploys applications to Google Cloud Run in Starter Tier and Customer-Owned Projects (BYOP), lists or deletes services, updates env vars, secrets, IAM, and scaling, maps free .cloud.run custom domains, and verifies status. Use when deploying containerized or local source apps to Cloud Run, listing deployed services and custom domains, deleting a Cloud Run service, mapping or managing a .cloud.run domain, handling Starter Tier Cloud Run deployments or upgrade limits, viewing logs, or getting live service URLs. Don't use for local-only scaffolding or dev servers without deployment (use build-application), Firestore rules deployment (use firebase-rules-deploy), or deploying or provisioning Firebase Hosting, Firebase App Hosting, Cloud Functions, Cloud Storage, GKE, or Compute Engine VMs (even in Starter Tier workspaces; use gcloud, finding-google-skills, or add-billing on Starter Tier).
---

# Cloud Run Deployment Skill

Deploys and manages Google Cloud Run services across **Bring Your Own Project
(`BYOP`)** and **Starter Tier** directly from local source (no `Dockerfile`
needed).

## 0. Project Mode: Starter Tier vs. `BYOP`

Check mode via `starter-tier-state` / `get-project` before deploying (never
inspect `~/.config/gcloud`); only exit-0 output without
`google/system:managedBy/GCP-SaaS` means `BYOP`. If
`gcloud resource-manager tags bindings list` returns `PERMISSION_DENIED` on an
unrequested or auto-discovered project, **never** select it or treat it as
`BYOP`: stop before `canonical-location`, packaging, or `deploy`, and route to
`get-project` §3 / `starter-tier-state` §2 without listing projects (exception:
user explicitly named the project ID and `gcloud projects describe` succeeded
per `get-project` §1 -> `BYOP` per `canonical-location`). On any other error
(`UNAUTHENTICATED`, `UNAVAILABLE`, `500`, `DEADLINE_EXCEEDED`), stop and surface
the error before `canonical-location`, packaging, or `deploy`.

-   **Starter Tier**: `--max=1`, `--no-cpu-boost`, max 10 services, canonical
    region only. Never run `gcloud services enable`, `gcloud builds submit`, or
    server-side `Dockerfile` builds (`rm -f Dockerfile` if unused/broken).
    Scaling >1, CPU/RAM increases, Secret Manager, or 3rd-party domains require
    upgrading via `add-billing`. Only when Starter Tier limits, quotas, or
    upgrades apply (skip otherwise), read
    [`references/starter_tier.md`](references/starter_tier.md).
-   **`BYOP` (Paid / Standard GCP)**: Standard scaling, custom domains, and
    Secret Manager (`--set-secrets` / `--update-secrets`; never plaintext
    `--set-env-vars` / `--update-env-vars`). Never pre-check or pre-enable APIs
    before deploying (handle `SERVICE_DISABLED` reactively per §6). In existing
    `BYOP` repos with a working `Dockerfile`, preserve it and its scaling (omit
    `--max=1` / `--max-instances=1` unless requested) and deploy with standard
    `gcloud run deploy` when container builds are intended.

Both modes support free `<subdomain>.cloud.run` custom URLs (**§5**).

## 1. Deploy to Google Cloud Run

### Service Naming & Redeployment Pre-Check

Inspect `./` (or the specified `<SUBDIR>` directly—never run `find`, `os.walk`,
or wildcard `ls */*` across parent directories) and check `.gcloudignore`:

```bash
cat .gcloudignore 2>/dev/null || echo "(missing)"
```

**Region resolution**: On **Starter Tier**, always use the canonical `<REGION>`
(session-cached or `canonical-location`); never override it—inform the user if
another region was requested. On **`BYOP`**, reuse the existing service's region
when redeploying unless another region is requested, else session-resolved or
`canonical-location` (passing requested and existing/session regions). Then:

1.  **First deploy**: Unless clarifying private access (§3 step 1), deploy
    directly using the requested or generated service name without
    `gcloud run services list`.
2.  **Redeploy** (no conflict): If `<SERVICE_NAME>` and `<REGION>` are not
    already known in this session, run `gcloud run services list
    --project="${PROJECT_ID}" --format="table(metadata.name,region,status.url)"
    --limit=20 --quiet` to find the existing service, then deploy directly using
    that `<SERVICE_NAME>` and `<REGION>`.
3.  **Conflicting name or `BYOP` region**: If this app is already deployed (in
    session context or via `gcloud run services list`) and the user requests
    `<NEW_NAME>` (or a different `BYOP` region), do **NOT** deploy. Warn: *"This
    application is already deployed under the name '<SERVICE_NAME>' in region
    '<REGION>'."* Ask which to use and wait for confirmation.

### Deployment Command & Mandatory Flags

ALL source deploys without a custom `Dockerfile`—executed or shown (including
private, backend, or authenticated)—**MUST** use `gcloud alpha run deploy` with
every core flag below (never bare/generic deploy commands):

```bash
CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF gcloud alpha run deploy <SERVICE_NAME> \
  --project=$(gcloud config get project --quiet) \
  --source . --no-build --base-image=<BASE_IMAGE> --run-upload \
  --region=<REGION> --allow-unauthenticated \
  --labels=managed-by=antigravity --quiet
```

-   **Tier / `Dockerfile` variants**: Append `--max=1 --no-cpu-boost` on
    **Starter Tier** (`--max-instances=1` fails; omit both on `BYOP` unless
    requested). In existing `BYOP` repos with an intentional `Dockerfile` or
    non-Node/Python container build, omit `--no-build` and `--base-image`,
    keeping `--source . --run-upload --labels=managed-by=antigravity`.
-   **Core flag rules**: Case-sensitive `CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF`
    (no spinners); never pass `--local-build` or install `universal-maker` /
    `google-cloud-cli-universal-maker`; `--run-upload` avoids GCS buckets;
    private apps -> §3.

**Optional Flags**:

-   `--port=<PORT>` (default `8080`): only if requested; never mask a hardcoded
    port (listen on `$PORT`).
-   `--set-env-vars KEY1=VAL1,KEY2=VAL2`: **non-secret** runtime vars only (sole
    Starter Tier exception: IP-/API-restricted Maps Demo Server Key per
    `google-maps-platform`). `--set-build-env-vars` has no effect with
    `--no-build`; set `NEXT_PUBLIC_*` / `VITE_*` locally before `npm run build`.
-   `--set-secrets=ENV_VAR=SECRET_NAME:latest` / `--update-secrets`: **mandatory
    for backend secrets on `BYOP` / upgraded projects** (disabled on Starter
    Tier -> `add-billing` Mode A; `--update-secrets` preserves existing mounted
    secrets while `--set-secrets` replaces all). Only when creating/versioning
    secrets, adding/rotating alongside existing secrets, granting
    `secretAccessor` IAM, or migrating an env var to a secret (skip otherwise),
    read [`references/secrets.md`](references/secrets.md).
-   `--cpu=<CPU>` / `--memory=<MEM>`: `BYOP` only.
-   `--domain=<SUBDOMAIN>.cloud.run`: map free `.cloud.run` domain at deploy
    (§5; always state the 8-10s propagation note with the concrete URL).

### Resolving `<BASE_IMAGE>`

Inspect manifests (`package.json`, `.nvmrc`, `pyproject.toml`,
`requirements.txt`, `.python-version`, `go.mod`, `Procfile`; never modify
`.py`/`.js`/`.go` source before initial deploy) and pick an active GA
`Runtime ID` from
[Cloud Run runtime base images](https://docs.cloud.google.com/run/docs/configuring/services/runtime-base-images):

-   **Node.js**: `nodejs24` or `nodejs22` (even LTS `>= 22` only; never odd
    `nodejs21`/`nodejs23`/`nodejs25` or decommissioned `nodejs18`/`nodejs20`).
-   **Python**: `python314` or `python313`, matching `python3 --version` and
    `./vendor` ABI (or target `python314` via
    `pip --python-version 3.14 --only-binary=:all:` without editing
    `.python-version`).
-   **Go**: `go126` or `osonly24` (also for older `go.mod`).

### Local Pre-Packaging and `.gcloudignore`

`--no-build` runs the uploaded workspace directly on Linux `x86_64` without
Cloud Build. Only for Python/Go vendoring, custom `Procfile`/`--command`, or
archive/startup issues (skip for standard Node.js deploys), read
[`references/no_build_packaging.md`](references/no_build_packaging.md). Complete
preconditions:

-   **Node.js (`package.json`)**: Run `npm install` (or `bun install`) and any
    `build` script (`npm run build`); halt if install fails or `node_modules/`
    is missing/empty when deps exist. After building, if `devDependencies` exist
    and none are used by `scripts.start`, `Procfile`, or `--command`, run
    `npm prune --omit=dev` (for `npm` installs; keep runtime and start packages
    in `dependencies`). Invoke local binaries via `./node_modules/.bin/` or
    `npm start` in `Procfile` / `--command`.
-   **Python (`requirements.txt` / `pyproject.toml`)**: Vendor into `./vendor`
    (`pip install --target ./vendor -r requirements.txt --quiet` or
    `pip install --target ./vendor . --quiet`); halt if `pip` fails or
    `./vendor` is missing/empty when deps exist. With `Procfile` / `--command`,
    pass `--update-env-vars PYTHONPATH=./vendor:.` (never alongside
    `--set-env-vars`) and invoke CLIs via `python3 -m <pkg>`.
-   **Go (`go.mod`)**: Build
    `CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -o server .` and set
    `Procfile` (`web: ./server`) or `--command="./server"` when helper scripts
    exist or using `osonly24`.
-   **`.gcloudignore` (250 MiB limit)**: Always create or update `.gcloudignore`
    so it keeps runtime artifacts (`node_modules/`, `.next/`, `dist/`, `build/`,
    `out/`, `vendor/`, `_vendor/`, `server`) unignored and excludes `.git/`,
    `.env*`, `.venv/`, `venv/`, `__pycache__/`, `*.pyc`, `.next/cache/`,
    `node_modules/.cache/`, `.cache/`, `.turbo/`, `coverage/`, `*.map`,
    `*.d.ts`, and `*.tsbuildinfo`.

## 2. Verification, Lifecycle & Management

Pass `--project=<PROJECT_ID>` (or
`--project=$(gcloud config get project --quiet)`), `--region=<REGION>`, and
`--quiet` on every regional `gcloud [alpha] run` command (executed or shown)
across §§2–5 (omit `--region` only on global commands or cross-region
`services list`).

-   **Get Live URL & Health Verification**: Confirm `Ready` has `status: 'True'`
    instead of HTTP probing (`deploy` exits non-zero on failure); on
    `Ready: False`, check condition `message` and logs (§6):

    ```bash
    SERVICE_URL=$(gcloud run services describe <SERVICE_NAME> --project=$(gcloud config get project --quiet) --region=<REGION> --format="value(status.url)" --quiet)
    gcloud run services describe <SERVICE_NAME> --project=$(gcloud config get project --quiet) --region=<REGION> --format="yaml(status.conditions)" --quiet
    ```

-   **Stop Running Local Server**: Once live, stop local dev servers (terminate
    background tasks and `lsof -ti :<PORT> | xargs kill -9 2>/dev/null || true`)
    unless asked to keep running.

-   **Firebase Auth Authorized Domain**: Only Firebase Auth apps using **Google
    Sign-In** (default client) use `gcloud alpha firebase auth domains list` and
    `references/firebase_auth_domains.md`:

    -   **Email/Password-only or Anonymous-only**: Do **not** run
        `gcloud alpha firebase auth providers enable` without explicit
        confirmation (it enables Google Sign-In); if redirect or email-link
        domains are needed, direct the user to add them in the Firebase Console.
    -   **Custom OAuth (`--client-id`)**: Do **not** run `providers enable`;
        direct the user to add the deployed domain in the Firebase Console.
    -   **Google Sign-In (default client)**: Ensure all deployed URLs and
        attached `<subdomain>.cloud.run` domains appear in
        `gcloud alpha firebase auth domains list` (`firebase-integration`
        Step 5) before presenting the URL; skip `providers enable` if already
        listed, else read
        [`references/firebase_auth_domains.md`](references/firebase_auth_domains.md)
        for `providers enable` and the 1-minute propagation notice. In remote
        environments, always direct users to test Google Sign-In on the deployed
        Cloud Run URL rather than a sandboxed `localhost` preview iframe (even
        when redirect domains were already authorized).

-   **Report Live URL & Offer Free `.cloud.run` Custom URLs**: Once live (and
    Auth authorized):

    1.  Report the live default `.run.app` URL (`${SERVICE_URL}`).
    2.  Unless a `.cloud.run` URL is already mapped, recommend **2 free
        `<subdomain>.cloud.run` URLs** derived from the app/service name (§5
        rules) and ask whether to pick one, suggest their own, or keep the
        default `.run.app` URL (`${SERVICE_URL}` **always stays active**).
    3.  Never create a mapping, pass `--domain`, or run `--dry-run` without
        explicit user choice. End turn immediately without querying logs,
        conditions, or tasks on a healthy service.

-   **List Services (Include Custom Domains)**: Run both commands, match
    `SERVICE` (`spec.routeName`), and display attached `.cloud.run` URLs:

    ```bash
    gcloud run services list --project=$(gcloud config get project --quiet) --region=<REGION> --limit=20 --quiet
    gcloud alpha run domain-mappings list --project=$(gcloud config get project --quiet) --region=<REGION> --limit=20 --quiet
    ```

-   **Delete Service**: Confirm first. Check `domain-mappings list`, delete
    **both** service and mappings (mandatory `--domain=<DOMAIN>`; positional
    args fail with `unrecognized arguments`), and note the domain is immediately
    released to the public pool:

    ```bash
    gcloud run services delete <SERVICE_NAME> --project=$(gcloud config get project --quiet) --region=<REGION> --quiet
    gcloud alpha run domain-mappings delete --domain=<DOMAIN> --project=$(gcloud config get project --quiet) --region=<REGION> --quiet
    ```

## 3. Private Deployments & Organization Policy Fallback

Applies when the user requests private, internal/backend, or authenticated
access, OR public access fails due to Organization Policy
(`constraints/iam.allowedPolicyMemberDomains`, `Domain restricted sharing`):

1.  **Clarify Private App Requests**: If the user requests a private web app
    without specifying the access method (a service name alone does not count),
    **ask immediately before packaging, config edits, service listing, or
    deploying** and wait: IAM-restricted access (Cloud Run Invoker role) vs.
    in-app sign-in with Firebase Auth (`firebase-integration`, then
    `--allow-unauthenticated`).
2.  **Deploy / Update as Private**: Use the §1 `gcloud alpha run deploy` command
    with **all mandatory flags** (`--source . --no-build
    --base-image=<BASE_IMAGE> --run-upload --labels=managed-by=antigravity`,
    plus `--max=1 --no-cpu-boost` on Starter Tier) replacing
    `--allow-unauthenticated` with `--no-allow-unauthenticated`. For an existing
    service:

    ```bash
    gcloud run services remove-iam-policy-binding <SERVICE_NAME> --project=$(gcloud config get project --quiet) --region=<REGION> --member="allUsers" --role="roles/run.invoker" --quiet
    ```

3.  **Notify User**: State the service is private and requires authentication
    (and note Organization Policy if triggered).

## 4. Scaling & Resource Updates (`BYOP` Only)

When asked to adjust scaling, memory/CPU, fix OOM crashes, handle traffic
spikes, or reduce cold starts on an existing service (or asked how), **directly
execute** `gcloud run services update` (do not only give text instructions or
ask for confirmation; never pass `--source .`, `--no-build`, `--base-image`,
`--run-upload`, or `--image`, or suggest redeploying from source). On **Starter
Tier** (`--max=1`, `min-instances=0`), do NOT run `services update` for
scaling/RAM/CPU—guide upgrade via `add-billing`.

-   **OOM**: `--memory=<SIZE>` (`2Gi` / `1Gi`).
-   **Traffic spikes / 504s**: `--max-instances=<N>` / `--concurrency=<N>`.
-   **Cold starts**: `--min-instances=<N>` (`1`).

```bash
gcloud run services update <SERVICE_NAME> --project=$(gcloud config get project --quiet) --region=<REGION> --memory=2Gi --quiet
```

## 5. Custom URLs (`<subdomain>.cloud.run`)

Free on Starter Tier and `BYOP` (3rd-party domains are NOT supported on Starter
Tier -> `add-billing`).

-   **Map at Deploy**: Pass `--domain=<SUBDOMAIN>.cloud.run` on
    `gcloud alpha run deploy`; if mapping fails (taken/quota), report the live
    `.run.app` URL and offer an alternative via **Map on Existing Service**.
-   **Map on Existing Service**: Run directly without redeploying or inspecting
    source:

    ```bash
    gcloud alpha run domain-mappings create --service=<SERVICE_NAME> --domain=<SUBDOMAIN>.cloud.run --project=$(gcloud config get project --quiet) --region=<REGION> --quiet
    ```

-   **Delete Mapping**: Confirm first; mandatory `--domain=` (never positional):

    ```bash
    gcloud alpha run domain-mappings delete --domain=<SUBDOMAIN>.cloud.run --project=$(gcloud config get project --quiet) --region=<REGION> --quiet
    ```

-   **Propagation**: Whenever mapping a custom URL or showing a deploy/mapping
    command, explicitly tell the user `https://<SUBDOMAIN>.cloud.run` (always
    substitute the concrete subdomain) takes **8-10 seconds** to propagate. You
    may poll it before dependent actions (e.g., Firebase Auth domains).

-   **Subdomain Rules & Dry-Run**: 6–63 chars
    (`^[a-z0-9][a-z0-9-]{4,61}[a-z0-9]$`), lowercase alphanumeric/hyphens; no
    reserved terms (`google`, `gcp`, `cloud`, `admin`, `api`, `auth`, `prod`,
    `www`, GCP regions). Never use `--force-override`; if taken, state it is
    taken globally and suggest a distinct subdomain. Dry-run pre-check: pass
    `--dry-run` to `domain-mappings create` (`NOT_FOUND` for `ROUTE` means valid
    and available). Only for moving a mapping, domain-mapping errors, or
    `--dry-run` response details (skip otherwise), read
    [`references/domain_mappings.md`](references/domain_mappings.md).

## 6. Troubleshooting & Error Handling

-   **Repeated Errors (Max 2 Retries / 3 Total Attempts)**: Cap retries for the
    same error (transient or not) at 2 (3 total attempts max, even if asked to
    keep retrying); after the 3rd failure, stop, report the error, and recommend
    contacting support.
-   **Revision Logs (Troubleshooting / Explicit Requests Only)**: Never read
    logs on healthy HTTP 200 services. Only when complex log filters are needed
    (skip otherwise), read
    [`references/logging_queries.md`](references/logging_queries.md):

    ```bash
    gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=<SERVICE_NAME>" --project=$(gcloud config get project --quiet) --limit=20 --quiet
    ```

-   **Error Playbooks**: Only after a deploy or startup command fails (never
    pre-read before deploying), read
    [`references/troubleshooting.md`](references/troubleshooting.md) for port
    mismatch, missing modules, missing billing, `SERVICE_DISABLED`, Starter Tier
    errors
    ([`../add_billing/references/starter_tier_errors.md`](../add_billing/references/starter_tier_errors.md)),
    source upload failures, and invalid `--base-image`.
