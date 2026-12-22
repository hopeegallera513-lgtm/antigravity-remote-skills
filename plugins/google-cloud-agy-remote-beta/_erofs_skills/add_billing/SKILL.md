---
name: add-billing
description: >-
  Guides Starter Tier project upgrades (only way to add billing on Starter Tier)
  on quotas, feature limits, or unbundled APIs, and checks/attaches billing on
  standard GCP projects. Use when checking billing (`gcloud billing projects
  describe`); on missing-billing or Starter Tier errors (`PERMISSION_DENIED`,
  `SERVICE_DISABLED`, `FAILED_PRECONDITION`, `gcp.restrictServiceUsage`,
  `customConstraints/custom.*`, `RESOURCE_EXHAUSTED`); or when requesting
  billing or upgrade-only features (scaling, custom Dockerfiles, custom domains,
  Secret Manager). Don't use for initial project discovery or onboarding (use
  `get-project`).
---

# Billing Check, Configuration & Starter Tier Upgrade (`add-billing`)

Choose workflow by project tier from
[Starter Tier State](../starter_tier_state/SKILL.md) (`starter-tier-state`):
**Mode A** for `Starter Tier`, **Mode B** for `Standard GCP Project`. If the
active project's tier is not yet known, classify it once via
`starter-tier-state` §1 before choosing; only empty exit-0 output is Standard,
so stop and surface any other lookup error instead of falling back to Mode B. On
a Standard GCP project, `SERVICE_DISABLED` means Mode B (verify billing,
confirm, then `gcloud services enable`), never an upgrade link.

## Mode A: Starter Tier Upgrade

Upgrading (see Section 2 Step 1 below) is the **only** way to add billing to a
Starter Tier project (converting it into a standard GCP project). **Never** run
`gcloud billing projects link` or direct Starter Tier users to the Cloud Billing
linked-account page.

### 1. When to Trigger an Upgrade

Trigger immediately (never retry blocked commands or auto-delete/auto-reuse user
resources) when:

