---
name: firebase-integration
description: >-
  Provisions Firebase for an app: resolves the project, registers a Firebase Web
  App and fetches its SDK config (firebase-applet-config.json), creates a named
  Firestore Enterprise database, enables Firebase Auth Google Sign-In with Cloud
  Run redirect URIs, writes firebase-blueprint.json data models, and wires the
  Firebase Web SDK with structured Firestore error handling. Use when an app
  needs persistent data, user login, accounts or per-user data, when setting up
  Firebase Web Apps, Firestore Enterprise, or Google Sign-In, or for Firebase
  SQL Connect Web App/Auth setup. Don't use for writing, auditing, or
  deploying/releasing firestore.rules (use firebase-write-rules,
  firebase-score-rules, or firebase-rules-deploy), purely transient apps with no
  persistence, or apps that explicitly require an external SQL database (e.g.
  external MySQL or PostgreSQL via `pg`, even when user login, accounts,
  profiles, or roles are requested).
---

# Firebase Integration

**Scope shortcuts:**

-   **Advisory questions or local-only files** (blueprint, rules, SDK code):
    skip Section 1; answer directly or write the file in CWD without reading
    other skills or running `gcloud`.
-   **Firestore-only provisioning** (database-only requests with no app code and
    no request for auth, blueprint, or rules): run Section 1 Steps 1, 2, and 4
    only—skipping Step 3, Step 5, Section 2 (blueprint and security rules), and
    Section 3—then stop.
-   **Firebase SQL Connect (`firebase-sql`)**: run Steps 1, 2, 3, and 5 (Step 5
    only with Firebase Auth); skip Step 4, Section 2, and Firestore code in
    Section 3, using `references/web.md` Section 5 for sign-in. Skip this skill
    for SQL-only DB design/provisioning.

## 1. Provision (before writing Firebase code)

Run in order, reusing workspace-configured resources. Do not read other skills
unless a step requires it or a command fails.

1.  **Project.** Resolve `PROJECT_ID` (and switch if named) via `get-project`.

2.  **Region.** Set `REGION` via `canonical-location` (fallback `us-east1`, or
    user-requested region on new untagged `BYOP`; on established `BYOP`, warn
    and confirm before changing or splitting an existing region; stop on
    non-`PERMISSION_DENIED` errors instead of falling back):

    ```bash
    PROJECT_ID="${PROJECT_ID:-$(gcloud config get project --quiet)}"
    TAG=$(gcloud resource-manager tags bindings list \
      --parent="//cloudresourcemanager.googleapis.com/projects/${PROJECT_ID}" \
      --effective --filter="namespacedTagValue~preferred-region" \
      --format="value(namespacedTagValue)" --quiet) \
      && REGION="${TAG##*/}" && REGION="${REGION:-us-east1}"
    ```

3.  **Web App.** Reuse `appId` from `firebase-applet-config.json` if set.
    Otherwise classify tier via `starter-tier-state` (on `BYOP`, verify billing
    via `add-billing` Mode B and confirm/enable missing core APIs; never run
    `gcloud services enable` on Starter Tier), then list/create the Web App and
    fetch config via `sdk-config` (never `get-config` or `get-sdk-config`),
    preserving any existing same-project `firestoreDatabaseId` already in
    `firebase-applet-config.json`:

    ```bash
    APP_ID=$(gcloud alpha firebase apps list --project="${PROJECT_ID}" \
      --platform=web --limit=1 --format="value(appId)" --quiet)
    if [ -z "${APP_ID}" ]; then
      APP_ID=$(gcloud alpha firebase apps create \
        --project="${PROJECT_ID}" --platform=web --display-name="<APP_NAME>" \
        --format="value(appId)" --quiet)
    fi
    SDK_CFG=$(gcloud alpha firebase apps sdk-config "${APP_ID}" --project="${PROJECT_ID}" --quiet) && \
      printf '%s' "${SDK_CFG}" | python3 -c "import json,os,sys; p='firebase-applet-config.json'; d=json.load(sys.stdin); old=json.load(open(p)) if os.path.exists(p) and os.path.getsize(p) else {}; old.get('firestoreDatabaseId') and old.get('projectId')==d.get('projectId') and d.setdefault('firestoreDatabaseId',old['firestoreDatabaseId']); json.dump(d,open(p,'w'),indent=2)"
    ```

