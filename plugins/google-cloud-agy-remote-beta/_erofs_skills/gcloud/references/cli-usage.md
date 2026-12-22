# gcloud CLI Usage

## Host SDK & Components

On remote hosts, `gcloud` (`595.0.0`+ with `alpha`) is preinstalled and must not
be installed or updated autonomously (see `remote-env-auth.md`). Inspect
installed components with:

```bash
gcloud components list --limit=50 --quiet
```

## Authentication

-   **Remote user credentials:** Follow `remote-env-auth.md` (always-on rule)
    for consumer account matching, switching, and prohibited CLI login/override
    commands.
-   **Service account keys:** `gcloud auth activate-service-account` is
    prohibited in remote sessions—use attached service accounts, Workload
    Identity Federation, or explicit impersonation below instead.
-   **ADC (client libraries/local code):** Uses `GOOGLE_APPLICATION_CREDENTIALS`
    when set (note: `GOOGLE_APPLICATION_CREDENTIALS` does not authenticate the
    `gcloud` CLI).
-   **Service account impersonation (for service-account workflows when
    explicitly requested, never for user account switching; requires
    `roles/iam.serviceAccountTokenCreator`):** `gcloud config set
    auth/impersonate_service_account {service_account_email} --quiet`
-   **Workload Identity Federation (CI/CD, external compute):** see
    [Authorizing the gcloud CLI](https://docs.cloud.google.com/sdk/docs/authorizing.md.txt)

## Local Configuration Management

Named configurations (e.g., dev, staging, prod):

```bash
gcloud config configurations create {config_name} --quiet
gcloud config configurations list --limit=20 --quiet
gcloud config configurations activate {config_name} --quiet
```

Common properties:

```bash
gcloud config set core/project {project_id} --quiet
gcloud config set compute/region {region} --quiet
gcloud config set compute/zone {zone} --quiet
gcloud config list --limit=50 --quiet
```