-   **Starter Tier Command Failure**: Only **after** a command on a Starter Tier
    project actually fails (including reactive quotas such as >10 Cloud Run
    services when existing services aren't already known, >2 Cloud SQL
    instances, or Firestore free daily quota), read
    [`references/starter_tier_errors.md`](references/starter_tier_errors.md) to
    classify it as **WAIT**, **FIX**, or **UPGRADE**. Do **not** pre-read that
    file before a failure, for Mode B, or for direct billing/upgrade requests.
    Only **UPGRADE** triggers this flow; after a **WAIT**/**FIX** retry
    succeeds, exit without mentioning billing or upgrading.
-   **Direct Billing / Upgrade Request or Owning-Skill Upfront Rule**: Trigger
    directly when the user asks to add billing or upgrade, or when an owning
    skill defines an explicit upfront Starter Tier block (such as
    `cloud-run-deploy` for scaling/CPU/memory, custom `Dockerfile`/images,
    third-party custom domains, or Secret Manager `--set-secrets`;
    `workspace-integration` Section 1.1 for missing Workspace APIs; or
    `google-maps-platform` Section 1 for uncovered Maps APIs).

**Run once first when no upfront rule applies**: For products outside the
pre-enabled Starter Tier bundle (e.g., Vertex AI, BigQuery, Pub/Sub, Cloud
Storage) or features where no owning-skill upfront rule applies and a CLI
command exists, run the requested command once (never `gcloud services enable`)
and trigger Mode A only after it fails.

### 2. How to Guide the User Through an Upgrade

Follow **only** when Mode A is triggered (never as a proactive note after a
Starter Tier command succeeds):

1.  **Explain Plainly & Link Upgrade**: State the reached Starter Tier limit in
    plain customer terms (never raw constraint names, quota metrics, or folder
    IDs) and provide the upgrade link:

    -   **Primary (when shell execution is available)**: Run `gcloud alpha
        express projects add-billing --project="${PROJECT_ID}"
        --no-launch-browser --quiet` (optionally `--format=json` to read
        `upgradeUrl`). Always pass `--project="${PROJECT_ID}"` and never pass
        `--billing-project`. If it prints
        `This project is already a standard project.` (`upgradeUrl` is `null`),
        switch to Mode B below. Share the returned upgrade URL directly.
    -   **No-shell / advisory fallback**: Send the user to upgrade at
        `https://console.cloud.google.com/welcome?project={PROJECT_ID}&utm_source=<agent_name>`.

    Never substitute the Cloud Billing linked-account or Firebase usage pages
    for Starter Tier upgrades.
2.  **Offer Safe Starter Tier Alternatives (Where Applicable)**:

    -   *10 Cloud Run services*: Ask whether to delete an existing service (or
        via
        `https://console.cloud.google.com/run/overview?project=<project-id>&utm_source=<agent_name>`).
        **Never auto-delete.**
    -   *2 Cloud SQL instances*: State they used their **2 free Cloud SQL
        instances**; upgrading (using the upgrade link in Step 1 above) gives
        **up to 10 SQL instances per region** (also with a free-usage tier).
        Otherwise they can **reuse an existing instance** (fine for prototyping,
        not recommended for production since shared databases share
        compute/resources and may affect performance — **never auto-reuse or
        auto-delete**). List existing instances with `gcloud sql instances list
        --project="${PROJECT_ID}" --format="value(name)" --limit=50 --quiet`,
        display them, and ask which path they want.
    -   *Custom domain*: Ask if they want a free `<subdomain>.cloud.run` URL
        instead (`cloud-run-deploy` Section 5).
    -   *Secret Manager*: Direct them to upgrade (using the upgrade link in Step
        1 above) so secrets use Secret Manager (`--set-secrets`). Reserve
        `--set-env-vars`/`--update-env-vars` strictly for non-secret config
        (except `google-maps-platform`'s narrow pre-provisioned, IP- and
        API-restricted Maps Demo Server Key exception); **never** offer
        plaintext env vars as a fallback for arbitrary secrets.
    -   *Firestore free daily quota*: Note the free daily quota resets daily.
        **Never** tell the user to "enable billing" (misleading error text;
        Starter Tier databases stay free-tier-limited).

### 3. Post-Upgrade Verification

Once the user confirms upgrading:

1.  Re-classify `<project-id>` via
    [Starter Tier State](../starter_tier_state/SKILL.md) (`starter-tier-state`;
    upgraded = `Standard GCP Project`) and verify billing via Mode B.
2.  Reuse existing Starter Tier resources (Cloud Run services, Firestore
    databases, API keys) instead of recreating them, then resume.
3.  Apply Mode B's **Backend Secrets Policy (`[BYOP Mode]`)**.

--------------------------------------------------------------------------------

## Mode B: Standard Project Billing Check & Attachment (`[BYOP Mode]`)

For any `Standard GCP Project` (customer-created or upgraded). Never use Mode B
on a `Starter Tier` project.

### 1. Check Billing Status (`gcloud billing projects describe`)

```bash
PROJECT_ID=$(gcloud config get project --quiet)
gcloud billing projects describe "${PROJECT_ID}" --format="value(billingEnabled)" --quiet
```

-   **`True`**: Active billing linked. Check missing APIs and confirm before
    running `gcloud services enable` (per `starter-tier-state` and `gcloud`
    Section 6), then deploy.
-   **`False` or empty**: Proceed to Step 2 before enabling billable APIs or
    deploying.

### 2. Attach a Billing Account (When Unbilled)

If `billingEnabled` is `False`/empty (or a command fails due to missing
billing), prompt the user to link a billing account at
`https://console.cloud.google.com/billing/linkedaccount?project=<project-id>&utm_source=<agent_name>`
(substituting the active project ID), wait for confirmation, then re-check
`gcloud billing projects describe` and retry.

### Backend Secrets Policy (`[BYOP Mode]`)

On any `Standard GCP Project` (including upgraded Starter Tier projects), store
sensitive backend keys/secrets in **Cloud Secret Manager** and mount via
`--set-secrets`, never plaintext `--set-env-vars` or `--update-env-vars`.
Delegate Cloud Run wiring/`.gcloudignore` to
[`cloud-run-deploy`](../cloud_run_deploy/SKILL.md) and Maps key rules to
[`google-maps-platform`](../google_maps_platform/SKILL.md).
