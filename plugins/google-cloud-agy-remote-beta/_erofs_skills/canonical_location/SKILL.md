---
name: canonical-location
description: >-
  Determines or configures the canonical cloud region for Google Cloud and
  Firebase resources using the GCP Resource Manager semantic tag
  gcp-preferred-region. Use when choosing the region for Cloud Run, Cloud
  Functions, Firestore databases, or Cloud SQL, discovering a project's
  effective preferred region, or setting or replacing a project's canonical
  location tag. Don't use for non-GCP clouds, client-side geolocation, or IAM
  policies.
---

# Canonical Location (`gcp-preferred-region`)

## Get the region

Read the project's **effective** tag (inherited from folder/org unless
overridden):

```bash
if [ -z "${PROJECT_ID:-}" ]; then PROJECT_ID=$(gcloud config get project --quiet); fi && \
[ -n "${PROJECT_ID}" ] && \
TAG=$(gcloud resource-manager tags bindings list \
  --parent="//cloudresourcemanager.googleapis.com/projects/${PROJECT_ID}" \
  --effective --filter="namespacedTagValue~preferred-region" \
  --format="value(namespacedTagValue)" --quiet) && \
TAG_REGION="${TAG##*/}"  # "google/system:ai-builder-preferred-region/us-east1" -> "us-east1"
```

-   `--effective` returns `EffectiveTag` objects: filter/format on
    `namespacedTagValue` (not `tagValueNamespacedName`). Use `~preferred-region`
    (matches `system:ai-builder-preferred-region` and `gcp-preferred-region`;
    `:*preferred-region*` fails with `At most one * expected`).
-   **Query once per project**: Run this lookup before the first regional
    resource (never assume the tag is absent) and reuse `REGION` for all later
    resources in that project; re-run only after switching projects or changing
    the tag.
-   **Fail-closed errors**: Treat `TAG_REGION` as unset (and resolve via Rule 1)
    **only** when `PROJECT_ID` is non-empty and the command exits `0` with empty
    output or fails with `PERMISSION_DENIED`
    (`resourcemanager.hierarchyNodes.listEffectiveTags`, common on Starter
    Tier); do not retry, drop `--effective`, query tag keys, inspect IAM, or ask
    for permissions. If `PROJECT_ID` is empty (resolve via `get-project` first)
    or any other error occurs (`UNAUTHENTICATED`, `INVALID_ARGUMENT`,
    `UNAVAILABLE`, `500`, `DEADLINE_EXCEEDED`, disabled API, network), do
    **not** fall back to `us-east1` — stop and surface the error.

## Rules for every project

1.  **One region.** Put all resources (Cloud Run, Firestore, etc.) in one
    canonical region; never split across a secondary region. Check
    `starter-tier-state` only when deciding on a user-requested deployment
    region (not when setting the tag itself) and Starter Tier vs. `BYOP` mode is
    unknown:
    -   **Starter Tier**: Use `TAG_REGION`, or `us-east1` if unset (enforced
        single region; never deploy to a secondary region).
    -   **`BYOP` (unestablished)**: If both `TAG_REGION` and any existing region
        are unset, honor an explicit user-requested region; else `us-east1`.
    -   **`BYOP` (established)**: If `TAG_REGION` or an existing region is set
        and the user requests another, warn and ask confirmation before changing
        it or deploying outside it.
2.  **No multi-regions.** `nam5`, `eur3`, etc. are blocked by
    `customConstraints/custom.restrictFirestoreLocations`.
3.  **Read-only tag access.** If `tags bindings create/delete` is denied, do not
    mutate tags; use the effective value or `us-east1`.
4.  **Flag names for `${REGION}`**:
    -   `--region="${REGION}"`: Cloud Run (`gcloud run services ...`,
        `gcloud alpha run deploy`, `gcloud alpha run domain-mappings ...`),
        Starter Tier onboarding
        (`gcloud alpha express projects create --region=...`).
    -   `--location="${REGION}"`: Firestore
        (`gcloud firestore databases create`), Firebase SQL Connect
        (`gcloud alpha firebase sql services create`).

## Set or replace the region

Only when asked to set or replace the tag (no `starter-tier-state` check
needed): follow
[`references/set_preferred_region.md`](references/set_preferred_region.md)
(delete any direct binding using the project **number**, then create
`{namespace}/gcp-preferred-region/{location}`).
