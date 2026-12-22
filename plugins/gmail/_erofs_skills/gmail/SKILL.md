---
name: gmail
description: >-
    Read, search, send, and manage Gmail messages, drafts, labels, and emoji
    reactions using a Go CLI. Use when reading emails, searching inbox, sending
    messages, reacting to messages with emoji, managing drafts, forwarding,
    checking vacation responder, managing labels, downloading attachments, or
    decoding `mail.google.com` Web UI URLs. Don't use for Google Chat messages
    or Calendar invites.
disable-slash-command: true
metadata:
  icon: ✉️
  logo: https://www.gstatic.com/images/branding/productlogos/gmail_2020q4/v11/192px.svg
---

# gmail

Read and send Gmail emails from the command line via the Gmail REST API.

## Setup and Authentication

When running in a remote agent environment, credentials are injected
automatically when the Gmail plugin is connected.

The user picks the access when they connect, and may have connected Gmail
read-only. Then `readonly` commands work, and `mutate` commands fail with a 403
about insufficient authentication scopes. This is not a sign-in failure: don't
retry the command. Tell the user that Gmail is connected read-only, and that to
let you make changes they can disconnect the Gmail plugin and connect it again
with full access selected.

When running locally on your machine, follow these steps to check or complete
authentication:

**1. Register and check.** Run this skill's script with `auth status`. It
downloads the CLI, registers `gmail` on the agent's `PATH` (not the user's
shell), and reports whether you are logged in:

```bash
<path/to/this/skill>/scripts/gmail auth status
<path/to/this/skill>/scripts/gmail auth status --json
```

```powershell
# Windows (PowerShell)
& "<path\to\this\skill>\scripts\gmail.cmd" auth status
```

Every later call is just `gmail`. Never ask the user to run it; they cannot. If
it reports `Logged in`, you are ready.

**2. Log in for the user.** Start `auth login` as a background command:

```bash
gmail auth login
```

It prints an authorization URL and exits on its own once the user approves. Read
the URL from the task's output, open it in the user's browser or share the link
with them, then wait and confirm with `gmail auth status`.

```bash
# Log out and remove stored credentials
gmail auth logout
```

## Quick Start

```bash
# 1. Search messages or threads (use --max N; NEVER use --max_results, --limit, or -n)
gmail readonly search "is:unread" --max 5
gmail readonly read "Dentist" --max 5

# 2. List drafts as JSON or create a draft (safe in unattended AGY_UNATTENDED mode)
gmail readonly drafts --json
gmail mutate create-draft --to "user@example.com" --subject "Draft" --md --body "# Title"
```

## Common & Global Flags

-   **`--max N`** — Result limit for `search`, `read`, `threads`, and `drafts`
    (default: 10, or 5 for `read`). **Banned flags**: Do NOT use
    `--max_results`, `--limit`, `-n`, or `-l` — those flags do not exist.
-   **`--json`** — Output as JSON (works with all `readonly` commands, e.g.,
    `readonly drafts --json`, `readonly list-reactions --message ID --json`).
-   **`--timezone <TZ>`** — Timezone override (e.g., `--timezone "Asia/Kolkata"`
    or `"America/New_York"`) for timestamp display in `readonly get-vacation`
    (defaults to `TZ`, system location, or `America/Los_Angeles`).
-   **`--page-token <TOKEN>`** (or `--page_token <TOKEN>`) — Pagination token
    for `readonly read`.
-   **`--to <emails>` / `--cc <emails>`** — Override recipient(s) and CC(s) in
    `mutate reply` instead of defaulting to original sender/thread participants.

## Command Namespacing & Safety Rules

-   **Namespaces**:
    -   **`readonly`**: Strictly reads messages, threads, drafts, labels,
        history, or settings without changing cloud state.
    -   **`mutate`**: State-changing writes, sending emails, managing drafts, or
        modifying labels and messages. Requires explicit user authorization.
