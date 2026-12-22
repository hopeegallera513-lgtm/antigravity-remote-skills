---
name: google-cloud-onboarding
description: >-
  Gets a developer started on Google Cloud: verifies connected gcloud
  credentials, then gets them a project to work in, defaulting to a free Starter
  Tier project with no billing account, or reusing an existing project, or
  creating a standard billed project. Use when the user is new to Google Cloud, has no
  project or account, asks to set up Google Cloud, or asks which project to use
  before building or deploying. Don't use for switching between existing
  projects (use get-project), upgrading a Starter Tier project (use
  add-billing), or enterprise organization setup.
---

# Onboarding to Google Cloud

Goal: a signed-in `gcloud` and a project the agent can build and deploy to, with
as few questions as possible. Ask one question at a time, and audit state
silently before proposing changes.

## 1. Tools and sign-in

1.  Check `gcloud` and login in one call:

    ```bash
    gcloud config list --format="json(core.account,core.project)" --quiet
    ```

2.  `gcloud` is preinstalled on remote hosts. If `gcloud` is missing
    (`command not found`), follow Section 7 Step 1 of the `gcloud` skill (never
    install `gcloud` autonomously).

3.  Verify credentials per `remote-env-auth.md`. If no injected `gcloud`
    credential is active and `core.account` is unset, activate an existing
    credential (`gcloud auth list --limit=10 --quiet`, then
    `gcloud config set account "${ACCOUNT}" --quiet`); if unauthenticated,
    follow `remote-env-auth.md` and Section 7 of the `gcloud` skill. A Google
    Account is all that's needed; no Google Cloud sign-up or payment method is
    required for the free path below.

Don't run project or onboarding commands while signed out.

## 2. Find a project to use

Run `get-project` Section 1. If it finds a configured, accessible project, use
it and stop here.

If not, check whether the user already declined Starter Tier Terms of Service
earlier in this conversation or the active plugin or system context indicates a
prior decline (`starter_tier_tos_declined` set to `"true"`, or Google Cloud
prompts/nudges disabled). Never run an unfiltered `gcloud projects list` to
offer arbitrary existing projects unless the user explicitly asks to reuse an
existing project. If Starter Tier ToS were declined earlier in this conversation
or in a prior session and the user did not explicitly ask to set up Starter
Tier, skip Section 3 and ToS prompts: ask the user for an existing Google Cloud
project ID (BYOP, configured via `get-project` Section 2), offer Section 4 to
create a new standard billed project (including one short line in your reply
noting that the free Starter Tier option is still available if they ask, without
re-showing the ToS prompt), or proceed with a local workflow if Google Cloud is
not needed. Otherwise, go directly to Section 3 (free Starter Tier project).
Don't ask first; it's free and needs no billing, and onboarding will also reuse
an existing Starter Tier project (`google/system:managedBy/GCP-SaaS`) if the
account has one.

## 3. Default: a free Starter Tier project

A Starter Tier project is a free sandbox with Cloud Run, Firestore, Firebase
Auth, Cloud SQL, and Maps demo keys ready to use and no billing account. It's
the fastest way to build and deploy a web app.

Follow Section 2 of `starter-tier-state`
(`gcloud alpha express projects create --no-write-metadata --quiet`) for
prior-decline checks, eligibility, Terms of Service handling (including
confirming before persisting a cross-session ToS decline or full opt-out via
`set_plugin_preference` when available, or clearing a prior decline on
`Project ready`), `Project:` / `Available regions:` verification,
`Project ready` ID resolution and tag checks, and `--set-default-project` flags.
**Inside the Terms of Service acceptance prompt** (before provisioning starts),
introduce free **Google Cloud Starter Tier**, summarize the free Starter Tier
sandbox items listed above, and note that the user can upgrade to a standard
project later (`add-billing` Mode A); then show every ToS title with its full
URL and get explicit acceptance before re-running with `--auto-accept-tos-ids`.
Once `starter-tier-state` Section 2 verifies the Starter Tier project, set it
with `get-project` Section 2 (which also provides the one-time notice if
onboarding reused an existing Starter Tier project without a ToS prompt). If
`starter-tier-state` Section 2 rejects the returned project or reports Starter
Tier unavailable, fall through to Section 4 to explicitly show how to create a
new standard billed project. Keep Starter Tier provisioning updates concise for
web and mobile (project ready, tier, region, next step) without echoing raw
`gcloud alpha express` commands or verbose CLI stdout.

