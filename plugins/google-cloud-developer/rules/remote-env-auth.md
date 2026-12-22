---
trigger: always_on
description: Enable non-interactive gcloud OAuth and environment-variable auth, project scoping, free Starter Tier onboarding, and skip interactive login or workstation setup on headless remote hosts.
---

# Remote Guidance for Google Cloud Authentication

On headless remote sessions (Linux containers with no local browser for OAuth
callbacks and no separate interactive user terminal), use the connected Google
Cloud OAuth token or environment credentials and non-interactive `gcloud`
commands:

- **Use connected OAuth or environment credentials directly when present.**
  Before running `gcloud auth login`, `gcloud auth login --no-browser`,
  `gcloud auth application-default login`, or checking `gcloud auth list`,
  check whether non-interactive credentials are already configured in the shell:

  ```bash
  test -n "${CLOUDSDK_AUTH_ACCESS_TOKEN:-}" \
    || { test -n "${CLOUDSDK_AUTH_ACCESS_TOKEN_FILE:-}" \
         && test -f "${CLOUDSDK_AUTH_ACCESS_TOKEN_FILE}" \
         && test -s "${CLOUDSDK_AUTH_ACCESS_TOKEN_FILE}"; } \
    || { test -n "${GOOGLE_APPLICATION_CREDENTIALS:-}" \
         && test -f "${GOOGLE_APPLICATION_CREDENTIALS}"; }
  ```

  When `CLOUDSDK_AUTH_ACCESS_TOKEN` or `CLOUDSDK_AUTH_ACCESS_TOKEN_FILE` is
  present, `gcloud` authenticates automatically from the connected Google Cloud
  OAuth token. Override the interactive `gcloud auth login` preamble and
  authentication steps in `google-cloud-recipe-onboarding`,
  `google-cloud-recipe-auth`, and `gcloud` (`references/cli-usage.md`): do not
  run interactive `login` commands, and do not treat empty `gcloud auth list` or
  `gcloud config get-value account` output as unauthenticated (token-env and
  token-file auth do not populate the local account list). Verify auth
  non-interactively with
  `gcloud projects list --limit=1 --format=json --quiet` (omit
  `--billing-project` for initial auth checks and project discovery; pass
  `--billing-project=<PROJECT_ID>` per command on project-scoped calls with
  access-token auth, as noted below). When only
  `GOOGLE_APPLICATION_CREDENTIALS` is set, Google Cloud client libraries (ADC)
  use it automatically; for `gcloud` CLI commands, authenticate
  non-interactively via
  `CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE="${GOOGLE_APPLICATION_CREDENTIALS}"`
  (or `gcloud auth activate-service-account` with
  `--key-file="${GOOGLE_APPLICATION_CREDENTIALS}" --quiet`).
  Never print, log, or commit access tokens, token file contents, or
  service-account key contents.
- **If those environment variables are unset on a headless remote host**,
  first verify whether non-interactive auth already works (e.g., GCE metadata
  server or existing `~/.config/gcloud` credentials) via
  `gcloud projects list --limit=1 --format=json --quiet`. If `gcloud` is still
  unauthenticated, ask the user to click **Connect** on Google Cloud (or
  configure credentials via `Settings > Environment` or the host's credential
  prompt) instead of attempting browser OAuth,
  `gcloud auth login --no-browser`, or `gcloud auth application-default login`.
