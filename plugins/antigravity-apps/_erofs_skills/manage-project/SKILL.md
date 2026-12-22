---
name: manage-project
description: Select an existing Google Cloud project, provision an isolated zero-card Starter Tier sandbox, or upgrade a Starter Tier project to standard billing via gcloud alpha.
---

# Manage Google Cloud Project for Antigravity Apps

Use this skill to resolve or provision a Google Cloud project before deploying an app, or to upgrade a Starter Tier project in place.

## 1. Verify Authentication

Check non-interactively without running `gcloud auth login`:

```bash
gcloud projects list --filter="lifecycleState:ACTIVE" --limit=20 --format="json(projectId,name,labels)" --quiet
```

If this fails with an authentication error, ask the user to click **Connect** on **Antigravity Apps** (in the Apps sidecar or Plugins settings) and retry once connected.

## 2. Resolve or Choose the Target Project

1. If the workspace already binds a project (`.firebaserc` `projects.default`, `GOOGLE_CLOUD_PROJECT`, or `gcloud config get-value project --quiet`), confirm it exists in the active project list and reuse it unless the user asked for a new project.
2. If no project is bound and the account has **0 active projects**, skip asking and proceed straight to **Section 3 (Free Starter Tier Onboarding)**.
3. If no project is bound and the account has **1 or more active projects**, ask **one concise question** before running onboarding:
   - Reuse an existing project (list the top 1–3 active projects; label any with `labels["goog-uses-cloud-express"] == "true"` as Starter Tier), **or**
   - Create an isolated free Starter Tier sandbox (no credit card required, 2 free live Cloud Run apps).

## 3. Free Starter Tier Onboarding (Zero Credit Card)

Run without `--project`, `--billing-project`, or `--region`:

```bash
gcloud alpha onboarding express get-project --quiet
```

- **Terms of Service prompt:** Never pass `--auto-accept-tos-ids` before explicit user approval. If terms are printed, show every ToS title and URL verbatim, ask the user to accept, and only after confirmation re-run with `--auto-accept-tos-ids=cloud,starter-tier-additional-terms-of-service,pantheon,gmp-demo-api-key,firebase,universal --quiet`.
- **Region selection:** If `Available regions:` prints a `[suggested]` region, re-run with `--region=<SUGGESTED_REGION>` (or the user's chosen region).
- **Use project:** Once `Project ready: [projects/<PROJECT_ID_OR_NUMBER>].` prints, resolve the project ID via `gcloud projects describe <ID_OR_NUM> --format="value(projectId)" --quiet` and pass `--project=<PROJECT_ID>` on subsequent `gcloud` commands (only run `gcloud config set project <PROJECT_ID> --quiet` if the user asks to change their default project).

## 4. In-Place Upgrade to Standard Billing

To unlock more than 2 apps or paid Google Cloud services on a Starter Tier project:

```bash
gcloud alpha express projects add-billing --project="${PROJECT_ID}" --no-launch-browser --format=json --quiet
```

Share the returned `upgradeUrl` (or direct the user to click **Upgrade** in the Apps sidecar). The project upgrades in place with zero redeployment required.
