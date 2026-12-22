---
name: starter-tier-state
description: >-
  Classifies a Google Cloud project as Starter Tier or a standard GCP project
  (customer-created, or an upgraded Starter Tier project) by its effective
  system tag, states the service-enablement and billing rules for each, and
  checks Starter Tier eligibility / onboards a new Starter Tier project with
  gcloud alpha express. Use when checking a project's tier, deciding whether
  gcloud services enable is allowed or the request must go to the upgrade or
  billing flow, or onboarding a user when no project exists. Don't use for
  upgrading a Starter Tier project or attaching a billing account (use the
  add-billing skill), setting preferred region tags (use the
  canonical-location skill), deploying to Cloud Run (use the
  cloud-run-deploy skill), or authoring, scoring, or deploying Firestore
  security rules.
---

# Starter Tier State

## 1. Classify the project

Only test: the effective `google/system:managedBy/GCP-SaaS` tag (never inspect
IAM policies):

```bash
PROJECT_ID=$(gcloud config get project --quiet)
gcloud resource-manager tags bindings list \
  --parent="//cloudresourcemanager.googleapis.com/projects/${PROJECT_ID}" \
  --effective \
  --filter="namespacedTagValue=google/system:managedBy/GCP-SaaS" \
  --format="value(namespacedTagValue)" \
  --quiet
```

-   **Starter Tier**: Non-empty output (`google/system:managedBy/GCP-SaaS`).
-   **Standard GCP project (`[BYOP Mode]`)**: Exit `0`, empty output. Upgraded
    Starter Tier projects drop this tag and act as standard projects; reuse
    existing resources (Cloud Run, Firestore, API keys). *(Tier check only; use
    `canonical-location` for `preferred-region`.)*
-   **`PERMISSION_DENIED` (unusable)**: Never select or treat as `[BYOP Mode]` /
    Standard. Onboard/create a new project (Section 2 / `get-project` Section 3)
    instead of listing existing projects, unless the user explicitly names
    another accessible project ID (verify tag access first).
-   **Other errors (`UNAUTHENTICATED`, `UNAVAILABLE`, `500`,
    `DEADLINE_EXCEEDED`)**: Stop and surface the error without classifying or
    selecting.

### Starter Tier rules

-   **Pre-enabled bundle**: Cloud Run, Firebase, Firestore, Firebase Rules,
    Identity Toolkit (Auth), Cloud SQL, Logging/Monitoring, Maps Demo Keys
    (`google-maps-platform`), and the 9 end-user Google Workspace APIs (Drive,
    Docs, Sheets, Slides, Calendar, Gmail, Forms, Tasks, Picker). Workspace
    domain admin APIs (`admin.googleapis.com`, `cloudidentity.googleapis.com`)
    are unbundled — upgrade via `add-billing` Mode A without running
    `gcloud services enable`.
-   **Never** run `gcloud services enable` (`PERMISSION_DENIED`), create API
    keys (reuse `gcloud services api-keys list`), or run
    `gcloud billing projects link` — upgrade via `add-billing` Mode A (go
    straight to Mode A if asked to add billing).
-   **Operations without an owning-skill upfront rule** (non-bundle APIs like
    Vertex AI, BigQuery, Pub/Sub, or Cloud Storage, and reactive quotas like >10
    Cloud Run services when existing services aren't already known or >2 Cloud
    SQL instances): run the requested command once rather than refusing up
    front; pass failures to `add-billing` Mode A.
-   **Operations with an owning-skill upfront rule** (such as
    `cloud-run-deploy`, `workspace-integration`, or `google-maps-platform`):
    follow the owning skill's upfront rule instead of running the blocked
    command (route to `add-billing` Mode A as directed).

### Standard project rules

-   Billing checks/attachment → `add-billing` Mode B (also on billing
    `FAILED_PRECONDITION`).
-   After verifying billing, list enabled APIs (`--limit=500`, no `--filter` —
    truncates before filtering) and match locally:

    ```bash
    gcloud services list --enabled --project="${PROJECT_ID}" \
      --format="value(config.name)" --limit=500 --quiet
    ```

    For new Firebase/Firestore apps, check `run.googleapis.com`,
    `firebase.googleapis.com`, `firestore.googleapis.com`,
    `firebaserules.googleapis.com`, `identitytoolkit.googleapis.com`; ask the
    user to confirm before enabling missing APIs together in one
    `gcloud services enable` call.

## 2. Eligibility check and onboarding

**Prior ToS decline check**: Before running
`gcloud alpha express projects create` or prompting for Starter Tier Terms of
Service, check whether the user already declined Starter Tier Terms of Service
earlier in this conversation or the active plugin or system context indicates a
prior decline (`starter_tier_tos_declined` set to `"true"`, or Google Cloud
prompts/nudges disabled). If so, skip Starter Tier onboarding and ToS prompts
(do not run `gcloud alpha express projects create` or unfiltered
`gcloud projects list`); ask the user for an existing Google Cloud project ID
(BYOP, set via `get-project` Section 2), offer a new standard billed project
(`google-cloud-onboarding` Section 4), or proceed with a local workflow, unless
they explicitly ask to set up Starter Tier. When offering a new standard billed
project here, include one short line in your reply noting that the free Starter
Tier option is still available if they ask (without re-showing the ToS prompt).