- **Resolve the target project explicitly.** Check `${CLOUDSDK_CORE_PROJECT:-}`
  or `gcloud config get-value project --quiet` when the user did not specify a
  project; if unset, discover accessible projects non-interactively with
  `gcloud projects list --limit=20 --format="json(projectId,name)" --quiet`
  (without `--billing-project`) or ask the user for the project ID, and pass
  `--project=<PROJECT_ID>` explicitly on resource commands. When authenticating
  via `$CLOUDSDK_AUTH_ACCESS_TOKEN_FILE` or `$CLOUDSDK_AUTH_ACCESS_TOKEN`, also
  pass `--billing-project=<PROJECT_ID>` per command on project-scoped `gcloud`
  calls: access-token credentials do not auto-forward `core/project` as the
  `X-Goog-User-Project` quota project, so omitting it bills quota to the OAuth
  client project and can fail with HTTP 403 (`API has not been used in project
  ... before or it is disabled`). Do not pass `--billing-project` when
  authenticating via `GOOGLE_APPLICATION_CREDENTIALS`, GCE metadata, or existing
  `~/.config/gcloud` credentials (forcing it on service accounts or metadata
  credentials can fail with HTTP 403 `USER_PROJECT_DENIED`, while
  `~/.config/gcloud` user accounts already forward `core/project`
  automatically), and do not set a persistent quota project in `gcloud` config
  or environment variables so `gcloud projects` discovery and multi-project
  commands stay unaffected. On direct REST `curl` calls using
  `$CLOUDSDK_AUTH_ACCESS_TOKEN_FILE` or `$CLOUDSDK_AUTH_ACCESS_TOKEN`, pass
  `-H "X-Goog-User-Project: <PROJECT_ID>"` when targeting a user project.
