# Starter Tier Maps Demo Keys

Use **only** when onboarding with `0` GCP projects, when the active project is
**Starter Tier** (`google/system:managedBy/GCP-SaaS` effective tag), or when
reusing promoted Demo Keys after upgrading (*After Project Upgrade* below).

> **STOP — Standard GCP Projects (`[BYOP Mode]`):** If the effective-tag check
> exits `0` with empty output, **STOP**: **NEVER** run or suggest
> `gcloud alpha express projects create --quiet` or
> `gcloud services api-keys create` (even if `api-keys list` is empty), and
> never run `gcloud services enable` automatically (only show `gcloud services
> enable <service>.googleapis.com --project="${PROJECT_ID}" --quiet` if asked).
> *Exception:* Upgraded Starter Tier projects reuse promoted Demo Keys (*After
> Project Upgrade* below; recover via `api-keys list` + `get-key-string`, never
> Starter Tier onboarding). Otherwise direct API-key APIs to
> [Google Cloud Console](https://console.cloud.google.com/google/maps-apis/credentials?utm_campaign=gmp_git_agentskills_v1&utm_source=<agent_name>),
> wire `.env` ([web.md](web.md) §1 & §4), and mount Cloud Run backend
> `GOOGLE_MAPS_API_KEY` via Secret Manager (`--set-secrets`, `../SKILL.md` §1).

> **Unusable Project (`PERMISSION_DENIED`):** If the effective-tag check on an
> unrequested/auto-discovered project fails with `PERMISSION_DENIED`, never
> select it or treat it as `[BYOP Mode]` — onboard/create a new project
> (`get-project` §3 / `starter-tier-state` §2) instead of listing projects.
> *(Exception: explicitly named project where `gcloud projects describe`
> succeeded → `[BYOP Mode]`.)*

## What Gets Provisioned

-   **Pre-enabled APIs:** Core Maps APIs are pre-enabled; never run
    `gcloud services enable` on Starter Tier (Step 6).
-   **Client key (`Maps Platform Demo API Client Key`):** Browser/mobile
    rendering & widget SDKs only (`maps-backend.googleapis.com` Maps JS:
    `<Map>`, `AdvancedMarkerElement`, `InfoWindow`, `Polyline`,
    `geometry.encoding.decodePath()`, `maps3d`; `maps-embed-backend`,
    `maps-android-backend`, `maps-ios-backend`, `navigationsdk`,
    `placewidgets.googleapis.com` Places UI Kit — which does **not** cover
    `PlaceAutocompleteElement`, `AutocompleteSuggestion`, `place.fetchFields()`,
    `Place.searchByText()`, or `Place.searchNearby()`). Blocks
    `places.googleapis.com`, `routes.googleapis.com`,
    `geocoding-backend.googleapis.com`, `elevation-backend.googleapis.com`,
    `addressvalidation.googleapis.com`, and all other Web Services even via JS
    wrappers or `Route.computeRoutes()`. Pre-restricted to `http://localhost`
    and `http://127.0.0.1` (all ports/paths): works locally as-is — **do not
    update** until deploy (Step 5), and **never** add port wildcards
    (`http://localhost:*/*`).
-   **Server key (`Maps Platform Demo API Server Key`):** Backend REST Web
    Services (`places`, `routes`, `geocoding-backend`, `geolocation`,
    `addressvalidation`, `static-maps-backend`, `street-view-image-backend`,
    `elevation-backend`, `timezone-backend`, `tile`, `aerialview`, `airquality`,
    `pollen`, `weather`, `roads`, `areainsights` `.googleapis.com`).
    Pre-restricted to placeholder IP **`192.0.2.1`** (**fail-closed**): fails
    with `403 API_KEY_IP_ADDRESS_BLOCKED` (`REQUEST_DENIED`) until unlocked
    (Step 2). Never ship to browser (`VITE_`, `NEXT_PUBLIC_`, `REACT_APP_`).
-   **ToS (`gmp-demo-api-key`):** Demo keys require
    [Maps Demo Project Terms](https://cloud.google.com/terms/maps-platform/demo-project-terms).
    Show exact ToS titles + full URLs from `gcloud` output and wait for explicit
    user confirmation before `--auto-accept-tos-ids=... --quiet` (never
    auto-accept unprompted; `starter-tier-state` §2).
-   **No Demo Keys / Ineligible (BYOK Fallback):** Never fabricate a key or run
    `api-keys create`. Route a Starter Tier project to `add-billing` Mode A
    first if needed, then direct to
    [Google Cloud Console](https://console.cloud.google.com/google/maps-apis/credentials?utm_campaign=gmp_git_agentskills_v1&utm_source=<agent_name>)
    per [web.md](web.md).

## Two-Key Architecture: Client Key Renders, Server Key Fetches Data

-   **Web apps (`package.json` present or created):** MUST read and follow
    [web.md](web.md) (§1–3 Client Key; §4 `server.js` proxies with
    `GOOGLE_MAPS_API_KEY` unlocked in Step 2, `X-Goog-FieldMask`, and React
    `/api/...` + polyline handoff).
-   **Verify allowed targets when unsure:** `gcloud services api-keys describe
    "${CLIENT_KEY_NAME}" --project="${PROJECT_ID}"
    --format="value(restrictions.apiTargets[].service)" --quiet`

## Demo Key Limits

-   **Quota:** Daily limits resetting every 24h (e.g., 100 "Map loads per day"
    for Maps JS; `RESOURCE_EXHAUSTED` / `OverQuotaMapError` "Maps Demo Key limit
    reached"). Prototyping only
    ([Maps Demo Project Terms](https://cloud.google.com/terms/maps-platform/demo-project-terms)).
-   **Not covered:** Route Optimization (`routeoptimization.googleapis.com`),
    Solar (`solar.googleapis.com`), Navigation Connect.
-   **Key policy & `--append` rule:** Org policy requires at least one
    allowlisted Maps/Firebase `--api-target` on every `create`/`update`. When
    **adding** IPs or referrers (Steps 2 & 5), always pass `--append` + **one**
    existing `--api-target=service=<SERVICE>` read via `describe` (never omit
    `--append`, never hand-type all targets, never add an unlisted target). To
    **remove** IPs/referrers (Cloud Run Step 3 or incident tightening below),
    omit `--append`. Always classify tier first (never guess from project ID);
    on Starter Tier lead directly with this command, including
    `--project="${PROJECT_ID}"` and `--quiet`.
-   **Upgrading:** Quota limits, uncovered APIs, or production → `add-billing`
    Mode A.

## Step-by-Step: Use the Demo Keys (Starter Tier Projects Only)

1.  **Retrieve or recover existing Demo Keys** (never create duplicates; never
    run `gcloud alpha express projects create` in `[BYOP Mode]`):

    -   **Primary (by Display Name):**

        ```bash
        gcloud services api-keys list --project="${PROJECT_ID}" \
          --filter="displayName:('Maps Platform Demo API Client Key' 'Maps Platform Demo API Server Key')" \
          --format="value(name,displayName)" --limit=20 --quiet
        VITE_GOOGLE_MAPS_API_KEY=$(gcloud services api-keys get-key-string "${CLIENT_KEY_NAME}" --format="value(keyString)" --quiet)
        GOOGLE_MAPS_API_KEY=$(gcloud services api-keys get-key-string "${SERVER_KEY_NAME}" --format="value(keyString)" --quiet)
        ```

    -   **Secondary (by API Target, if renamed/BYOK):** Filter `list` with
        `--filter="restrictions.apiTargets.service=<SERVICE>"`
        (`maps-backend.googleapis.com` for Client, `places.googleapis.com` for
        Server) plus `--project="${PROJECT_ID}"
        --format="value(name,displayName)" --limit=20 --quiet`.

2.  **Unlock fail-closed server key (`192.0.2.1` → local egress IP)**
    proactively when wiring a backend proxy ([web.md](web.md) §4). Sole
    local-dev update (leave Client Key untouched):

    -   **Option 1 (from local `403` log):** Parse `<IP>` directly from
        `Requests from this IP address (<IP>) are blocked` (local logs only —
        for Cloud Run use Step 3).
    -   **Option 2 (standalone lookup, `timeout=5`, never HTTP fetch tool):**

        ```bash
        python3 -c "import urllib.request as u; print(u.urlopen('https://api64.ipify.org', timeout=5).read().decode().strip())"
        ```

    Add **only one** IP (wait a few minutes for propagation before retrying;
    append again only if a later local 403 reports a different IP). Read one
    existing target (if empty, run `describe` without `--format` and pick one)
    and append `MY_IP`:

    ```bash
    SERVER_API_TARGET=$(gcloud services api-keys describe "${SERVER_KEY_NAME}" \
      --project="${PROJECT_ID}" --format="value(restrictions.apiTargets[0].service)" --quiet)
    test -n "${MY_IP}" && test -n "${SERVER_API_TARGET}" && \
    gcloud services api-keys update "${SERVER_KEY_NAME}" --project="${PROJECT_ID}" \
      --append --allowed-ips="${MY_IP}" --api-target=service="${SERVER_API_TARGET}" --quiet
    ```

    *(Always pass `--append`; leaving `192.0.2.1` is harmless. Never clear
    `--allowed-ips=""`, pass `0.0.0.0/0`/`::/0`, or run `api-keys create` for
    local dev.)*

3.  **Wire `.env` and Cloud Run deployments:**

    -   **`.env` & ignores:** `VITE_GOOGLE_MAPS_API_KEY` (Vite),
        `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` (Next.js),
        `REACT_APP_GOOGLE_MAPS_API_KEY` (CRA), or `GOOGLE_MAPS_CLIENT_KEY`
        (unbundled Node, [web.md](web.md) §1.1) for Client Key;
        `GOOGLE_MAPS_API_KEY` for Server Key. Exclude `.env*` in `.gitignore`
        and `.gcloudignore`.
    -   **Cloud Run env vars:** Follow `canonical-location` and
        `cloud-run-deploy`. Pass `--set-env-vars="GOOGLE_MAPS_API_KEY=..."`
        (initial) or `--update-env-vars="GOOGLE_MAPS_API_KEY=..."` (updates)
        **only on Starter Tier** (migrate to Secret Manager after upgrading).
    -   **Cloud Run Backend Server Key (Cloud Run Publishing / Cloud Run `403`
        Only):** Cloud Run egress IPs are dynamic and Starter Tier has no VPC
        connector / Cloud NAT, so local `MY_IP` fails on Cloud Run with
        `403 API_KEY_IP_ADDRESS_BLOCKED`. Inspect `restrictions` first (`gcloud
        services api-keys describe "${SERVER_KEY_NAME}"
        --project="${PROJECT_ID}" --format="json(restrictions)" --quiet`). If
        `allowedIps` is already empty, skip. Otherwise present both options in
        plain language (never cite internal org policy constraint names; for
        read-only deploy questions, show options without mutating keys):

        -   **Option 1 — Stay on Starter Tier:** Confirm in chat (unless already
            asked to clear Server Key IPs), then clear `--allowed-ips=""`
            **without `--append`** (omitting `--allowed-ips=""` leaves
            `allowedIps` unchanged), passing repeatable
            `--api-target=service=<SERVICE>` flags for **only** the Maps backend
            APIs called by the app (drop unused targets from `describe`; never
            comma-join). Keep `GOOGLE_MAPS_API_KEY` server-side; never run
            `api-keys create`.

            ```bash
            gcloud services api-keys update "${SERVER_KEY_NAME}" --project="${PROJECT_ID}" \
              --allowed-ips="" --api-target=service=places.googleapis.com \
              --api-target=service=routes.googleapis.com --quiet
            ```

            A pre-tool guard hook also prompts before clearing/wildcarding
            `--allowed-ips`. If the user declines Option 1 in chat **or** denies
            that prompt (`user denied permission to run command`), stop
            immediately and guide through Option 2 — never retry, never tell
            them to run `--allowed-ips=""` manually, never append transient
            Cloud Run IPs, pass `0.0.0.0/0`/`::/0`, run `api-keys create`, or
            move backend calls to browser code.
        -   **Option 2 — Keep IP Restrictions by Upgrading:** Upgrade via
            `add-billing` Mode A (never `gcloud billing projects link`),
            configure Direct VPC egress, Cloud Router, and Cloud NAT static IP,
            and set `--allowed-ips` to that static IP.

4.  **Never call backend-restricted APIs with the client key:** On planning or
    `ApiTargetBlockedMapError` / `403 API_KEY_SERVICE_BLOCKED` / JS `$rpc`
    `xhr error` code `6`, never widen the client key or expose the server key.
    Unlock the server key (Step 2) and proxy via `server.js` ([web.md](web.md)
    §4).

5.  **Deployment only — Hosted origin HTTP referrers (`--append` + one existing
    `--api-target`):** Run only for hosted origins (Cloud Run `*.run.app` /
    `*.cloud.run`, Firebase Hosting `https://<project-id>.web.app/*` &
    `https://<project-id>.firebaseapp.com/*`, or custom domains) — never local
    dev, never port wildcards (`http://localhost:*/*`). When asked about
    referrers on an existing project, classify tier with `gcloud
    resource-manager tags bindings list
    --parent="//cloudresourcemanager.googleapis.com/projects/${PROJECT_ID}"
    --effective --quiet` first. Read one existing target on the **client key**
    and append only actual app origins (even though `gcloud help` marks
    `--api-target` optional, Starter Tier policy
    `custom.restrictTrafficKeyServices` requires it — always lead with
    `--append` + one existing `--api-target`, preserving `localhost`,
    `127.0.0.1`, and all other API targets):

    ```bash
    CLIENT_API_TARGET=$(gcloud services api-keys describe "${CLIENT_KEY_NAME}" \
      --project="${PROJECT_ID}" --format="value(restrictions.apiTargets[0].service)" --quiet)
    test -n "${CLIENT_API_TARGET}" && \
    gcloud services api-keys update "${CLIENT_KEY_NAME}" --project="${PROJECT_ID}" \
      --append --allowed-referrers="https://*.run.app/*,https://<subdomain>.cloud.run/*,https://<custom-domain>/*" \
      --api-target=service="${CLIENT_API_TARGET}" --quiet
    ```

    `--append` only adds restrictions of the key's existing type (never add
    referrers to an IP-restricted server key or IPs to a referrer-restricted
    key; handle Cloud Run server keys via Step 3).

6.  **Do not run `gcloud services enable` on Starter Tier.** Check with `gcloud
    services list --enabled --project="${PROJECT_ID}" --limit=200 --quiet`; if
    missing, route to `add-billing` Mode A.

7.  **If no demo key exists on a Starter Tier project** (never `[BYOP Mode]`):
    Never run `api-keys create` for a missing demo key. Route to `add-billing`
    Mode A and
    [Google Cloud Console](https://console.cloud.google.com/google/maps-apis/credentials?utm_campaign=gmp_git_agentskills_v1&utm_source=<agent_name>)
    per [web.md](web.md).

## After Project Upgrade (Billing Attached)

Upgrading via `add-billing` Mode A (never `gcloud billing projects link`)
promotes **both demo keys into real keys** with identical key strings and demo
quotas lifted. Reuse both (`VITE_GOOGLE_MAPS_API_KEY` + `GOOGLE_MAPS_API_KEY`) —
do not replace, rotate, or collapse them; keep `.env` local-only. Existing
restrictions remain (`192.0.2.1` / local `MY_IP`), so Cloud Run backends still
need Direct VPC egress + Cloud NAT static IP or explicitly confirmed
`--allowed-ips=""` (no `--append`, repeatable `--api-target` for only used
backend APIs). The project is now `[BYOP Mode]`:

-   **Migrate Deployed Backend Keys to Secret Manager:** Follow
    `cloud-run-deploy` to create the secret (`--data-file=<TMP_FILE>` via
    `mktemp` in `/tmp` immediately removed with `rm -f`, or newline-free
    `--data-file=-`, with `--project="${PROJECT_ID}"`), grant
    `roles/secretmanager.secretAccessor` on the secret to the Cloud Run runtime
    SA, and update the service combining `--remove-env-vars=GOOGLE_MAPS_API_KEY`
    with `--set-secrets=GOOGLE_MAPS_API_KEY=<SECRET_NAME>:latest` (or
    `--update-secrets`, optionally `--update-env-vars` — never `--set-env-vars`
    in the same command, which causes `ConfigurationError`). Client keys stay
    public (`VITE_` or `GOOGLE_MAPS_CLIENT_KEY` via `--update-env-vars` per
    [web.md](web.md) §1.1), never Secret Manager.
-   **Additional APIs & Console:** Manage keys and enable extra APIs (Solar,
    Address Validation on Server Key; Route Optimization uses OAuth/ADC) in
    [Google Cloud Console](https://console.cloud.google.com/google/maps-apis/credentials?utm_campaign=gmp_git_agentskills_v1&utm_source=<agent_name>).

## Key Security, Rotation and Incident Mitigation

Follow `../SKILL.md` §1 (Android: `local.properties` `MAPS_API_KEY` via Secrets
Gradle Plugin; BYOP/upgraded backend keys use Secret Manager; Starter Tier
plaintext env vars are the sole exception).

-   **Leaked Server Key:** Tighten `--allowed-ips` to trusted backend egress IPs
    (`TRUSTED_IPS`) **without `--append`**, passing **every** existing
    `--api-target` from `describe`:

    ```bash
    SERVER_API_TARGET_FLAGS=()
    for SERVICE in $(gcloud services api-keys describe "${SERVER_KEY_NAME}" \
        --project="${PROJECT_ID}" \
        --format="value[delimiter=' '](restrictions.apiTargets[].service)" --quiet); do
      SERVER_API_TARGET_FLAGS+=("--api-target=service=${SERVICE}")
    done
    test -n "${TRUSTED_IPS}" && test "${#SERVER_API_TARGET_FLAGS[@]}" -gt 0 && \
    gcloud services api-keys update "${SERVER_KEY_NAME}" --project="${PROJECT_ID}" \
      --allowed-ips="${TRUSTED_IPS}" "${SERVER_API_TARGET_FLAGS[@]}" --quiet
    ```

    Verify `restrictions.apiTargets` with `describe`, create a restricted
    replacement (below on Starter Tier), update Secret Manager (BYOP/upgraded)
    or env var (Starter Tier), redeploy, and delete the old key at zero traffic
    in
    [Metrics Explorer](https://console.cloud.google.com/monitoring/metrics-explorer?utm_source=<agent_name>).
-   **Abused Client Key:** **Never rotate before restricting.** Tighten HTTP
    referrer,
    [Android Package Name + SHA-1](https://docs.cloud.google.com/api-keys/docs/add-restrictions-api-keys#adding_android_restrictions),
    or iOS Bundle ID (omit `--append` + pass all existing targets to remove
    entries), split multi-platform keys, enable Firebase App Check, **then**
    create a restricted replacement, redeploy, and delete the old key at zero
    traffic.
-   **Rotating a Compromised Demo Key (Starter Tier):** Sole allowed
    `api-keys create` on Starter Tier. Pass all existing targets from
    `describe`, tightened restrictions, and the **exact** compromised display
    name (preserves the standard Demo Key display name):

    ```bash
    test -n "${TRUSTED_IPS}" && test "${#SERVER_API_TARGET_FLAGS[@]}" -gt 0 && \
    gcloud services api-keys create --project="${PROJECT_ID}" \
      --display-name="Maps Platform Demo API Server Key" \
      --allowed-ips="${TRUSTED_IPS}" "${SERVER_API_TARGET_FLAGS[@]}" --quiet
    ```

    Pick the replacement by `name` via `api-keys list --sort-by=~createTime
    --format="value(name,createTime)" --project="${PROJECT_ID}" --limit=20
    --quiet` (first row), then read its secret with `get-key-string` (Step 1).