-   **Unattended Mode (`AGY_UNATTENDED`)**:
    -   When the `AGY_UNATTENDED` environment variable is set (to any non-empty
        value), all outbound send commands (`mutate send`, `mutate reply`,
        `mutate react`, `mutate forward`, `mutate send-with-attachment`,
        `mutate send-draft`) are **hard-blocked** at the CLI level and return an
        error.
    -   **Workaround**: Use `mutate create-draft` instead. `mutate create-draft`
        is allowed in unattended mode because it does not send emails
        immediately, allowing the human operator to review and send manually.
-   **Explicit User Authorization Required for High-Risk Mutations**:
    -   **Sending emails** (`mutate send`, `mutate reply`, `mutate forward`,
        `mutate send-with-attachment`, `mutate send-draft`): Sends emails **as
        the user**. Always confirm recipient, subject, and body first.
    -   **Trashing Messages** (`mutate trash`): Never use unless the user
        explicitly asks to trash messages.
    -   **Deleting Drafts** (`mutate delete-draft`): Permanent (bypasses Trash).
        If the draft was handed to the user, they may have already sent it (or
        be inside the Undo Send window); deleting it then can permanently remove
        the sent message. Re-check `readonly drafts` and Sent
        (`readonly search "in:sent ..."`) for the thread first, and prefer
        `update-draft` (keeps thread and recipients) or ask the user to discard
        the old draft.
-   **No Shell Filtering (`grep`/`awk`)**: NEVER pipe Gmail CLI output to
    `grep`, `egrep`, or `awk`. Always filter directly via Gmail search query
    operators (e.g., `readonly search "is:unread bob"`).

## Recipes

### 1. Search, Read & Resilient Querying

```bash
gmail readonly search "is:unread from:alice@example.com" --max 5
gmail readonly read "is:starred" --max 3          # search + show full plain-text bodies
gmail readonly read "is:starred" --page-token "TOKEN"
gmail readonly get MESSAGE_ID                     # full message by ID
gmail readonly threads "subject:review" --max 5   # 80-char snippets
gmail readonly get-thread THREAD_ID               # full thread + inline Reactions:
```

**Resilient Search (Handling Uncertain Dates or Times):**

When a user provides multiple constraints (e.g., an appointment entity/location
plus a remembered date or time):

-   **Anchor on the invariant entity**: Search by the most specific invariant
    term first (e.g., `"Dentist"`). Do **not** include unconfirmed dates or
    times (like `"18th September"` or `"11 am"`) in the primary query string, as
    misremembered dates return 0 hits.
-   **Batch read over loops**: Run `readonly read "Dentist" --max 5` to inspect
    candidate headers and plain-text bodies in one call (never loop
    `readonly get <id>` in shell scripts).
-   **Avoid `--json` on `readonly read`**: Default `readonly read` strips HTML
    boilerplate into clean plain text, whereas `--json` dumps raw base64
    payloads and RFC headers that bloat context.

**Gmail Search Operators** (supported by `search`, `read`, `threads`):
`is:unread`, `is:starred`, `is:important`, `from:user@example.com`,
`to:user@example.com`, `subject:keyword`, `after:2024/01/01`,
`before:2024/12/31`, `has:attachment`, `label:LABEL_NAME`, `newer_than:1d`,
`older_than:1w`.

### 2. Send, Reply & Format Emails (Markdown vs. HTML)

> [!IMPORTANT] When sending, drafting, or replying with Markdown content
> (headings, bold, lists, links), you **MUST** pass `--md`. For tables, you
> **MUST** pass `--html` with inline CSS (standard Markdown pipe tables
> `| Col 1 | Col 2 |` convert to unstyled `<table>` tags that render in Gmail
> with no borders, zero padding, and squashed columns).