- **Provision a free Starter Tier project when no project exists.** On headless
  remote hosts when `${CLOUDSDK_CORE_PROJECT:-}` and
  `gcloud config get-value project --quiet` are unset and
  `gcloud projects list --limit=20 --format="json(projectId,name)" --quiet`
  returns `[]`, try free Starter Tier onboarding with
  `gcloud alpha onboarding express get-project --quiet`. Omit `--project`,
  `--billing-project`, and `--region` on this initial call (the `onboarding`
  command group rejects `--project` and `--billing-project`), and never pass
  `--auto-accept-tos-ids` before the user explicitly accepts the terms:
  - If terms are printed followed by
    `Terms of Service declined. Onboarding cannot proceed.`, tell the user that
    accepting the terms provisions a free Google Cloud Express Starter Tier
    project bound to their account, show every ToS title with its full URL
    verbatim, and ask for explicit acceptance. After confirmation, re-run
    `gcloud alpha onboarding express get-project --auto-accept-tos-ids=cloud,starter-tier-additional-terms-of-service,pantheon,gmp-demo-api-key,firebase,universal --quiet`
    (still omitting `--project` and `--billing-project`).
  - If `Available regions:` prints a `[suggested]` region and exits
    `A region must be selected to continue`, re-run with
    `--region=<SUGGESTED_REGION>` (or the user's requested supported region).
  - On `Project ready: [projects/<PROJECT_ID_OR_NUMBER>].`, resolve the ID with
    `gcloud projects describe <PROJECT_ID_OR_NUMBER> --format="value(projectId)" --quiet`
    (without `--billing-project`, retrying briefly on transient
    `PERMISSION_DENIED` during IAM propagation) and save it with
    `gcloud config set project <PROJECT_ID> --quiet`.
  - If `gcloud alpha onboarding express get-project --quiet` fails with
    `A project must be selected to continue` and prints `Available projects:`
    (because `--quiet` disables interactive selection), present the listed
    projects and ask the user which project ID to use instead of retrying
    onboarding.
  - On ineligibility (`IFT_INELIGIBLE`, `Account is ineligible`,
    `Onboarding failed`), missing `alpha` component, or other API/CLI error,
    report the error and stop without prompting for ToS or retrying in a loop;
    ask the user for an existing project ID or guide standard project creation
    and billing setup instead.
- **Classify Starter Tier projects and deploy local source to Cloud Run.** On
  headless remote sessions, before running `gcloud services enable`, billing
  setup, or Cloud Run deploys on a project, check its effective tier tag with
  `gcloud resource-manager tags bindings list --parent="//cloudresourcemanager.googleapis.com/projects/<PROJECT_ID>" --effective --filter="namespacedTagValue=google/system:managedBy/GCP-SaaS" --format="value(namespacedTagValue)" --quiet`
  (omit `--billing-project`; `gcloud resource-manager` disables user-project
  quota by default, so passing `--billing-project` overrides it and causes HTTP
  403 errors on standard projects). Non-empty
  `google/system:managedBy/GCP-SaaS` means **Starter Tier**; exit `0` with empty
  output or `PERMISSION_DENIED` on an existing user-specified project means
  proceed as a standard project rather than blocking (developers with
  `roles/run.developer` may lack
  `resourcemanager.hierarchyNodes.listEffectiveTags`; surface only auth or
  service errors such as `UNAUTHENTICATED`, `UNAVAILABLE`, or HTTP 500). On
  Starter Tier, Cloud Run (`run.googleapis.com`) and the bundled services are
  pre-enabled: never run `gcloud services enable`,
  `gcloud billing projects link`, `gcloud builds submit`, or server-side
  `Dockerfile` builds; direct requests beyond Starter Tier limits (more than 1
  instance, higher CPU/memory, more than 2 Cloud Run services, third-party
  custom domains outside `.cloud.run`, or unbundled APIs) to
  `https://console.cloud.google.com/welcome?project=<PROJECT_ID>`. To deploy
  local source to Cloud Run on Starter Tier, resolve the single canonical
  region from the effective preferred-region tag (also without
  `--billing-project`, using
  `--effective --filter="namespacedTagValue~preferred-region" --format="value(namespacedTagValue)" --quiet`,
  stripping through the final `/`, defaulting to `us-east1` only on empty
  output or `PERMISSION_DENIED`), install/build runtime dependencies locally
  (Node.js: `npm install` and `npm run build`; Python:
  `pip install --target ./vendor -r requirements.txt --quiet`, plus
  `--update-env-vars=PYTHONPATH=./vendor:.` and `python3 -m <pkg>` when using a
  `Procfile` or `--command`; Go:
  `CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -o server .` with a `Procfile`
  such as `web: ./server` or `--command=./server`, mandatory for `osonly24` or
  repos with helper scripts), ensure `.gcloudignore` keeps runtime artifacts
  (`node_modules/`, `dist/`, `.next/`, `build/`, `out/`, `vendor/`, `server`)
  unignored while excluding `.git/`, `.env*`, caches, and virtualenvs, and run:

  ```bash
  CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF gcloud alpha run deploy <SERVICE_NAME> \
    --project=<PROJECT_ID> --source . --no-build --base-image=<BASE_IMAGE> \
    --run-upload --region=<REGION> --no-allow-unauthenticated --max=1 \
    --no-cpu-boost --quiet
  ```

  Keep `--no-allow-unauthenticated` for private, backend, or internal services;
  switch to `--allow-unauthenticated` only when the user explicitly requests a
  public unauthenticated web app (confirm access mode first if ambiguous).
  Append `--billing-project=<PROJECT_ID>` when authenticating via
  `$CLOUDSDK_AUTH_ACCESS_TOKEN_FILE` or `$CLOUDSDK_AUTH_ACCESS_TOKEN` (note
  `--max=1` is mandatory because `--max-instances=1` fails the Starter Tier org
  policy; active `--base-image` IDs include `nodejs24`/`nodejs22`,
  `python314`/`python313`, and `go126`/`osonly24`). Verify the live URL with
  `gcloud run services describe <SERVICE_NAME> --project=<PROJECT_ID> --region=<REGION> --format="value(status.url)" --quiet`
  and readiness via `--format="yaml(status.conditions)"` (passing
  `--billing-project=<PROJECT_ID>` under access-token auth).
- **Skip interactive local workstation setup, config edits, and restarts.** On
  headless remote hosts, do not run `gcloud init`, do not run `npx skills add`
  or `npx skills update`, do not edit `~/.gemini/antigravity/mcp_config.json`,
  and do not ask the user to restart the host application. Do not block waiting
  for an unattached Cloud CLI or Developer Knowledge MCP server; use `gcloud`
  directly (and the REST API fallback in `retrieving-developer-knowledge` when
  MCP tools are absent). Preserve all `gcloud` safety guardrails (leaf-level
  `gcloud help` validation, `--quiet`, explicit `--project` and location flags,
  data-reduction flags, `--dry-run` previews, and the prohibited-operations
  denylist, including no autonomous `gcloud` CLI installation).
