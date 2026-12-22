---
name: workspace-integration
description: >-
  Connects web applications to a user's personal or work Google Workspace data
  (Google Drive, Docs, Sheets, Slides, Calendar, Gmail, Forms, Tasks, and
  Google Picker) using client-side Google Identity Services (GSI) and OAuth
  2.0. Use when the user wants to make an app from their calendar or to-dos,
  use a spreadsheet as a database, read or export documents and slide decks,
  triage or send emails, collect or analyze survey responses from a form, let
  users pick files from their Drive, or integrate with those 9 end-user
  Workspace APIs. Don't use for standalone app-owned cloud databases with no
  user spreadsheet (use firebase-integration / Firestore), Workspace domain
  admin tools, or Starter Tier upgrades and API enablement (use add-billing
  and starter-tier-state).
---

# Google Workspace Integration

## 1. API Enablement & OAuth Client Setup (`gcloud`)

Resolve `PROJECT_ID=$(gcloud config get project --quiet)` (or `get-project`) and
check Starter Tier vs. `[BYOP Mode]` via `starter-tier-state`.

### 1.1 Check & Enable Required Workspace APIs

Always list enabled APIs with NO `--filter` and `--limit=500`, then `grep -qx`
(`--limit` truncates before `--filter`; never treat truncated output as
missing): `gcloud services list --enabled --project="${PROJECT_ID}"
--format="value(config.name)" --limit=500 --quiet`.

*   **Starter Tier (9 pre-enabled)**: `drive`, `docs`, `sheets`, `slides`,
    `calendar-json` (never `calendar`), `gmail`, `forms`, `tasks`, `picker`
    (`.googleapis.com`). **Never** run `gcloud services enable` on Starter Tier
    (`PERMISSION_DENIED`/`AUTH_PERMISSION_DENIED`), even if requested. Treat
    `--enabled` as authoritative (don't re-run without `--enabled` or other
    formats); if any required API—pre-enabled or unsupported (e.g., `admin`,
    `script`, `driveactivity`, `drivelabels`, `workspaceevents`
    (`.googleapis.com`))—is absent, invoke
    [add-billing](../add_billing/SKILL.md) to upgrade at
    `https://console.cloud.google.com/welcome?project=${PROJECT_ID}&utm_source=<agent_name>`.
*   **`[BYOP Mode]`**: Check `--enabled` first; run
    `gcloud services enable <missing...> --project="${PROJECT_ID}" --quiet` ONLY
    for missing APIs.

### 1.2 OAuth 2.0 Web Client ID, `.env` & Test Users

*   **Public Client ID only**: Use `VITE_GOOGLE_CLIENT_ID`
    (`*.apps.googleusercontent.com`); never request/store/deploy a client secret
    (Starter Tier lacks `--set-secrets` / Secret Manager; invoke `add-billing`
    if insisted).
*   **`.env`, `.gitignore` & deploy**: Set
    `VITE_GOOGLE_CLIENT_ID=<YOUR_CLIENT_ID>.apps.googleusercontent.com` in root
    `.env` (ensure `.env` in `.gitignore`; read via
    `import.meta.env.VITE_GOOGLE_CLIENT_ID` or `process.env.GOOGLE_CLIENT_ID`).
    If no Client ID or Firebase Auth client exists, write placeholder
    `VITE_GOOGLE_CLIENT_ID=YOUR_CLIENT_ID.apps.googleusercontent.com`, share
    Console links below, and don't guess or run extra `gcloud` discovery. On
    `cloud-run-deploy`, always run/re-run `npm run build` after updating
    `VITE_GOOGLE_CLIENT_ID` and **before**
    `gcloud alpha run deploy ... --no-build --run-upload` (Vite bakes it at
    build time; `--set-build-env-vars`/`--update-env-vars` don't affect
    `--no-build`; `.env*` excluded via `.gcloudignore`).
