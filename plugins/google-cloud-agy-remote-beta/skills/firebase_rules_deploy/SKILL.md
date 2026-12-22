---
name: firebase-rules-deploy
description: Secures a Firestore database by releasing reviewed security rules with gcloud after they score at least 4 on the firebase-score-rules rubric, and confirms the active ruleset. Use when publishing or updating Firestore access control rules for an app. Don't use for authoring or editing firestore.rules (use the firebase-write-rules skill), scoring rules security without deploying (use the firebase-score-rules skill), or deploying application services to Cloud Run (use the cloud-run-deploy skill).
---

# Deploy Firestore Rules

## Prerequisites

`security-rules` commands require `gcloud alpha`:

-   Run `gcloud alpha firebase security-rules release` directly (`gcloud alpha`
    is preinstalled on remote hosts, and Linux package managers such as APT and
    DNF bundle it).
-   Never run `gcloud components install` on package-managed installs (APT, DNF)
    or remote hosts where autonomous CLI installation is prohibited.

## Pre-Deployment Security Gate

Before releasing a local rules file (`--source`):

1.  **Score the rules.** Score `firestore.rules` with the `firebase-score-rules`
    rubric via the read-only `firebase-rules-auditor` sub-agent (or yourself if
    unable to spawn one) and state the score. No hook warning is not a security
    score: the guard hook only catches wildcard allow-all and unauthenticated
    writes.
2.  **Remediate before releasing.** Do not release rules scoring below 4 or
    letting any signed-in user update or delete others' documents. Rewrite with
    the `firebase-write-rules` skill first:
    -   No app code or stated access model: use `firebase-write-rules` Phase-1
        step 3 content-owner-only access (`match /users/{userId}` and nested
        `match /{document=**}` only when `request.auth.uid == userId`; deny all
        other paths).
    -   Headers or data models describe access: bind each operation to caller
        identity (owner, creator, assignee, or role).
    -   Re-score and release only once score is at least 4.
3.  **Resolve `<database_id>` when omitted.** First check
    `./firebase-applet-config.json` (`firestoreDatabaseId`), verifying that the
    file's `projectId` matches `<project_id>`. Ignore mismatched local config
    files. Only if `./firebase-applet-config.json` does not supply a matching
    `<database_id>`, run `gcloud firestore databases list --project=<project_id>
    --limit=20 --format="value(name)" --quiet` (do not run it speculatively or
    once a matching local file provides `<database_id>`), using the segment
    after `/databases/` if one database is returned (if multiple, ask the user
    which to target; if none, report that no database exists yet and load
    `firebase-integration` only if the user asks to create one). Do not load
    `firebase-integration` for rules deployment or database lookup.
4.  **Guard against overwriting another app's rules.** Skip this check if you
    just created `<database_id>` in this session. Otherwise, when releasing to a
    pre-existing database (especially a shared database or one not bound to this
    workspace in `firebase-applet-config.json`), inspect the active release
    first:

    ```bash
    gcloud alpha firebase security-rules get "cloud.firestore/<database_id>" \
      --project=<project_id> --quiet
    ```

    -   If `security-rules get` exits 1 with `Requested entity was not found.`
        (404), no active release exists yet — proceed with release. Do **not**
        treat permission denied (`"The caller does not have permission"` /
        `PERMISSION_DENIED`), `SERVICE_DISABLED`, or missing `alpha` as "no
        active release" — stop and surface the error instead.
    -   If it returns a `rulesetName`, fetch its source (`--ruleset` accepts
        either the full `projects/.../rulesets/...` `rulesetName` or its
        trailing ID):

        ```bash
        gcloud alpha firebase security-rules get "<ruleset_name_or_id>" \
          --ruleset --project=<project_id> --quiet
        ```

        If this `--ruleset` call fails or returns no rules source, **stop before
        running `release`** and surface the error rather than overwriting an
        active release whose rules could not be read.

    -   If the returned source protects collections absent from the local
        `firestore.rules` (indicating another app uses this database), **stop
        before running `release`**, warn the user that releasing would overwrite
        the existing app's rules, and ask whether to:

        -   Create a dedicated Firestore database for this app via
            `firebase-integration` instead.
        -   Merge and preserve the existing collections' rules if sharing
            intentionally.
        -   Replace the rules anyway.

    -   If the active ruleset covers the same app's collections (or default
        boilerplate), proceed with release.

## Deploy Security Rules

Once rules score at least 4, release them with `gcloud` (never
`firebase deploy`):

```bash
gcloud alpha firebase security-rules release "cloud.firestore/<database_id>" \
  --source=firestore.rules \
  --project=<project_id> \
  --quiet
```

-   `<release_name>` (positional): `"cloud.firestore/<database_id>"` (e.g.
    `"cloud.firestore/(default)"` or `"cloud.firestore/hellodatabase"`). Quote
    it so parentheses in `(default)` avoid bash syntax errors.
-   `--source` / `--ruleset` (mutually exclusive): local rules file (e.g.
    `firestore.rules`) or existing ruleset name.
-   `--project`: GCP project ID.
-   `--billing-project`: Optional billing project for API requests (overrides
    `billing/quota_project`; defaults to `--project`).

## Handling Insecure Rules Hook Warnings

`firebase_rules_deploy_guard.py` scores rules from 5 (-3 for wildcard allow-all
`allow ...: if true;`, -2 for unauthenticated writes
`allow write: if request.auth == null`). Below 4, it triggers a `force_ask`
confirmation warning.

If it fires: acknowledge it, remediate `firestore.rules` per the gate above,
re-score, and release the fixed file. Never propose deploying insecure rules
yourself. If the user explicitly insists on proceeding, they may accept the
prompt and you may release the file unchanged.
