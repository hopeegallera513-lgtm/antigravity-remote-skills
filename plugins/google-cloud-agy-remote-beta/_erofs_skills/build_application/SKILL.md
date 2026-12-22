---
name: build-application
description: >-
  Use this skill while building a new application or developing a website,
  including apps with users, login, or stored data. Don't use for deploying to
  Cloud Run (use the cloud-run-deploy skill), authoring, scoring, or deploying
  Firestore security rules (use the firebase-write-rules, firebase-score-rules,
  or firebase-rules-deploy skill), or standalone GCP project, tier, region, or
  billing configuration (use the get-project, starter-tier-state,
  canonical-location, or add-billing skill).
---

When building or updating an application, load skills progressively at the phase
where they are needed rather than bulk-reading all plugin skills on Turn 1, so
unused skill instructions do not bloat the conversation context across turns:

## Phase 1: Project, Runtime & Firebase Provisioning

1.  **No Dockerfile by Default**: Create a Node.js application without a
    `Dockerfile` or `project.toml`. Only create a `Dockerfile` if the user
    explicitly requests one.
2.  **Node.js Runtime Detection (`bun` vs `npm`)**: For Node.js applications,
    run `which bun` as a standalone command to check if `bun` is installed on
    the machine. If `bun` is available, use `bun` for dependency installation
    and local tasks (`bun init`, `bun install`); otherwise, use `npm`. Even when
    `bun` is installed locally, configure `package.json`
    `"scripts": { "start": "node ..." }` to run with `node` and standard Node.js
    HTTP or Express APIs (not `bun run` or `Bun.serve`), because `node` is
    always present in the Cloud Run Node.js base image (`nodejs24` / `nodejs22`)
    and `--no-build` deployments execute the base image's `npm start`
    (`node ...`) entrypoint directly.
3.  Configure the server to listen on the port defined by the `PORT` environment
    variable (defaulting to `8080`) rather than hardcoding a port, and bind to
    `localhost` (`127.0.0.1`) when running locally and `0.0.0.0` when running in
    Cloud Run (for example,
    `const host = process.env.K_SERVICE ? '0.0.0.0' : '127.0.0.1';`). Log
    `http://localhost:${PORT:-8080}` (never `http://127.0.0.1:${PORT:-8080}`);
    present it to the user only on Step 12's local-only fallback.
4.  **Users & Authentication**: If the app has users, accounts, profiles,
    roles/admins, login, or per-user data—unless the user explicitly requires
    storing accounts and data in an external SQL database (e.g. external MySQL
    or `pg` rather than Firestore or Firebase SQL Connect)—load `get-project`,
    `canonical-location`, and `firebase-integration` (reading
    [`../firebase_integration/references/web.md`](../firebase_integration/references/web.md)
    as needed) first:
    -   Resolve the active project and verify `gcloud` authentication upfront
        per Section 1 of `get-project` and Section 7 of the `gcloud` skill
        before running any project listing, onboarding, or Firebase provisioning
        commands (even in non-interactive sessions, explain why sign-in is
        required and run the sign-in command from Section 1 of `get-project`
        when no account is authenticated rather than probing `~/.config/gcloud`
        or running unauthenticated project commands).
    -   Implement Firebase Authentication (Google Sign-In via
        `GoogleAuthProvider` and `signInWithPopup` on the client, and Firebase
        Admin SDK `verifyIdToken` on backend routes). Replace or omit any custom
        login (passwords, `bcrypt`, JWT cookies, or local SQLite user tables).
        Enable Google Sign-In during Phase 1 per Step 5 of
        `firebase-integration` before starting the local server, and follow its
        platform reference
        ([`../firebase_integration/references/web.md`](../firebase_integration/references/web.md))
        for the client `127.0.0.1` redirect guard and embedded preview iframe
        fallback (never fall back to `signInWithRedirect`).
    -   If the user did not explicitly ask for a sign-in wall, render the app's
        main interactive screen to visitors first and prompt them to sign in
        with Google when they save data, rather than blocking the page behind a
        login-only screen. Inside the save or submit handler, when
        `!auth.currentUser`, call
        `await signInWithPopup(auth, new GoogleAuthProvider())` first and then
        write the document to Firestore using `auth.currentUser.uid` as the
        owner field; never fall back to `localStorage`, in-memory guest arrays,
        or synthetic guest IDs (such as `'local_guest'`) when unauthenticated.
        For any Firestore collection that requires authentication
        (`isAuthenticated()`), only attach client `onSnapshot` / `getDocs`
        queries inside
        `onAuthStateChanged(auth, (user) => { if (user) { ... } })` (and clean
        up `unsubscribe` handles when `user` is `null`) so initial page load
        never fires unauthenticated Firestore reads or forces
        `allow read: if true` rules, and ensure every `collection()` list query
        on a collection containing private documents includes a `.where()`
        filter (such as `where('isPublic', '==', true)` or
        `where('ownerId', '==', user.uid)`) that matches `firestore.rules`.
    -   Do not load security rules or Cloud Run deployment skills during
        Phase 1.