*   **Firebase Auth (`gcloud`)**: Only with
    [firebase-integration](../firebase_integration/SKILL.md) and a real
    `${APP_ID}` (never placeholder `--app`), run
    `REDIRECT_URIS="${SERVICE_URL:+${SERVICE_URL},}http://localhost,http://localhost:<PORT>"`
    (non-empty URLs; never `http://127.0.0.1` -> `FIELD_INVALID`) then `gcloud
    alpha firebase auth providers enable --app="${APP_ID}"
    --display-name="Workspace App" --support-email="${SUPPORT_EMAIL}"
    --redirect-uris="${REDIRECT_URIS}" --project="${PROJECT_ID}" --quiet` (adds
    origins to Firebase-managed client; include `http://localhost:<PORT>` and
    deployed URLs/custom domains; user-supplied `--client-id`/`--client-secret`
    won't update origins).
*   **Test users & user-supplied clients (Console only)**: No `gcloud` command
    adds `Testing` test users or edits non-Firebase origins. Fix
    Firebase-managed `Error 400: origin_mismatch` via `providers enable` with
    the missing origin. For `Error 403: access_denied`, user-supplied
    `origin_mismatch`, or finding a Client ID, share Audience
    `https://console.cloud.google.com/auth/audience?project=${PROJECT_ID}&utm_source=<agent_name>`
    and Clients/origins (`http://localhost:<PORT>` + Cloud Run URL)
    `https://console.cloud.google.com/auth/clients?project=${PROJECT_ID}&utm_source=<agent_name>`.
*   **`index.html` script**:
    `<script src="https://accounts.google.com/gsi/client" async defer></script>`

## 2. Non-Negotiable Security & Architecture Mandates

*   **Least-privilege scopes**: Use `.readonly` for read/search/analysis; narrow
    writes (`gmail.send` not `mail.google.com`/`gmail.modify`; `gmail.compose`
    for drafts; `calendar.events` not full `calendar` unless ACLs/settings;
    `calendar.freebusy` for availability). Always include each used API's own
    scope (`documents`, `spreadsheets`, `presentations`, `forms.body`,
    `forms.responses.readonly`, `calendar.events`, `gmail.*`, `tasks`, or
    `.readonly`)—`drive.file` doesn't replace them. **Drive**: default
    `https://www.googleapis.com/auth/drive.file`; NEVER request
    `drive`/`drive.readonly` for Docs/Sheets/Slides/Forms creation/export or
    Picker; use them ONLY when explicitly asked to browse/search all Drive files
    without Picker. **Picker**: ALWAYS BOTH
    `https://www.googleapis.com/auth/drive.file` AND
    `https://www.googleapis.com/auth/drive.metadata.readonly`.
*   **Merge scopes**: Read existing `SCOPES` first and merge; remove existing
    scopes only if explicitly asked.
*   **Client-side OAuth only**: FORBID server redirects
    (`new google.auth.OAuth2(...)`, `/api/auth/google/callback` ->
    `redirect_uri_mismatch`). REQUIRE browser GSI
    (`google.accounts.oauth2.initTokenClient`/`requestAccessToken`) +
    `Authorization: Bearer ${accessToken}` (direct or forwarded).
*   **In-memory token cache only**: FORBID `localStorage`, `sessionStorage`,
    IndexedDB, non-HttpOnly cookies. Store `cachedAccessToken`/`tokenExpiryTime`
    in memory with 5-min buffer (`Date.now() + (expires_in - 300) * 1000`); wipe
    via `clearAccessToken()` on sign-out/`401`.
*   **Confirmation modal before mutating/destructive/sending calls**: Gmail
    (`messages/send`, `messages/trash`, `messages/batchDelete`), Calendar
    (`events.insert`/`patch`/`delete`), Drive (`files.delete`, `trashed: true`,
    moves, `permissions.create`), Sheets (`values:update`/`append`/`clear`,
    `spreadsheets:batchUpdate`), Docs/Slides edits, Tasks/Forms
    create/update/delete. Render `role="dialog"` `aria-modal="true"` with
    **exact action**, **target title/recipient/sheet**, **affected item count**,
    **Confirm**, **Cancel**; invoke API ONLY in **Confirm** (never `useEffect`
    on mount).
*   **Resilient dashboard & `401`/popup recovery (no mock data)**: Never show
    fake data unauthenticated/on error. On mount, catch
    `'Not authenticated'`/`'interaction_required'`/`'popup_blocked'`, exit
    loading, show user-clicked `.gsi-material-button` ("Authorize Google
    Workspace" / "Sign in with Google"). On `401 Unauthorized`, call
    `clearAccessToken()`, show `role="alert"`, prompt re-auth.

## 3. Token Manager (`src/services/googleAuth.ts`) & Firebase Co-Existence

Read **`references/auth_and_ui.md`** for `src/services/googleAuth.ts` (`SCOPES`,
`initGoogleAuth`, `getAccessToken`, `setAccessToken`, `clearAccessToken`,
`revokeAccessToken`, `fetchWorkspaceApi`: `authInitialized`, 60s
`inFlightRequest`, `!interactive` -> `'Not authenticated'`, `401` clear) and
`.gsi-material-button` Google "G" SVG (required on every
`getAccessToken({ interactive: true })` button).

*   **Firebase Auth co-existence**: Keep Firebase Auth (`onAuthStateChanged`,
    `signInWithPopup` + `GoogleAuthProvider`) for identity/Firestore and GSI
    `initTokenClient` for Workspace REST (if `VITE_GOOGLE_CLIENT_ID` missing,
    use Section 1.2—never move Workspace auth to `signInWithPopup`). Call
    `clearAccessToken()` on `user === null`/sign-out; optionally seed via
    `setAccessToken(GoogleAuthProvider.credentialFromResult(result)?.accessToken)`
    while keeping GSI for 1h expiry/refresh without Firebase sign-out.

## 4. Supported Workspace APIs & References

Common endpoints/scopes below; read `references/<api>.md` only for niche scopes
(`references/picker.md` for `[BYOP Mode]` Picker; `references/slides.md` for
`createSlidePresentation`):

*   **Calendar** (`calendar-json.googleapis.com`, `references/calendar.md`) —
    `https://www.googleapis.com/calendar/v3` |
    `https://www.googleapis.com/auth/calendar.events.readonly`,
    `https://www.googleapis.com/auth/calendar.freebusy`,
    `https://www.googleapis.com/auth/calendar.events`. Pass
    `singleEvents=true&orderBy=startTime&timeMin=...` for upcoming events.
*   **Docs** (`docs.googleapis.com`, `references/docs.md`) —
    `https://docs.googleapis.com/v1` |
    `https://www.googleapis.com/auth/documents.readonly`,
    `https://www.googleapis.com/auth/documents`. Two-step: `POST /v1/documents`
    (`{ title }` -> `documentId`), then
    `POST /v1/documents/{documentId}:batchUpdate` (`insertText` at
    `location: { index: 1 }`).
*   **Sheets** (`sheets.googleapis.com`, `references/sheets.md`) —
    `https://sheets.googleapis.com/v4` |
    `https://www.googleapis.com/auth/spreadsheets.readonly`,
    `https://www.googleapis.com/auth/spreadsheets`. Never hardcode `'Sheet1'`
    (`400 Unable to parse range`); fetch `?fields=sheets.properties.title` or
    use `'A1:Z200'`.
*   **Slides** (`slides.googleapis.com`, `references/slides.md`) —
    `https://slides.googleapis.com/v1` |
    `https://www.googleapis.com/auth/presentations.readonly`,
    `https://www.googleapis.com/auth/presentations`. Two-step:
    `POST /v1/presentations` (`{ title }` -> `presentationId`), then
    `POST /v1/presentations/{presentationId}:batchUpdate` (`createSlide`).
*   **Drive** (`drive.googleapis.com`, `references/drive.md`) —
    `https://www.googleapis.com/drive/v3` |
    `https://www.googleapis.com/auth/drive.file` (default),
    `https://www.googleapis.com/auth/drive.metadata.readonly`,
    `https://www.googleapis.com/auth/drive.readonly`,
    `https://www.googleapis.com/auth/drive`.
*   **Picker** (`picker.googleapis.com`, `references/picker.md`) —
    `https://apis.google.com/js/api.js` (`gapi.load('picker', ...)`) | BOTH:
    `https://www.googleapis.com/auth/drive.file` +
    `https://www.googleapis.com/auth/drive.metadata.readonly`. Set
    `.setOAuthToken(accessToken)` + `.setOrigin(pickerOrigin)`. **Starter
    Tier**: omit `.setDeveloperKey` and never `gcloud services api-keys create`
    (`customConstraints/custom.restrictTrafficKeyServices`); **`[BYOP Mode]`**:
    `.setDeveloperKey(apiKey)` from `VITE_GOOGLE_API_KEY`.
*   **Gmail** (`gmail.googleapis.com`, `references/gmail.md`) —
    `https://gmail.googleapis.com/gmail/v1` |
    `https://www.googleapis.com/auth/gmail.readonly`,
    `https://www.googleapis.com/auth/gmail.send`,
    `https://www.googleapis.com/auth/gmail.compose`,
    `https://www.googleapis.com/auth/gmail.modify`. Encode RFC 2822
    (`messages/send`, `drafts`) as `base64url` (`+`->`-`, `/`->`_`, strip `=`).
*   **Forms** (`forms.googleapis.com`, `references/forms.md`) —
    `https://forms.googleapis.com/v1` |
    `https://www.googleapis.com/auth/forms.body.readonly`
    (`GET /v1/forms/{formId}`), `https://www.googleapis.com/auth/forms.body`
    (`POST /v1/forms` `{ info: { title } }` -> `formId`, then
    `POST /v1/forms/{formId}:batchUpdate` for
    `updateFormInfo`/`updateSettings`/`createItem`),
    `https://www.googleapis.com/auth/forms.responses.readonly`
    (`GET /v1/forms/{formId}/responses`; `forms.body` excludes responses).
    URL-encode `formId`.
*   **Tasks** (`tasks.googleapis.com`, `references/tasks.md`) —
    `https://tasks.googleapis.com/tasks/v1` |
    `https://www.googleapis.com/auth/tasks.readonly`,
    `https://www.googleapis.com/auth/tasks`. Calendar excludes Tasks (pair for
    planners); primary list `@default` (`GET /tasks/v1/lists/@default/tasks`).

## 5. High-Frequency Recipes

```typescript
// Sheets: dynamic first-tab read (escapes single quotes in tab titles)
export async function readFirstSheetRows(spreadsheetId: string): Promise<string[][]> {
  const id = encodeURIComponent(spreadsheetId);
  const meta = await fetchWorkspaceApi<{ sheets?: Array<{ properties?: { title?: string } }> }>(`https://sheets.googleapis.com/v4/spreadsheets/${id}?fields=sheets.properties.title`);
  const title = meta.sheets?.[0]?.properties?.title;
  const range = title ? `'${title.replace(/'/g, "''")}'!A1:Z200` : 'A1:Z200';
  return (await fetchWorkspaceApi<{ values?: string[][] }>(`https://sheets.googleapis.com/v4/spreadsheets/${id}/values/${encodeURIComponent(range)}`)).values || [];
}
// Gmail: UTF-8 RFC 2822 -> base64url
export function encodeRfc2822ToBase64Url(p: { to: string; subject: string; bodyText: string }): string {
  const mime = [`To: ${p.to}`, `Subject: ${p.subject}`, 'MIME-Version: 1.0', 'Content-Type: text/plain; charset="UTF-8"', '', p.bodyText].join('\r\n');
  let bin = '';
  for (const b of new TextEncoder().encode(mime)) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
```
