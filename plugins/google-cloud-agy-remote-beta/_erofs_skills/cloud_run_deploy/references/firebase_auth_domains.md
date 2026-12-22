# Firebase Auth Authorized Domains for Cloud Run

Applies only to Firebase Auth apps using **Google Sign-In**. Do **not** run
`gcloud alpha firebase auth providers enable` on Email/Password-only or
Anonymous-only apps without explicit user confirmation (the command enables
Google Sign-In). For custom OAuth clients using `--client-id`, direct the user
to add the deployed domain in the Firebase Console instead.

For Google Sign-In apps, ensure all deployed Cloud Run URLs and any attached
`<subdomain>.cloud.run` custom domains are authorized before presenting the live
URL.

## 1. Check Existing Authorized Domains

Run `gcloud alpha firebase auth domains list` (`firebase-integration` Step 5).
If all deployed URLs and attached custom domains are already listed, skip
`providers enable`.

## 2. Authorize Deployed URLs and Custom Domains

```bash
PROJECT_ID=$(gcloud config get project --quiet)
SERVICE_URLS=$(gcloud run services describe <SERVICE_NAME> \
  --project="${PROJECT_ID}" \
  --region=<REGION> \
  --format='value(metadata.annotations."run.googleapis.com/urls")' \
  --quiet \
  | tr -d '[]" ')
if [ -z "${SERVICE_URLS}" ]; then
  SERVICE_URLS="${SERVICE_URL:-$(gcloud run services describe <SERVICE_NAME> \
    --project="${PROJECT_ID}" \
    --region=<REGION> \
    --format="value(status.url)" \
    --quiet)}"
fi
: "${SERVICE_URLS:?failed to resolve Cloud Run URLs for <SERVICE_NAME>}"
# Empty stdout means zero custom domains are mapped.
for DOMAIN in $(gcloud alpha run domain-mappings list \
  --project="${PROJECT_ID}" \
  --region=<REGION> \
  --filter="spec.routeName=<SERVICE_NAME>" \
  --format="value(metadata.name)" \
  --limit=50 \
  --quiet); do
  SERVICE_URLS="${SERVICE_URLS:+${SERVICE_URLS},}https://${DOMAIN}"
done

gcloud alpha firebase auth providers enable \
  --project="${PROJECT_ID}" \
  --app="<APP_ID>" \
  --display-name="<APP_NAME>" \
  --support-email="${SUPPORT_EMAIL:-$(gcloud config get account --quiet)}" \
  --redirect-uris="${SERVICE_URLS:+${SERVICE_URLS},}http://localhost" \
  --quiet
```

If domains were newly added, inform the user that Google Sign-In redirect domain
propagation can take up to a minute, and present the live URL immediately
without sleeping.
