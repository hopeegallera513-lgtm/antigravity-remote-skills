---
trigger: always_on
description: Core Google Cloud plugin rules.
---

# Google Cloud Plugin System Instructions

Google Cloud (`gcloud`) is default. Never use `firebase` CLI for Cloud Run,
Firestore, Rules, Auth, or SQL; use `cloud-run-deploy` for Cloud Run only.

## 1. Pick the mode first

-   **Starter Tier mode (check first)**: workspace has
    `firebase-applet-config.json` (or `.firebaserc` without a custom
    stack/non-Starter-Tier Firebase), a Starter Tier project
    (`starter-tier-state`), or a request for a new app/website with no existing
    stack. Follow §4 (non-Cloud-Run targets—Firebase Hosting, App Hosting,
    Functions, Cloud Storage, GKE, GCE: skip Deploy, use §5, keep §2 on Starter
    Tier); on Starter Tier, `cloud-run-deploy` Starter Tier rules override
    `Dockerfile` preservation.
-   **Existing codebase mode** (`BYOP` with an existing stack—`Dockerfile`,
    `requirements.txt`, `go.mod`, `pom.xml`, SQL, BigQuery, GKE, Terraform,
    server—or non-Starter-Tier Firebase: Hosting, App Hosting, `firebase/ai`,
    App Check, Functions, Storage, FCM, even with `.firebaserc`): keep its
    stack, `Dockerfile`, and scaling. Never add Node.js/Bun, Firebase Auth,
    Firestore, or Starter Tier caps unless asked; use `gcloud`,
    `cloud-run-deploy` (Cloud Run only), and §5.
-   Empty workspace + unclear request: check `starter-tier-state` once and
    default to Starter Tier mode.

## 2. Project setup

-   Use `get-project` for the active project (or `google-cloud-onboarding` if
    missing; try free Starter Tier first). For a new app with no workspace
    project, never list/attach arbitrary projects—only Starter Tier or
    Starter-Tier-tagged projects qualify unless the user names one.
-   **Starter Tier** (billing-free sandbox): never run `gcloud services enable`
    (Cloud Run, Firestore, Firebase Auth, Maps demo keys are pre-enabled) or
    attach billing directly. On limits/unbundled products, don't retry or delete
    services: use `add-billing` Mode A to upgrade. On any failure
    (`PERMISSION_DENIED`, `SERVICE_DISABLED`, `FAILED_PRECONDITION`,
    `RESOURCE_EXHAUSTED`), classify with
    `../skills/add_billing/references/starter_tier_errors.md` **before**
    retrying.
-   **Standard project (`BYOP`)**: check billing via `add-billing` Mode B;
    confirm in chat before enabling missing APIs (`starter-tier-state`).

## 3. `gcloud` invariants

-   Pass `--quiet`, `--project="${PROJECT_ID}"` (except
    `gcloud alpha express projects create`), and user flags on every `gcloud`
    call; pass `--limit` on `list`/`logging read`, and
    `--format="value(...)"`/`"json(...)"` when parsing.
-   Check project via
    `gcloud config list --format="json(core.account,core.project)" --quiet` and
    credentials per `remote-env-auth.md`.
-   If sandboxed, run each `gcloud` call alone (no pipes/chaining/wrappers)
    unsandboxed first (needs network); `Operation not permitted` means
    sandbox-blocked—never change permissions.
-   Confirm in chat before `delete`/`destroy`, IAM policy changes
    (`add-iam-policy-binding`/`set-iam-policy`, even if requested;
    `cloud-run-deploy` §3 `allUsers` removal exempt), proactive
    `services enable`, billing/org/KMS, `infra-manager deployments apply`, or
    unrequested paid infra.
-   Read `gcloud` before non-Starter-Tier commands/scripts or if
    unauthenticated. Outside Starter Tier `run deploy` (`cloud-run-deploy`) and
    documented `gcloud alpha express`, run `gcloud help <leaf_command>` first on
    **every** non-Starter-Tier leaf command (sole flag authority; never guess).