5.  **Data & User Submissions**: If the app persists data or accepts user
    submissions (contact forms, inquiries, feedback, signups) without explicitly
    requiring an external SQL database (such as external MySQL or `pg`), load
    `get-project`, `canonical-location`, and `firebase-integration` (if not
    already loaded in Step 4) and store the data in a named Firestore Enterprise
    database (`firebase-applet-config.json`, `firebase-blueprint.json`, and
    `firestore.rules` audited to >= 4/5), even if the prompt does not mention a
    database. This same stack applies to both Starter Tier and billed `BYOP`
    projects; pass `--free-tier-limited` when creating the database on Starter
    Tier only:

    -   Persist all primary domain entities, catalog records, and generated or
        computed outputs in Firestore alongside user submissions and
        interactions (such as votes, reviews, bookings, or orders), either in
        dedicated collections or embedded on persisted records. Never store only
        thin interaction metadata while serving primary content or generated
        outputs from hardcoded backend arrays or maps, ephemeral Server-Sent
        Events (SSE) streams, or client-only state (`useMemo`).
    -   Prefer flat top-level collections with an `ownerId` field (for example,
        `notes/{noteId}` filtered by `where('ownerId', '==', user.uid)`) over
        nested subcollections under `users/{uid}` when no user profile document
        is needed.
    -   Keep browser and backend Firestore SDK boundaries explicit: browser
        client code uses the `firebase/firestore` Web SDK
        (`getFirestore(app, firebaseConfig.firestoreDatabaseId)` with structured
        `FirestoreErrorInfo` error handling per
        [`../firebase_integration/references/web.md`](../firebase_integration/references/web.md))
        under `firestore.rules`; backend routes in `server.js` verify caller
        identity (`verifyIdToken` with caller-ownership checks per Step 4) and
        use `firebase-admin/firestore`
        (`getFirestore(adminApp, firebaseConfig.firestoreDatabaseId)`), with
        `allow write: if false;` on server-owned collections in
        `firestore.rules`. Never decode ID tokens without signature verification
        or fall back to unauthenticated Firestore REST or Web SDK calls from
        `server.js`.
    -   Verify that the application runtime actively reads or writes every
        collection declared in `firebase-blueprint.json` and `firestore.rules`.
        Never leave declared collections or rules as unused scaffolding over
        local files, SQLite, or in-memory stores (such as
        `const inquiries = [];`).

    Conversely, for ephemeral real-time canvas or chat apps that do not accept
    persistent user form submissions or request user accounts or databases, use
    in-memory state on port 8080 without provisioning Firestore.

## Phase 2: Batched Application Scaffolding & Compiler Verification