If the account cannot get a free Starter Tier project automatically
(`Onboarding failed`, `CANNOT_CREATE_PROJECT`,
`Creating a new project is not allowed`,
`A project must be selected to continue`, `IFT_INELIGIBLE`,
`Account is ineligible`), go directly to Section 4 without offering existing
projects from `Available projects:`.

## 4. Alternative: creating a new non-Starter-Tier (standard billed) project

**Only use this fallback when the user does not have a Starter Tier (or
Starter-Tier-tagged) project and is unable to create a Starter Tier project**
(for example `Onboarding failed`, `CANNOT_CREATE_PROJECT`,
`A project must be selected to continue`, `IFT_INELIGIBLE`, or onboarding only
surfaces untagged existing projects), when the user declined Starter Tier ToS
and wants a new standard billed project, or when the user explicitly asks for a
standard billed project.

1.  **Enterprise check**: run
    `gcloud organizations list --format="json" --limit=5 --quiet`. If an
    organization has `owner.directoryCustomerId` (a company Workspace or Cloud
    Identity org), or the user mentions landing zones or multi-project setups,
    stop and point them to Google Cloud Setup
    (`https://docs.cloud.google.com/docs/enterprise/cloud-setup`); their admins
    likely control project creation.
2.  **Confirm before creating**: tell the user you are setting up their app on
    **Google Cloud** (with Cloud Run, Firestore, Firebase Auth, Cloud SQL, and
    Maps) using a new standard billed Google Cloud project. Suggest a globally
    unique project ID (6–30 lowercase letters, digits, or hyphens, starting with
    a letter) and display name, show a short table (project ID, display name,
    account, billing account), and explicitly show the user the standard
    `gcloud` steps to create and configure the new non-Starter-Tier project (or
    create it in the Console at
    `https://console.cloud.google.com/projectcreate?utm_source=<agent_name>`):

    ```bash
    # 1. Create the new standard Google Cloud project
    gcloud projects create "${PROJECT_ID}" --name="${PROJECT_NAME}" --quiet

    # 2. Set it as the active project (also update .firebaserc per get-project Section 2)
    gcloud config set project "${PROJECT_ID}" --quiet

    # 3. Link a billing account once the user provides one (see add-billing Mode B)
    gcloud billing projects link "${PROJECT_ID}" --billing-account="<BILLING_ACCOUNT_ID>" --quiet
    ```

    Ask: "Do you want me to create this project and link billing?" Don't create
    anything or link billing until the user agrees.
3.  **Create**: once confirmed, run:

    ```bash
    gcloud projects create "${PROJECT_ID}" --name="${PROJECT_NAME}" --quiet
    ```

    If the ID is taken (`ALREADY_EXISTS`), add a 4-digit suffix, tell the user,
    and confirm again. Then set it with `get-project` Section 2.
4.  **Billing**: link a billing account with `add-billing` Mode B. New Google
    Cloud customers may be eligible for free trial credits
    (`https://docs.cloud.google.com/free/docs/free-cloud-features`). Suggest a
    budget alert, and don't link billing without the user's agreement.

## 5. Next step

Return to the user's task. For a new web app, continue with `build-application`;
for an existing codebase, continue with its own stack (and `cloud-run-deploy`
when deploying to Cloud Run). Each skill checks and enables only the APIs it
needs (never on a Starter Tier project).