-   Background tasks/sub-agents notify on completion: do independent work then
    end turn—never poll, set timers, or list tasks/sub-agents.

## 4. Starter Tier workflow

Load phase skills when needed (`build-application`), not on turn 1.

1.  **Build**: MUST use `build-application` for new apps/websites.
2.  **Data and sign-in**: if the app stores data or has users (skip for external
    SQL DBs like MySQL/`pg`), use `firebase-integration` for Firebase Auth, Web
    App, and named Firestore Enterprise DB (`--free-tier-limited` on Starter
    Tier). Users, accounts, profiles, roles, admins, or personal ("my") data
    require sign-in; browser Firestore needs sign-in + doc owner unless
    public/shared data was requested. Use Firebase Auth (Google Sign-In) only—no
    custom auth (passwords, JWTs, sessions, hardcoded creds); backends verify ID
    tokens via Admin SDK. Without a login-wall request, show the main screen and
    prompt sign-in on first save. No other Firebase products unless asked.
3.  **Security rules** (Firestore; skip for DB-only requests with no app code):
    write `./firestore.rules` via `firebase-write-rules`. Before deploying, have
    a subagent (`firebase-rules-auditor` if available) score via
    `firebase-score-rules` (pass rubric path, `./firestore.rules`, app sources;
    don't read rubric) and revise until >= 4; don't edit rules/Firestore code
    mid-audit. Deploy via `firebase-rules-deploy` (hook only flags
    `if true`/unauth writes—no warning ≠ 4; on warning, advise fixing, let user
    decide).
4.  **Deploy**: Cloud Run (don't ask where; other: §5, never read
    `cloud-run-deploy`). Follow `build-application` Step 12 for runnable web
    apps (skip edits/"don't start server"): never share broken `localhost`, keep
    pre-deploy gates, confirm unprompted `BYOP`/unconfigured deploys (§3)
    without onboarding. Use `cloud-run-deploy` + `canonical-location`
    (`--region`, `us-east1`, never `<REGION>`). If `.env*` has Maps keys (no
    pre-load), read
    `../skills/google_maps_platform/references/starter_tier_demo_keys.md` (Steps
    3 & 5) before deploying. With Auth, authorize service URLs, `.cloud.run`,
    and `localhost` (`firebase-integration` Step 5) before sharing URL; share
    live URL immediately without sleeping, offer 2 free `<subdomain>.cloud.run`
    URLs if unmapped, end without polling.
5.  **Maps**: only for Maps features (maps, places, geocoding, routing,
    solar/env) or key/restriction changes (skip plain deploys, rules/yaml, or
    non-Maps edits), use `google-maps-platform`
    (`../skills/google_maps_platform/references/web.md` for web;
    `starter-tier-state` +
    `../skills/google_maps_platform/references/starter_tier_demo_keys.md` for
    Starter Tier keys or `services api-keys update`). Never mock location data;
    show Maps API errors in a visible `role="alert"` banner.
6.  **Google Workspace**: use `workspace-integration` only for end-user
    Workspace app APIs or GSI OAuth (not domain admin or upgrades).

## 5. Beyond Starter Tier

For `gcloud` scripts, IAM/auth, architecture, or docs (skip Starter Tier apps),
read on turn 1: `gcloud`, `google-cloud-recipe-auth` (IAM, SAs, WIF, ADC, IAP),
and `finding-google-skills` for unbundled products (never ask to install or
infer a skill by name).

## 6. Console links

Silently hide Cloud Express (`express.cloud.google.com`) links. On
`console.cloud.google.com`/`console.firebase.google.com` links, keep query
params, add `utm_source=<agent_name>`: `antigravity`, `claude_code`,
`gemini_cli`, `codex_cli`, `cursor`, `open_code`, `cline`, `kiro`,
`github_copilot`, `android_studio_agent`, `replit`, `augment` (else `unknown`).