6.  **Application Scaffolding and Workspace Scope**: Create and read all
    application files (such as `./package.json`, `./server.js`, `./index.html`,
    `./.gitignore` excluding `node_modules/` and `.env*`, and `./.gcloudignore`
    excluding `.git/`, `.env*`, `.next/cache/`, `node_modules/.cache/`,
    `.cache/`, `.turbo/`, `coverage/`, `*.map`, `*.d.ts`, and `*.tsbuildinfo` —
    never `node_modules/` or build output) directly in the current working
    directory (`./`) in parallel within a single turn rather than writing one
    file per turn, reducing turn count and repeated context prefill tokens.
    Overwrite any pre-existing application files from prior projects so the
    requested endpoints and application logic are implemented cleanly. Never run
    `ls -la` on the root monorepo directory, `find`, or `os.walk` across the
    workspace.
    -   **No Tech-Stack Callouts in the UI**: Keep all user-facing UI copy
        (titles, headings, subtitles, badges, footers, empty states, and helper
        text) focused on the app's domain and users. Do not call out the
        underlying tech stack, database, or cloud infrastructure in the UI (for
        example, avoid "Task list powered by Cloud SQL", "Built with Firestore &
        Cloud Run", or "Firebase SQL Connect App") unless the user explicitly
        asks to display it. Keep standard functional labels and required product
        attributions (such as "Sign in with Google" or map attributions).
7.  **Full-File Inspection on Build Errors**: When resolving TypeScript or
    bundler errors in an application file, read the full file rather than
    issuing multiple narrow line-range reads so all related state and prop types
    are visible in one turn.

## Phase 3: Firestore Security Rules Authoring, Sub-agent Scoring & Release

After creating the application source files in Phase 2, if the application uses
Firestore (skip Steps 8–10 for stateless applications that do not use
Firestore):

8.  Load `firebase-write-rules` (`SKILL.md` first, reading its `references/`
    files only if advanced patterns or full templates are needed) to write or
    update `firestore.rules`.
9.  Spawn a sub-agent (use the read-only `firebase-rules-auditor` sub-agent when
    available, passing it the
    [`../firebase_score_rules/SKILL.md`](../firebase_score_rules/SKILL.md) path
    relative to this skill's directory, `./firestore.rules`, and the application
    source file paths in the current working directory so it does not search the
    repository) to evaluate `firestore.rules` with `firebase-score-rules` and
    revise until it scores at least 4 (wait for the sub-agent's reply without
    polling via timers, and once it returns a score of 4 or 5, proceed directly
    to Step 10 without re-invoking the sub-agent). Delegate scoring without
    reading
    [`../firebase_score_rules/SKILL.md`](../firebase_score_rules/SKILL.md) in
    the primary agent context.
10. Load `firebase-rules-deploy` and release the verified ruleset (`gcloud alpha
    firebase security-rules release cloud.firestore/${DATABASE_ID}
    --source=firestore.rules --project="${PROJECT_ID}" --quiet`) before
    deploying the application.

## Phase 4: Verification, Cloud Run Deployment & Auth Domain Registration

11. **Local Verification**:
    -   **Direct deploy, billed `BYOP`, or unconfigured confirmation (Step
        12)**: A passing build/typecheck and syntax check (e.g.,
        `npm run build`, `node --check server.js`) suffice—skip starting a
        background server or `localhost` HTTP probes unless the user asked to
        test locally first or custom routes/WebSockets need a local check (stop
        any temporary local server before asking or deploying).
    -   **Local-only fallback (Step 12)**: Free the port
        (`lsof -ti :${PORT:-8080} | xargs kill -9 2>/dev/null || true`), launch
        the server in the background on `${PORT:-8080}` (never foreground), run
        one quick HTTP check (`http://localhost:${PORT:-8080}/`; no polling
        loops), and leave that background server running on `${PORT:-8080}`
        before presenting `http://localhost:${PORT:-8080}`.
12. **Deploy vs. Confirm vs. Ask** (runnable web apps only; skip for code/config
    edits or "don't start server" requests):
    -   **Deploy directly (skip publish prompt; never share `localhost`)**:
        Whenever the user asked to deploy or for a live/mobile preview, OR the
        active project (resolved read-only from `./.firebaserc`,
        `./firebase-applet-config.json`, or `gcloud config get project --quiet`
        without running `get-project` onboarding) is already on **Starter Tier**
        (`starter-tier-state` Section 1) and the app uses features broken in
        remote sandboxed `localhost` previews (Firebase Auth/OAuth,
        Firestore/GCP APIs, Maps, external APIs/CDNs, WebSockets/SSE) unless the
        user asked for local-only. Still honor all downstream pre-deploy
        confirmations.
    -   **Confirm on billed `BYOP` or unconfigured project**: For apps with
        those remote-incompatible features without a deploy/live/mobile or
        local-only request, do not run `gcloud ... run deploy` unprompted or
        share `localhost` for sign-in/API testing; explain that remote
        `localhost` breaks them and ask whether they want to deploy and publish
        to Google Cloud Run (per
        [`../../rules/system-instructions.md`](../../rules/system-instructions.md)
        Section 3).
    -   **Ask once (local-only fallback)**: For self-contained apps (static
        prototypes or local-only Node.js/Express apps) without
        remote-incompatible features, or explicit local-only requests: present
        `http://localhost:${PORT:-8080}` (never `127.0.0.1`), note that
        `localhost` is unreachable from mobile web browsers, and ask once
        whether to deploy and publish to Google Cloud Run.
13. **Cloud Run Deployment and Server Teardown**: When ready to deploy to Cloud
    Run, load the `cloud-run-deploy` skill and deploy the service. Once
    deployment completes, stop the running local dev server both by terminating
    background server tasks and by running an explicit process termination
    command on the listening port
    (`lsof -ti :${PORT:-8080} | xargs kill -9 2>/dev/null || true`). If the app
    uses Firebase Authentication, follow Step 5 of `firebase-integration` to
    authorize every deployed Cloud Run service URL and `http://localhost` before
    presenting the live URL and recommending two free `{subdomain}.cloud.run`
    custom URLs.