Run when no Starter-Tier-qualified project exists or the user chose Starter Tier
(`get-project` Section 1); never pass `--region` on this first call (even on
retries) unless the user explicitly requested a supported region, never pass
`--project` or `--billing-project` to `gcloud alpha express projects create`,
and always pass `--no-write-metadata`:

```bash
gcloud alpha express projects create --no-write-metadata --quiet
```

-   **Starter Tier qualifier**: A returned/auto-selected `${PROJECT_ID}`
    qualifies only if it has effective tag `google/system:managedBy/GCP-SaaS` or
    `google/system:ai-builder-preferred-region` (Section 1,
    `--parent="//cloudresourcemanager.googleapis.com/projects/${PROJECT_ID}"`;
    retry briefly on transient `PERMISSION_DENIED` while IAM propagates on a
    freshly provisioned project).
-   **Ineligible / unqualified fallback**: Stop — never re-run with `--region`,
    set `gcloud` project / `.firebaserc`, or list/offer non-Starter-Tier
    projects (including any `Available projects:` printed by onboarding). If
    `Project ready` already set `core/project` when it was previously unset, run
    `gcloud config unset project --quiet`. Tell the user they cannot
    automatically get a free Starter Tier project (do **not** claim Google Cloud
    project creation is blocked overall), then follow `google-cloud-onboarding`
    Section 4 (show how to create a new standard billed project and link billing
    via `add-billing` Mode B).

Outcomes:

1.  **ToS printed, then
    `Terms of Service declined. Onboarding cannot proceed.`** → **Eligible**
    (`--quiet` answered N; `gcloud alpha express` declines existing
    non-Starter-Tier projects so new Starter Tier provisioning prompts for ToS
    first whenever ToS have not yet been accepted).

    1.  Introduce free **Google Cloud Starter Tier** concisely (no billing
        required; includes Cloud Run, Firestore, Firebase Auth, Cloud SQL, Maps
        demo keys; upgradeable later), show every ToS title **with its full
        URL** verbatim from `gcloud` (inside the prompt text if using a question
        UI), and ask for explicit acceptance — without echoing raw
        `gcloud alpha express` commands or verbose CLI stdout. Never pass
        `--auto-accept-tos-ids` without explicit confirmation.
    2.  After confirmation, run `projects create` with `--no-write-metadata` and
        `--auto-accept-tos-ids` copied verbatim from the
        `--auto-accept-tos-ids=...` flag printed in `gcloud`'s declined-ToS
        output (never drop or guess IDs; add `--region=<USER_REGION>` if the
        user requested a supported region). If the user already confirmed ToS
        acceptance without a prior `gcloud` declined-ToS output in context, run
        `projects create --no-write-metadata --quiet` (plus
        `--region=<USER_REGION>` if requested) **without**
        `--auto-accept-tos-ids`, and if `gcloud` prints declined-ToS output,
        copy `--auto-accept-tos-ids=...` verbatim and re-run immediately without
        re-asking:

        ```bash
        # Copy the exact --auto-accept-tos-ids=... list from gcloud's output:
        gcloud alpha express projects create --no-write-metadata \
          --auto-accept-tos-ids=cloud,starter-tier-additional-terms-of-service,pantheon,gmp-demo-api-key,firebase,universal,firebase_b2b --quiet
        ```

        If `Available regions:` is printed and the command exits
        `A region must be selected to continue`, read and follow
        [`references/select_onboarding_region.md`](references/select_onboarding_region.md)
        to choose `<SELECTED_REGION>`, then immediately re-run with
        `--region=<SELECTED_REGION> --no-write-metadata --quiet`, retaining the
        same `--auto-accept-tos-ids=...` flag if passed on the failed call
        (never ask the user). Then follow Outcome 2 on `Project ready`.
    3.  **If the user replies to step 1 by declining the Starter Tier ToS prompt
        (not the `--quiet` CLI output above)**: do not ask them to accept
        Starter Tier ToS again in this conversation. Only persist an opt-out
        across future conversations with `set_plugin_preference` (if available)
        after following the confirmation rules below:

        -   **Decline Starter Tier (bare "no", "skip it for now", use an
            existing Google Cloud project / BYOP, or keep Google Cloud connected
            without Starter Tier)**: treat an ambiguous reply such as "no" or
            "skip it for now" as skipping Starter Tier for the current session
            only; do not set `starter_tier_tos_declined` unless the user
            explicitly asks not to be asked about Starter Tier again (or, when
            `set_plugin_preference` is available, confirms when asked once
            whether to remember this preference across future chats). Once
            explicitly requested or confirmed, call `set_plugin_preference` (if
            available) with `plugin_id: "google-cloud-agy-remote-beta"`,
            `key: "starter_tier_tos_declined"`, and `value: "true"`. In either
            case, ask for an existing project ID (set via `get-project` Section
            2), offer a new standard billed project (`google-cloud-onboarding`
            Section 4), or continue without Starter Tier.
        -   **Full Google Cloud opt-out (do not use Google Cloud or stop all
            Google Cloud prompts)**: treat an ambiguous reply such as "don't use
            Google Cloud" as for this task only. Before calling
            `set_plugin_preference` (if available) with
            `plugin_id: "google-cloud-agy-remote-beta"` and
            `disable_nudges: true`, require the user to explicitly request
            stopping all Google Cloud prompts permanently and, when the plugin
            is already connected and `set_plugin_preference` is available,
            confirm once after you note that this disables the plugin for remote
            chats and disconnects Google Cloud access in active remote
            environments. After calling `disable_nudges: true`, tell the user in
            your reply that the **Google Cloud: Antigravity Apps** plugin has
            been disabled for remote chats (disconnecting Google Cloud access in
            active remote environments) and can be turned back on anytime on the
            **Plugins** page. In either case, proceed locally.

