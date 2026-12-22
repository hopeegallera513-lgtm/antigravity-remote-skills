---
name: deploy-app
description: Deploy full-stack web apps to Cloud Run, map free .cloud.run custom domains, and configure Firestore and Firebase Auth Google Sign-In using gcloud alpha.
---

# Deploy a Full-Stack App with Antigravity Apps

Use this skill to ship a web app or API to Google Cloud Run, attach a clean `.cloud.run` domain, and wire Firestore + Firebase Auth Google Sign-In.

## 1. Pre-Deployment Checklist

- Confirm the target `PROJECT_ID` (use the `manage-project` skill if unset).
- Ensure the server binds to `0.0.0.0:${PORT:-8080}`.
- Add a `.gcloudignore` excluding `.git/`, `.env*`, and dev/build caches. When deploying with `--no-build` (required on Starter Tier), **keep runtime dependencies such as `node_modules/` unignored** so the uploaded directory runs directly without a server-side build.
- Never hardcode secrets or service-account keys in source files.

## 2. Deploy to Cloud Run (`gcloud alpha`)

On **free Starter Tier** projects, always use direct prebuilt upload (`--no-build --base-image=<BASE_IMAGE> --run-upload`) with `--max=1 --no-cpu-boost` (bare `--source .` triggers Cloud Build/GCS staging and fails with `403`, and omitting `--max=1` or `--no-cpu-boost` violates Starter Tier org policies):

```bash
CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF gcloud alpha run deploy "${SERVICE_NAME}" \
  --source . \
  --no-build \
  --base-image="${BASE_IMAGE}" \
  --run-upload \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --allow-unauthenticated \
  --max=1 \
  --no-cpu-boost \
  --quiet
```

On **standard billed GCP projects**, omit `--max=1 --no-cpu-boost` (or use `--source .` without `--no-build` when a server-side Dockerfile/buildpack build is needed).

Record the live service URL returned by Cloud Run.

## 3. Map a Free `.cloud.run` Domain (Optional)

Map a memorable subdomain (6–63 lowercase letters, numbers, or hyphens) directly to the service:

```bash
gcloud alpha run domain-mappings create \
  --service="${SERVICE_NAME}" \
  --domain="${SUBDOMAIN}.cloud.run" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --quiet
```

Users can also map `.cloud.run` domains interactively from the **Apps** sidecar.

## 4. Firebase Auth (Google Sign-In) & Firestore

When the app needs user login or persistent database storage:

1. **Web App & SDK config:**
   ```bash
   gcloud alpha firebase apps list --platform=web --project="${PROJECT_ID}" --billing-project="${PROJECT_ID}" --format=json --quiet
   ```
   Create one if absent with `gcloud alpha firebase apps create --platform=web --display-name="${APP_NAME}" --project="${PROJECT_ID}" --billing-project="${PROJECT_ID}" --quiet`, then fetch its Web SDK config via `gcloud alpha firebase apps sdk-config "${APP_ID}" --project="${PROJECT_ID}" --billing-project="${PROJECT_ID}" --quiet`.
2. **Enable Google Sign-In & authorize every live URL (including `.cloud.run`):**
   ```bash
   gcloud alpha firebase auth providers enable \
     --project="${PROJECT_ID}" \
     --billing-project="${PROJECT_ID}" \
     --app="${APP_ID}" \
     --display-name="${APP_NAME}" \
     --support-email="${ACCOUNT_EMAIL}" \
     --redirect-uris="https://${SERVICE_HOST},https://${SUBDOMAIN}.cloud.run,http://localhost" \
     --quiet
   ```
3. **Firestore security rules:** Never deploy `allow read, write: if true`. Scope reads/writes to `request.auth != null && request.auth.uid == ...` and deploy via `gcloud alpha firebase security-rules release "cloud.firestore/${DATABASE_ID}" --source=firestore.rules --project="${PROJECT_ID}" --billing-project="${PROJECT_ID}" --quiet` (use a named database on free Starter Tier projects; use `(default)` only on standard billed projects with the default database).

## 5. Verify Live App

Verify the live HTTPS URL returns HTTP 200 and remind the user they can monitor apps, domains, traffic, and billing upgrades live in the **Apps** sidecar.
