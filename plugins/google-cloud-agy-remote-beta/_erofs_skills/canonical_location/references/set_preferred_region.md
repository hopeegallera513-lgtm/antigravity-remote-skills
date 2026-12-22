# Set `gcp-preferred-region` Tag

Run only when the user asks to change it and has tag admin permissions (if
`create`/`delete` is denied, stop and use the effective value or `us-east1`).

Each tag key allows **one** value per resource: delete any direct binding before
creating a new one, using the project **number** (not project ID):

```bash
PROJECT_ID="${PROJECT_ID:-$(gcloud config get project --quiet 2>/dev/null)}"
PROJECT_NUMBER=$(gcloud projects describe "${PROJECT_ID}" --format="value(projectNumber)" --quiet)
PARENT="//cloudresourcemanager.googleapis.com/projects/${PROJECT_NUMBER}"

EXISTING=$(gcloud resource-manager tags bindings list --parent="${PARENT}" --effective \
  --filter="namespacedTagValue~gcp-preferred-region AND inherited=false" \
  --format="value(namespacedTagValue)" --quiet)
if [[ -n "${EXISTING}" ]]; then
  gcloud resource-manager tags bindings delete --parent="${PARENT}" --tag-value="${EXISTING}" --quiet
fi

# {parent_namespace}: org ID or namespace (e.g. 1234567890); {location}: e.g. us-east4
gcloud resource-manager tags bindings create --parent="${PARENT}" \
  --tag-value="{parent_namespace}/gcp-preferred-region/{location}" --quiet
```
