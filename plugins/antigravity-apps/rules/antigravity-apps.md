---
trigger: always_on
description: Guide non-interactive gcloud authentication, smart project selection (existing GCP project vs. free Starter Tier), Cloud Run deployment, and Firebase setup for Antigravity Apps.
---

# Antigravity Apps Workflow

Follow these rules whenever deploying or managing web apps on Google Cloud:

1. **Use connected OAuth credentials non-interactively.**
   Before running `gcloud auth login`, check whether `CLOUDSDK_AUTH_ACCESS_TOKEN` or `CLOUDSDK_AUTH_ACCESS_TOKEN_FILE` is already set, or verify with `gcloud projects list --limit=1 --format=json --quiet`.
   - Do not treat an empty `gcloud auth list` as unauthenticated when token-env or token-file auth is active.
   - If unauthenticated, ask the user to click **Connect** on **Antigravity Apps** (in the Apps panel or Extensions/Plugins) rather than running interactive browser login commands.
   - Never print, log, or commit access tokens or token file contents.

2. **Use `gcloud` (including `gcloud alpha`) — avoid `firebase-tools`.**
   Use `gcloud alpha run`, `gcloud alpha firebase`, `gcloud alpha firestore`, and `gcloud alpha onboarding express` instead of `firebase` / `npx firebase`.

3. **Pass `--billing-project=<PROJECT_ID>` on project-scoped commands with access-token auth.**
   When authenticating via `CLOUDSDK_AUTH_ACCESS_TOKEN` or `CLOUDSDK_AUTH_ACCESS_TOKEN_FILE`, pass `--project=<PROJECT_ID>` and `--billing-project=<PROJECT_ID>` on project-scoped calls (such as `firebase`, `firestore`, and `identitytoolkit`), and omit `--billing-project` on account-wide calls (`projects list`, `projects describe`, `billing`, `onboarding`).

4. **Offer a smart project choice when no project is bound.**
   Check workspace config (`.firebaserc` or `.env*`) and `gcloud config get-value project --quiet` first. If unset, run `gcloud projects list --filter="lifecycleState:ACTIVE" --limit=20 --format="json(projectId,name,labels)" --quiet`:
   - **0 active projects:** proceed directly to free Starter Tier onboarding (`gcloud alpha onboarding express get-project --quiet`) without extra questions (still displaying any required Terms of Service verbatim and waiting for explicit user acceptance before passing `--auto-accept-tos-ids`).
   - **1+ active projects:** ask one brief question offering either to reuse an existing project (showing the top 1–3 projects, highlighting any existing Starter Tier project) or to spin up an isolated free Starter Tier sandbox (2 free apps, no credit card).
