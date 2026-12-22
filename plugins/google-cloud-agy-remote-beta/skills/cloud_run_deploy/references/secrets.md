# Cloud Run Secret Manager Integration (`BYOP` Only)

Backend secrets on `BYOP` (paid / upgraded) projects must be stored in Cloud
Secret Manager and mounted via `--set-secrets` or `--update-secrets` (never
plaintext `--set-env-vars` / `--update-env-vars`). Keep `.env*` files strictly
local in both `.gitignore` and `.gcloudignore`. Secret Manager is disabled on
Starter Tier — route upgrade requests to `add-billing` Mode A.

## 1. Create or Version a Secret

Prefer streaming secret material via newline-free stdin (`--data-file=-`) so no
secret file is written to disk. Never pass secret literals in CLI arguments;
avoid `echo` (adds a trailing newline) and empty stdin (creates 0 versions). If
a temporary file outside the project directory is needed (in `/tmp`, never
inside the workspace bundled by `--source .`), wrap `mktemp` and
`trap 'rm -f "${FILE}"' EXIT` in an isolated subshell so cleanup runs
immediately even on command failure without altering session traps.

Create a secret or add a new version via stdin or a subshell-scoped temp file:

```bash
# Preferred: stream newline-free secret material via stdin:
gcloud secrets create <SECRET_NAME> --project="${PROJECT_ID}" --data-file=- --quiet
# Or add a new version to an existing secret:
gcloud secrets versions add <SECRET_NAME> --project="${PROJECT_ID}" --data-file=- --quiet

# Temp-file fallback (isolated subshell ensures immediate cleanup):
(
  FILE=$(mktemp)
  trap 'rm -f "${FILE}"' EXIT
  # Write newline-free secret material to "${FILE}", then upload:
  gcloud secrets create <SECRET_NAME> --project="${PROJECT_ID}" --data-file="${FILE}" --quiet
)
```

## 2. Grant Runtime Service Account Access

Grant `roles/secretmanager.secretAccessor` to the Cloud Run runtime service
account:

```bash
gcloud secrets add-iam-policy-binding <SECRET_NAME> \
  --project="${PROJECT_ID}" \
  --member=serviceAccount:<RUNTIME_SA> \
  --role=roles/secretmanager.secretAccessor \
  --quiet
```

## 3. Mount, Rotate, or Migrate Secrets

-   **Mount secrets**: Pass `--set-secrets=ENV_VAR=SECRET_NAME:latest`
    (comma-separated for multiple secrets).
-   **Add or rotate alongside existing secrets**: Use
    `--update-secrets=ENV_VAR=SECRET_NAME:latest` (`--set-secrets` replaces all
    currently mounted secrets).
-   **Migrate an existing literal env var to a secret** (`deploy` or
    `services update`): Combine `--remove-env-vars=ENV_VAR` with `--set-secrets`
    or `--update-secrets` (and optionally `--update-env-vars`) to avoid
    `ConfigurationError`. Never combine `--remove-env-vars` with mutually
    exclusive `--set-env-vars`.
