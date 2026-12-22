---
trigger: always_on
description: Remote gcloud auth, billing-project, and host rules.
---

# Remote Auth & Host

## 1. Connected credentials

-   Check injected auth via boolean test (`test -n
    "${CLOUDSDK_AUTH_ACCESS_TOKEN:-}${CLOUDSDK_AUTH_ACCESS_TOKEN_FILE:-}${CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE:-}"
    && echo set || echo unset`); never print cred vars or read token/credential
    files (`GOOGLE_APPLICATION_CREDENTIALS` is client ADC only).
-   In Antigravity Remote Consumer Edition, Antigravity and Google Cloud must
    use the **same personal (non-Workspace) Google Account**—never ask for a
    Workspace account, run `gcloud auth login`, `application-default login`,
    `activate-service-account`, or set `CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE`.
-   Empty `gcloud auth list`/unset `core.account` is normal—verify via
    `gcloud projects list --limit=1 --format=json --quiet`.
-   To switch accounts, tell the user to **sign out of Antigravity** and
    disconnect/reconnect Google Cloud (**Settings > Environment**) with the same
    personal account—never suggest switching Google Cloud alone, manual CLI
    login, or service accounts/impersonation.
-   On `UNAUTHENTICATED`/`401`, `RefreshError`, `Reauthentication required`, or
    no creds, ask the user to reconnect Google Cloud (**Settings >
    Environment**) with their Antigravity account.

## 2. `--billing-project` under token auth

-   With `CLOUDSDK_AUTH_ACCESS_TOKEN` or `CLOUDSDK_AUTH_ACCESS_TOKEN_FILE`, pass
    `--billing-project="${PROJECT_ID}"` on project-scoped `gcloud` calls (and
    `-H "X-Goog-User-Project: ${PROJECT_ID}"` on REST); never set global
    `billing/quota_project`.
-   Omit `--billing-project` on `gcloud projects`, `gcloud alpha express`,
    `gcloud resource-manager tags bindings list`, `gcloud services`,
    `gcloud organizations`, `gcloud billing` (except `billing budgets`), and
    non-token auth.

## 3. Preinstalled host

`gcloud` (`595.0.0`+ with `alpha`) is preinstalled. Never run `gcloud init`,
`gcloud components install`/`update`, OS installs for `gcloud`,
`npx skills add`/`update`, `mcp_config.json` edits, or host restarts.