4.  **Firestore Enterprise.** If a named `<DATABASE_ID>` is already set in
    `firebase-applet-config.json` (`firestoreDatabaseId`) with `projectId`
    matching `${PROJECT_ID}`, verify it with `gcloud firestore databases
    describe --database="<DATABASE_ID>" --project="${PROJECT_ID}" --quiet`: if
    found, reuse it instead of creating a new database; on `NOT_FOUND`, confirm
    before creating via `Otherwise` below; on `PERMISSION_DENIED` or
    `SERVICE_DISABLED`, classify tier/APIs via `starter-tier-state` first.
    Otherwise, unless verified in Step 3, verify tier/billing/APIs via
    `starter-tier-state` (on `BYOP`: `add-billing` Mode B and
    `firestore.googleapis.com`; never run `gcloud services enable` on Starter
    Tier), then create a **new** app-specific named database — do **not** run
    `gcloud firestore databases list` to reuse another app's database unless the
    user explicitly asks to share/reuse an existing one (both Starter Tier with
    `--free-tier-limited` and `BYOP` support multiple named databases per
    project; Starter Tier databases share the project's daily free-tier quota):

    ```bash
    # Add --free-tier-limited on Starter Tier ONLY (hidden flag); omit on BYOP:
    CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF gcloud firestore databases create \
      --project="${PROJECT_ID}" --database="<APP_NAME>-db" --location="${REGION}" \
      --edition=enterprise --enable-firestore-data-access --enable-realtime-updates --quiet
    ```

    Always use a named `--database` (never `(default)` -> `FAILED_PRECONDITION`)
    and `--location="${REGION}"` (Cloud Run uses `--region`). Append
    `--free-tier-limited` on Starter Tier only
    (`custom.firestoreEnforceFreeTier`, omitted from `--help`); omit on `BYOP`.
    On `ALREADY_EXISTS` (name collision), do **not** silently attach to the
    existing database or release rules to it — ask whether to create a database
    with a different ID or intentionally reuse it (noting security rules apply
    database-wide). Never retry in a loop (low quota). If
    `firebase-applet-config.json` exists, ensure `"firestoreDatabaseId"` is
    saved in it (including after re-running `sdk-config` in Step 3; skip if Step
    3 was skipped and it does not exist):

    ```bash
    python3 -c "import json; p='firebase-applet-config.json'; d=json.load(open(p)); d['firestoreDatabaseId']='<DATABASE_ID>'; json.dump(d,open(p,'w'),indent=2)"
    ```

5.  **Auth (before local run and after Cloud Run deploy).**

    Command (Google Sign-In only unless asked; use
    `--client-id`/`--client-secret` instead of
    `--display-name`/`--support-email` only with existing OAuth credentials,
    where the backend skips auto-adding `--redirect-uris`, so don't retry
    expecting `missing:` to clear):

    ```bash
    CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF gcloud alpha firebase auth providers enable \
      --project="${PROJECT_ID}" --app="${APP_ID}" --display-name="<APP_NAME>" \
      --support-email="$(gcloud config get account --quiet)" \
      --redirect-uris="${REDIRECT_URIS}" --quiet
    ```

    -   **Before local run (with Firebase Auth):** run with
        `REDIRECT_URIS="http://localhost"` (never bare `localhost` or
        `http://127.0.0.1` -> `FIELD_INVALID`).
    -   **After Cloud Run deploy or new `.cloud.run` mapping:** authorize all
        `run.googleapis.com/urls` annotation URLs (not just `status.url`), all
        mapped `<SUBDOMAIN>.cloud.run` domains (`domain-mappings list`), and
        `localhost`. Check first:

        ```bash
        SERVICE_URLS=$(gcloud run services describe <SERVICE_NAME> \
          --project="${PROJECT_ID}" --region="${REGION}" --quiet \
          --format='value(metadata.annotations."run.googleapis.com/urls")' | tr -d '[]" ')
        SERVICE_URLS="${SERVICE_URLS:-${SERVICE_URL}}"
        for D in $(gcloud alpha run domain-mappings list --project="${PROJECT_ID}" \
          --region="${REGION}" --filter="route_name=<SERVICE_NAME>" \
          --format="value(metadata.name)" --limit=50 --quiet); do
          SERVICE_URLS="${SERVICE_URLS},https://${D}"
        done
        AUTH_DOMAINS=$(gcloud alpha firebase auth domains list \
          --project="${PROJECT_ID}" --format='value(domain)' --limit=100 --quiet)
        for URL in ${SERVICE_URLS//,/ } localhost; do
          H="${URL#http://}"; H="${H#https://}"; H="${H%%/*}"; H="${H%%:*}"
          grep -qFx "${H}" <<< "${AUTH_DOMAINS}" && echo "ok: ${H}" || echo "missing: ${H}"
        done
        ```

        -   All `ok:`: **stop — don't run `providers enable`, wait, or mention
            propagation.**
        -   Any `missing:`: run `providers enable` with
            `REDIRECT_URIS="${SERVICE_URLS},http://localhost"` (never bare
            `localhost`), re-check once (retry at most once). Present the live
            URL immediately without sleeping; note up to 60s propagation (reload
            if sign-in fails right away). Re-run on any new
            `<SUBDOMAIN>.cloud.run` mapping (`--domain` or
            `domain-mappings create`).
        -   **Remote environments:** Always direct users to test Google Sign-In
            on the deployed Cloud Run URL rather than a sandboxed `localhost`
            preview iframe (even when all domains were already `ok:`).
    -   **`auth/unauthorized-domain` after deploy:** don't redeploy or switch
        providers. Check `gcloud alpha firebase auth domains list`: if missing,
        run `providers enable` with all service/custom URLs +
        `http://localhost`; if listed, advise waiting ~60s and reloading.

**On failure:** invoke `add-billing` for Starter Tier Firestore quota errors (no
retry loop or manual "enable billing" advice); classify other failures with
[`starter_tier_errors.md`](../add_billing/references/starter_tier_errors.md)
before retrying.

## 2. Data model and security rules

-   **Blueprint:** write `./firebase-blueprint.json` in CWD using only
    [`references/blueprint.md`](references/blueprint.md).
-   **Rules:** follow `firebase-write-rules`; write `./firestore.rules` with
    your file-writing tool (never shell/heredocs — corrupts `$(database)`),
    starting with `rules_version = '2';` and using regex char classes (`[.]`,
    trailing `-`) instead of `\.`/`\-`. Deploy per `firebase-rules-deploy`:

    ```bash
    gcloud alpha firebase security-rules release "cloud.firestore/<DATABASE_ID>" \
      --source=firestore.rules --project="${PROJECT_ID}" --quiet
    ```

## 3. SDK wiring and error handling

Read [`references/web.md`](references/web.md) before writing Web (JS/TS/React)
client code. Always surface JSON `FirestoreErrorInfo` (`error`, `operationType`,
`path`, `authInfo`) on `Missing or insufficient permissions`. Present generated
rules/code as prototypes to review before broad sharing; stop and inform the
user if quota is exceeded.
