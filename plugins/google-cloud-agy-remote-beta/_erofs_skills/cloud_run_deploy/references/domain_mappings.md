# Cloud Run Domain Mappings & Custom URLs

Reference for managing free `<subdomain>.cloud.run` custom domains on Cloud Run.

## 1. Pre-Checking Availability (`--dry-run`)

```bash
gcloud alpha run domain-mappings create --service=<SERVICE_NAME> --domain=<SUBDOMAIN>.cloud.run --project=$(gcloud config get project --quiet) --region=<REGION> --dry-run --quiet
```

-   `Dry run: domain mapping [...] is valid and would be created.`: Valid and
    available (route exists).
-   `NOT_FOUND: Resource '<SERVICE_NAME>' of kind 'ROUTE' ... does not exist.`:
    **Valid and available** (target route not yet created).
-   `ALREADY_EXISTS` / `already exists` / `already in use`: Taken globally
    across Google Cloud; inform the user it is already taken globally and
    suggest a distinct subdomain.
-   `INVALID_ARGUMENT`: Format violation, invalid region, or reserved term.

## 2. Subdomain Constraints

-   **Format**: 6–63 chars (`^[a-z0-9][a-z0-9-]{4,61}[a-z0-9]$`), lowercase
    ASCII alphanumeric and hyphens; cannot start or end with `-`.
-   **Prohibited Terms**: GCP region names (e.g. `us-east1`, `europe-west1`),
    Google brands (`google`, `gcp`, `cloud`), infrastructure terms (`admin`,
    `api`, `auth`, `prod`, `www`).
-   **No Override**: Never pass `--force-override`.

## 3. Deleting and Moving Mappings

`gcloud alpha run domain-mappings delete` requires
`--domain=<SUBDOMAIN>.cloud.run` (positional args fail with
`unrecognized arguments: <domain>`). Deletion immediately releases the subdomain
to the public pool:

```bash
# Delete:
gcloud alpha run domain-mappings delete --domain=<SUBDOMAIN>.cloud.run --project=$(gcloud config get project --quiet) --region=<REGION> --quiet

# Move to another service (delete then recreate):
gcloud alpha run domain-mappings delete --domain=<SUBDOMAIN>.cloud.run --project=$(gcloud config get project --quiet) --region=<REGION> --quiet
gcloud alpha run domain-mappings create --service=<NEW_SERVICE> --domain=<SUBDOMAIN>.cloud.run --project=$(gcloud config get project --quiet) --region=<REGION> --quiet
```

## 4. Propagation Time

Custom `.cloud.run` mappings take ~**8-10 seconds** to propagate globally.
Always inform the user with the concrete URL `https://<SUBDOMAIN>.cloud.run`
(never an unpopulated `<subdomain>.cloud.run` or generic `.cloud.run`). If
taking a dependent action (e.g., health verification or Firebase Auth domain
authorization), poll `https://<SUBDOMAIN>.cloud.run` until it responds.