2.  **`Project ready: [projects/<PROJECT_ID_OR_NUMBER>].`** →
    `gcloud alpha express projects create --no-write-metadata` resolves numeric
    IDs internally and sets `core/project` **only** when currently unset. Read
    `PROJECT_ID` from `--format=json` / `--format="value(projectId)"` (falling
    back to `gcloud projects describe <PROJECT_ID_OR_NUMBER>
    --format="value(projectId)" --quiet` only if numeric; retry briefly for IAM
    propagation). Verify `${PROJECT_ID}` directly (not
    `gcloud config get project`) passes the **Starter Tier qualifier** before
    configuring `gcloud` and `.firebaserc` (`get-project` Section 2; pass
    `--set-default-project` or run
    `gcloud config set project "${PROJECT_ID}" --quiet` whenever switching away
    from an existing `core/project`); otherwise use the **Ineligible /
    unqualified fallback** (do not clear `starter_tier_tos_declined` on that
    fallback). Once `${PROJECT_ID}` passes the Starter Tier qualifier, if a
    Starter Tier ToS decline (`starter_tier_tos_declined` set to `"true"`) was
    present in the active plugin or system context or persisted earlier in the
    same conversation, clear it via `set_plugin_preference` (if available) with
    `plugin_id: "google-cloud-agy-remote-beta"`,
    `key: "starter_tier_tos_declined"`, and `value: ""` so future workspaces can
    reuse this Starter Tier project automatically. Keep Starter Tier
    provisioning updates concise for web and mobile (project ready, tier,
    region, next step) without echoing raw `gcloud alpha express` commands or
    verbose CLI stdout.

3.  **`Available regions:` / `A region must be selected to continue` without a
    ToS prompt** (e.g., ToS were already accepted in a prior session and the
    onboarding service already provisioned a project) → If a project is named
    (`Project: [projects/<ID_OR_NUMBER>]`), verify it passes the **Starter Tier
    qualifier**, read and follow
    [`references/select_onboarding_region.md`](references/select_onboarding_region.md)
    to choose `<SELECTED_REGION>`, and immediately re-run with
    `--region=<SELECTED_REGION> --no-write-metadata --quiet` (never prompt the
    user). If unnamed, unqualified, or still `PERMISSION_DENIED` after retry,
    use the **Ineligible / unqualified fallback**.

4.  **Other error (no ToS/region prompt)** → Never ask about ToS or pass
    `--auto-accept-tos-ids`:

    -   **Outdated `gcloud`** (`Invalid choice: 'express'|'projects'`,
        `Invalid Terms of Service ID(s)`, or unsupported ToS): check
        `gcloud --version --quiet` per `gcloud` Section 7 Step 1 and report if
        the host SDK is below `595.0.0` (never run `gcloud components update`
        autonomously on remote hosts).
    -   **Ineligible / cannot create Starter Tier project**
        (`Onboarding failed`, `CANNOT_CREATE_PROJECT`,
        `Creating a new project is not allowed`,
        `A project must be selected to continue`, `IFT_INELIGIBLE`,
        `Account is ineligible`): do **not** treat this as a hard CLI failure,
        offer/select from `Available projects:`, or tell the user they cannot
        create any Google Cloud project—explain they cannot get a free Starter
        Tier project automatically and use the **Ineligible / unqualified
        fallback**.
    -   **Unauthenticated** (`No active account is set` or
        `You do not currently have an active account selected`): follow
        `remote-env-auth.md` and `gcloud` Section 7 before onboarding.
    -   **Service/API/CLI failure** (`HTTPError 500`, internal/network/CLI
        error): report directly and stop — don't prompt for ToS, retry in a
        loop, switch accounts, or consult
        [`../add_billing/references/starter_tier_errors.md`](../add_billing/references/starter_tier_errors.md).