```bash
# Send plain text, Markdown (--md), or HTML (--html)
gmail mutate send --to "user@example.com" --subject "Hello" --body 'Hi!'
gmail mutate send --to "a@example.com" --cc "b@example.com" --bcc "c@example.com" --subject "Update" --md --body "# Title\nContent"
gmail mutate send --to "user@example.com" --subject "Large Report" --body-file /tmp/body.html --html

# Send with attachment (--file works with --md, --html, and --body-file)
gmail mutate send-with-attachment --to "user@example.com" \
  --subject "Report" --body "# Hello\n\nSee attached" --md --file /tmp/report.pdf

# Reply and forward
gmail mutate reply --message MESSAGE_ID --body 'Thanks!' --all --include-history
gmail mutate reply --message MESSAGE_ID --body '# Thanks!' --md --to "user@example.com" --cc "team@example.com"
gmail mutate forward MESSAGE_ID "other@example.com"
```

### 3. Emoji Reactions (`list-reactions`, `react`, `delete-reaction`)

```bash
# 1. List validated emoji reactions on a message (as JSON) or thread
gmail readonly list-reactions --message MESSAGE_ID --json
gmail readonly list-reactions --thread THREAD_ID

# 2. React to a message with a single Unicode emoji (alias: create-reaction)
gmail mutate react --message MESSAGE_ID --emoji "🚧"

# 3. Remove an active reaction by message + emoji or reaction ID (alias: unreact)
gmail mutate delete-reaction --message MESSAGE_ID --emoji "🚧"
gmail mutate unreact --id REACTION_MESSAGE_ID
```

### 4. Drafts

```bash
gmail readonly drafts --max 10
gmail readonly drafts --json
gmail readonly get-draft DRAFT_ID
gmail mutate create-draft --to "user@example.com" --subject "Draft" --md --body "# Content"
gmail mutate create-draft --to "user@example.com" --subject "Attachment" --body "See attached" --file "/path/to/report.pdf"
gmail mutate create-draft --message MESSAGE_ID --all --include-history --body "Reply-all draft"
gmail mutate update-draft DRAFT_ID --body "Updated body"
gmail mutate send-draft DRAFT_ID
gmail mutate delete-draft DRAFT_ID
```

### 5. Labels, Organization & Batch Operations

```bash
gmail readonly labels
gmail readonly get-label LABEL_ID
gmail mutate create-label "Parent/Child" --bg-color red --text-color white
gmail mutate update-label LABEL_ID --name "New Name" --bg-color "#f691b3" --text-color "#000000"
gmail mutate add-label MESSAGE_ID LABEL_ID
gmail mutate remove-label MESSAGE_ID LABEL_ID
gmail mutate delete-label LABEL_ID
gmail mutate mark-read MESSAGE_ID
gmail mutate mark-unread MESSAGE_ID
gmail mutate archive MESSAGE_ID1 MESSAGE_ID2
gmail mutate archive --thread THREAD_ID
gmail mutate trash MESSAGE_ID
gmail mutate thread-modify THREAD_ID --add STARRED --remove UNREAD
gmail mutate batch-modify "MSG_ID1,MSG_ID2" --add-labels "LABEL1,LABEL2" --remove-labels "LABEL3"
```

### 6. Settings, History & Attachments

```bash
# Vacation responder (optional --timezone for timestamp display)
gmail readonly get-vacation

# Forwarding, Send-As, History & Attachments
gmail readonly forwarding-addresses
gmail readonly get-autoforward
gmail readonly sendas
gmail readonly history 12345
gmail readonly download-attachment MESSAGE_ID ATTACHMENT_ID /tmp/output.pdf
```

## Handling Web UI (Sapinto) IDs

Standard 16-character hex IDs (`169a11506fd9abf4`) and permanent server IDs
(`thread-a:r-...`) work across all commands. When given a Gmail Web UI URL
containing a Base40-encoded "Sapinto" ID in the `#inbox/...` fragment (e.g.,
`https://mail.google.com/mail/u/0/#inbox/FMfcgxwBWKbBPzwzcvGXKWZXsRqpgsnJ`),
**extract the raw Sapinto ID fragment** (never pass the full URL) and pass it
directly to `readonly get-thread` or `readonly get`, which decode it
automatically:

```bash
gmail readonly get-thread FMfcgxwBWKbBPzwzcvGXKWZXsRqpgsnJ
```
