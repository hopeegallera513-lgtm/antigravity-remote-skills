---
name: google-cloud-recipe-auth
metadata:
  version: "1.0.0"
  category: GettingStarted
description: >-
  Guides authenticating and authorizing to Google Cloud services and APIs across
  human users, service identities, Application Default Credentials (ADC),
  Workload Identity Federation (WIF), IAM roles, and short-lived credentials.
  Use when configuring local or production authentication, setting up service
  accounts or keyless cross-cloud access, granting least-privilege IAM roles, or
  diagnosing Google Cloud permission errors. Don't use for Firebase end-user
  sign-in flows in web or mobile apps (use firebase-integration instead).
---

# Authenticating to Google Cloud

[Authentication](https://docs.cloud.google.com/docs/authentication.md.txt)
proves **who you are** as a **Principal** (user or service) before
[Authorization](https://docs.cloud.google.com/iam/docs/overview.md.txt)
determines **what you can do**.

## Resolving Context Before Asking

Infer principal, runtime, target service, and client library from the prompt and
workspace first (defer headless `gcloud` CLI sign-in or token recovery to the
`gcloud` skill). Ask only when genuinely ambiguous:

1.  **Principal:** Human developer, local script, or production service?
2.  **Runtime:** Local laptop,
    [Compute Engine](https://docs.cloud.google.com/compute/docs.md.txt),
    [GKE](https://docs.cloud.google.com/kubernetes-engine/docs.md.txt),
    [Cloud Run](https://docs.cloud.google.com/run/docs.md.txt), or external
    (AWS/Azure/CI)?
3.  **Target & library:** Google Cloud API (Storage, BigQuery) or custom app?
    High-level client libraries (Python, Go, Node.js) resolve ADC automatically.

## Human Authentication

-   **Workforce
    ([User Identities](https://docs.cloud.google.com/iam/docs/user-identities.md.txt)):**
    **Google-Managed Accounts** (Cloud Identity /
    [Google Workspace](https://workspace.google.com/)); **Federated Identities**
    (external IdP synced via GCDS, Active Directory, or Entra ID); **Workforce
    Identity Federation** (syncless attribute-based SSO directly to IAM).
-   **Developers & admins:**
    -   **[Google Cloud Console](https://console.cloud.google.com/?utm_source=<agent_name>):**
        Web UI via Google Account (Gmail or Google Workspace).
    -   **[`gcloud` CLI](https://docs.cloud.google.com/sdk/docs/install-sdk.md.txt)
        (`gcloud auth login`):** CLI auth via local OAuth 2.0 refresh token.
    -   **[ADC](https://docs.cloud.google.com/docs/authentication/application-default-credentials.md.txt)
        (`gcloud auth application-default login`):** Distinct from CLI auth;
        writes local JSON credentials for client libraries
        ([ADC guide](https://docs.cloud.google.com/docs/authentication/provide-credentials-adc.md.txt)).
    -   **[Service Account (SA) Impersonation](https://docs.cloud.google.com/docs/authentication/use-service-account-impersonation.md.txt):**
        Strongly discourage downloading static JSON SA keys locally; recommend
        human sign-in (`gcloud auth login`) and SA impersonation for short-lived
        credentials.
-   **End-users & customers (distinct from workforce):**
    **[IAP](https://docs.cloud.google.com/iap/docs.md.txt)** (zero-VPN web app
    authz layer) and
    **[Identity Platform](https://docs.cloud.google.com/identity-platform/docs.md.txt)**
    (CIAM consumer sign-in: email/password, phone, social).

## Service-to-Service Authentication

Production workloads must use a
**[Service Account](https://docs.cloud.google.com/iam/docs/service-account-overview.md.txt)**
(non-human workload identity), not human credentials; Google-managed services
act via
**[Service Agents](https://docs.cloud.google.com/iam/docs/service-agents.md.txt)**.

-   **Attach custom SAs (never keys or default SA):** Never create static JSON
    keys or use the Compute Engine Default SA
    (`<PROJECT_NUMBER>-compute@developer.gserviceaccount.com`). Attach a
    dedicated, least-privilege custom SA to
    [Compute Engine](https://docs.cloud.google.com/compute/docs/access/create-enable-service-accounts-for-instances.md.txt)
    or
    [Cloud Run](https://docs.cloud.google.com/run/docs/securing/service-identity.md.txt)
    ([best practices](https://docs.cloud.google.com/iam/docs/best-practices-service-accounts.md.txt));
    the metadata server supplies short-lived tokens automatically.
-   **GKE:** Use
    **[Workload Identity Federation for GKE](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/workload-identity.md.txt)**
    to map Kubernetes identities to IAM principals without exported keys.
-   **External workloads
    ([WIF](https://docs.cloud.google.com/iam/docs/workload-identity-federation.md.txt)):**
    For AWS, Azure, CI (GitHub Actions), or on-prem, exchange external tokens
    (AWS IAM role, OIDC) for short-lived Google Cloud tokens—never create SA
    keys.
-   **[API Keys](https://docs.cloud.google.com/docs/authentication/api-keys.md.txt):**
    For public data (Google Maps) or simplified API-key access to services such
    as the Gemini API for fast Gemini testing. Always
    [restrict keys](https://docs.cloud.google.com/api-keys/docs/add-restrictions-api-keys.md.txt)
    to specific APIs and projects:
    -   **Client-side Maps keys:** Public by design; protect via HTTP
        referrer/application restrictions and API target limits, not
        [Secret Manager](https://docs.cloud.google.com/secret-manager/docs.md.txt).
    -   **Standard (`BYOP`) & upgraded projects:** Store server-side API keys
        and backend secrets in
        [Secret Manager](https://docs.cloud.google.com/secret-manager/docs.md.txt)
        (never plaintext env vars), exclude `.env*` via `.gitignore` and
        `.gcloudignore`, and delegate Cloud Run secret mounting
        (`--set-secrets`) to [`cloud-run-deploy`](../cloud_run_deploy/SKILL.md).
    -   **Starter Tier:** Pre-provisioned Maps demo keys follow
        [`google-maps-platform`](../google_maps_platform/SKILL.md); Secret
        Manager is outside the free Starter Tier bundle (delegate upgrades to
        [`add-billing`](../add_billing/SKILL.md) Mode A).
-   **OAuth 2.0 Access Scopes:** Legacy Compute Engine VMs and GKE node pools
    enforce Access Scopes alongside IAM; check scopes first if an attached SA
    fails despite valid IAM.
-   **Short-Lived Credentials:** The **IAM Service Account Credentials API**
    (`iamcredentials.googleapis.com`) mints short-lived access tokens, OIDC ID
    tokens, and self-signed JWTs/signatures (e.g., keyless signing via
    `signBlob` with `roles/iam.serviceAccountTokenCreator`), removing static
    private keys.

## Authorization

**[IAM](https://docs.cloud.google.com/iam/docs/overview.md.txt)** uses **Allow
Policies** binding a **Principal** to a **Role** on a **Resource**:

-   **[Predefined Roles](https://docs.cloud.google.com/iam/docs/roles-permissions):**
    Always try least-privilege predefined roles first (e.g.,
    `roles/storage.objectViewer`, `roles/bigquery.dataEditor`), avoiding basic
    roles (`roles/editor`).
-   **[Custom Roles](https://docs.cloud.google.com/iam/docs/creating-custom-roles.md.txt):**
    Use only when predefined roles are too broad.

## Common Patterns

-   **Local dev (Python → Cloud Storage):** Run
    `gcloud auth application-default login` (or SA impersonation), grant
    `roles/storage.objectViewer`, and call `storage.Client()`. ADC lookup order:
    `GOOGLE_APPLICATION_CREDENTIALS` → local gcloud ADC JSON → attached SA
    metadata server.
-   **Production (Cloud Run → Cloud SQL):** Attach a dedicated custom SA and
    grant `roles/cloudsql.client`; Cloud Run supplies tokens automatically.
-   **Custom app
    ([OIDC](https://docs.cloud.google.com/docs/authentication/get-id-token.md.txt)):**
    Generate a Google-signed **OIDC ID Token** and pass
    `Authorization: Bearer <TOKEN>`.
