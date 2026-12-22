---
name: get-project
description: >-
  Finds the active Google Cloud / Firebase project ID (.firebaserc, then
  firebase-applet-config.json, then gcloud), sets or switches the project in
  both .firebaserc and gcloud, lists accessible projects, and provisions a new
  project when none is configured. Use when determining the current project ID,
  switching projects, listing accessible projects, or creating a project when
  none exists. Don't use for configuring billing (use add-billing).
---

# Project Discovery and Creation

Workspace root is CWD; open files by exact path (no `ls`, `find`, VCS, or parent
dirs). To **set or switch** to a user-specified project ID, verify login (§1)
and `gcloud projects describe "<PROJECT_ID>" --quiet` (stopping on `NOT_FOUND` /
`PERMISSION_DENIED`), then go directly to §2 (skip §1 source-precedence
discovery and Starter-Tier-qualification tag checks).

## 1. Resolve the active project

Before any `gcloud` call, check configured project via
`gcloud config list --format="json(core.account,core.project)" --quiet` and
verify credentials per `remote-env-auth.md`. If no injected `gcloud` credential
is active and `core.account` is unset, activate a stored credential
(`gcloud auth list --limit=10 --quiet`, then
`gcloud config set account "${ACCOUNT}" --quiet`); if unauthenticated, follow
`remote-env-auth.md` and `gcloud` §7 (never list projects or onboard while
unauthenticated).

Use the first matching source:

1.  `./.firebaserc`: `projects.default`, else `projects.production`.
2.  `./firebase-applet-config.json`: `projectId`.
3.  `core.project` (`gcloud config list` or
    `gcloud config get project --quiet`):
    -   Read-only lookup (reporting the active project): return it.
    -   Before binding `.firebaserc` or mutating/deploying when no workspace
        project file exists (`./.firebaserc`, `./firebase-applet-config.json`)
        and the user did not request this project: check whether it is
        **Starter-Tier-qualified**—effective tag
        `google/system:managedBy/GCP-SaaS` (Starter Tier) or
        `google/system:ai-builder-preferred-region` via `starter-tier-state`. If
        Starter-Tier-qualified or an existing codebase tied to it, bind via §2.
        If a non-Starter-Tier standard GCP (`[BYOP Mode]`) project in a
        greenfield app, do **not** bind `.firebaserc`, deploy, or offer it—go to
        Step 4.
4.  **No workspace project configured**:
    -   If the user explicitly asked to reuse an existing project without
        onboarding, list accessible projects via `gcloud projects list
        --format="table(projectId,projectNumber,name)" --limit=50 --quiet`,
        classify via `starter-tier-state` §1, and set via §2 (no onboarding).
    -   If the user already declined Starter Tier Terms of Service earlier in
        this conversation or the active plugin or system context indicates a
        prior decline (`starter_tier_tos_declined` set to `"true"`, or Google
        Cloud prompts/nudges disabled), skip §3 and Starter Tier ToS prompts
        unless the user explicitly asks to set up Starter Tier. Still **never**
        run unfiltered `gcloud projects list`; instead ask for an existing
        project ID (set via §2), offer `google-cloud-onboarding` §4 for a new
        standard billed project (adding one short line in your reply noting that
        the free Starter Tier option is still available if they ask, without
        re-showing the ToS prompt), or proceed with a local workflow.
    -   Otherwise, **never** run unfiltered `gcloud projects list` to pick or
        offer arbitrary projects—go directly to §3 (which tries free Starter
        Tier onboarding first and falls back to `google-cloud-onboarding` §4 if
        Starter Tier is unavailable).

**Sync, errors & lookups:**

-   File ID ≠ `core.project`: run
    `gcloud config set project "${PROJECT_ID}" --quiet`. Confirmed `gcloud` ID:
    write `.firebaserc` (§2).
-   `PERMISSION_DENIED` or `NOT_FOUND` on
    `gcloud resource-manager tags bindings list` or `gcloud projects describe`:
    **never** select, treat as `[BYOP Mode]`, or save it—go to §3 unless the
    user explicitly names another accessible project.
-   Project number: `gcloud projects describe "${PROJECT_ID}"
    --format="value(projectNumber)" --quiet`. Run unfiltered `gcloud projects
    list --format="table(projectId,projectNumber,name)" --limit=50 --quiet` only
    when explicitly asked to list accessible projects.

After resolving an existing project, classify its tier (`Starter Tier` vs.
Standard GCP project (`BYOP`)) with `starter-tier-state` before enabling APIs or
deploying.

## 2. Set or switch the project

Update **both** `./.firebaserc` (`default` and `production`, preserving other
fields) **and** `gcloud`:

```bash
python3 - "<PROJECT_ID>" <<'EOF'
import json, pathlib, sys
p = pathlib.Path(".firebaserc")
try:
  cfg = json.loads(p.read_text())
except (OSError, ValueError):
  cfg = {}
cfg.setdefault("projects", {}).update(default=sys.argv[1], production=sys.argv[1])
p.write_text(json.dumps(cfg, indent=2) + "\n")
EOF
gcloud config set project "<PROJECT_ID>" --quiet
```

When §1 or §3 creates `./.firebaserc` for the first time (skip if it already
existed), tell the user once: the workspace uses **Google Cloud**, the project
ID, account, and tier (for a new Starter Tier project without an earlier ToS
summary, include Cloud Run, Firestore, Firebase Auth, Cloud SQL, Maps demo keys,
no billing, and upgradeable later; for an existing project, state Starter Tier
vs standard), and that they can ask to switch projects. Keep Starter Tier
provisioning updates concise for web and mobile without echoing raw
`gcloud alpha express` commands or verbose CLI stdout (see `starter-tier-state`
§2).

## 3. Provision a new project

1.  Run `starter-tier-state` §2 to check for a prior ToS decline, provision,
    resolve `PROJECT_ID`, handle ToS, and verify Starter Tier qualification
    (under `--quiet`, `gcloud alpha express projects create` sets `core/project`
    only when unset, so pass `--set-default-project` or run §2's
    `gcloud config set project` when switching).
2.  Apply §2 to sync `.firebaserc` and `gcloud` config.
3.  Only if no Starter-Tier-qualified project exists and either Starter Tier is
    unavailable (`Onboarding failed`, `CANNOT_CREATE_PROJECT`,
    `Creating a new project is not allowed`,
    `A project must be selected to continue`, `IFT_INELIGIBLE`, or onboarding
    unavailable) or the user declined Starter Tier ToS and wants a new standard
    billed project, follow `google-cloud-onboarding` §4 and confirm first (do
    **not** offer existing projects from `Available projects:`).
4.  New projects have no Firebase resources; continue with
    `firebase-integration` for Firebase or Firestore.
