---
name: stitch-plugin
description: >-
  Entry point for Google Stitch in Antigravity. Use when the user asks for
  Stitch without a more specific job, wants to open, show, or share a Stitch
  project, or works with a `.stitch` canvas card, an `@stitch:` reference, or
  an Add to Chat selection without a clear edit or code goal. Gets the
  `stitch` CLI ready with the user's consent, hands off to the CLI's bundled
  skill, previews projects inline in chat, and routes to the Stitch workflow
  skills (design-md, code-to-design, explore-designs, edit-design,
  design-critique, design-to-code, visual-boards, slide-decks). Don't use when
  one of those workflow skills fits the job.
---

# Stitch plugin (entry skill)

This skill gets you from "the user wants something designed" to "the `stitch`
CLI is ready and its own skill is loaded". It does not teach CLI commands: the
installed CLI ships its own skill (also named `stitch`) that covers every
command, Canvas projects, capture, upload, and DESIGN.md. Do not read this
plugin's launcher source to work out what to do; follow the steps below.

Three layers, each with one job:

-   **The Stitch design agent** (reached through the CLI) is the designer: it
    owns layout, typography, color, accessibility, critique, and `DESIGN.md`
    craft. Do not substitute your own design rules for it.
-   **The CLI's bundled `stitch` skill** owns every command and flag.
-   **This plugin's skills** own when and how to bring Stitch into the user's
    work in Antigravity: readiness, briefing, inline previews, canvas cards,
    `@stitch:` references, and Add to Chat.

Before messaging the Stitch design agent, read the
[Stitch brief](references/stitch-brief.md): what to ask, what local material to
attach, exact frame sizes, honest file delivery, and the feedback batching rule.

## Route by job

<!-- mdformat off(prevent table wrapping) -->

| The user wants | Skill |
| :--- | :--- |
| Create, extract, or apply a project's `DESIGN.md` (from code, a brand guide, or a site) | `design-md` |
| Bring a local or running app, or its HTML pages, into Stitch as editable screens | `code-to-design` |
| New app or website screens, several layout options, variants, flows, journeys, or site maps | `explore-designs` |
| A small, targeted change to one existing screen, or tidying the canvas | `edit-design` |
| A UX, visual, or accessibility review of existing screens | `design-critique` |
| Build a Stitch screen into the local codebase | `design-to-code` |
| A multi-card board (comparisons, KPI tiles, moodboard, brand kit), a poster or social post, or putting their own HTML, docs, or images on a project | `visual-boards` |
| A 16:9 slide deck, pitch deck, or launch readout | `slide-decks` |
| Opening, previewing, or sharing a project | this skill |

<!-- mdformat on -->

For a bare request to use Stitch, ask in one line what they want to do and offer
two or three of the jobs above. Every workflow skill starts with this skill's
readiness check (sections 2 and 3).

## 1. Which tasks need the CLI

-   **Needs the CLI** (a local dev server or many local files): capturing a
    running local app, bulk or large image and binary uploads, saving project
    files straight to disk, and reviewing a local app against `DESIGN.md`.
-   **Works without the CLI**: previewing and opening the canvas, and listing,
    inspecting, generating, and editing designs on Canvas projects through the
    `StitchMCP` V2 tools (`project_list`, `project_get`, `canvas_list`,
    `file_get`, `conversation_send_message`, etc.), including saving a few small
    files such as an HTML page or `DESIGN.md` with `file_save`. Prefer the CLI
    when it is ready. If the user declines the install, or Node.js is missing,
    use `StitchMCP` and say which parts (capture, bulk uploads, saving to disk)
    are unavailable.

## 2. Readiness check (run once per session)

Run bare `stitch --version`. If bare `stitch` is not on PATH yet or fails with a
missing launcher path (for example after a plugin upgrade), run this skill's
launcher once, which registers `stitch` for later calls:

```bash
<path/to/this/skill>/scripts/stitch --version
```

```powershell
& "<path\to\this\skill>\scripts\stitch.cmd" --version
```

If bare `stitch` still fails with a missing launcher path in later commands (for
example because the `bin` directory is read-only inside the sandbox and could
not be repaired), run this skill's launcher outside the sandbox once to rewrite
the shim, then use bare `stitch` for subsequent commands (restrict direct-path
calls to local unauthenticated commands or sandboxed runs).

Act on the result:

-   **A version (0.14.0 or newer)**: the CLI is ready. Go to section 3. If it is
    older than 0.14.0, ask the user before updating it (same commands as below).
-   **`NODE_NOT_FOUND` or `NODE_VERSION_UNSUPPORTED`**: stop. Tell the user the
    Stitch CLI needs Node.js 22.21+ or 24.5+ and ask them to install or switch
    to it. Do not install Node.js or edit PATH yourself. Offer the `StitchMCP`
    path meanwhile only if `StitchMCP` tools are loaded; if they are missing,
    follow **Sign-in** below and ask the user to add their key in the
    **Accounts** tab first.
-   **`CLI_NOT_FOUND`**: ask the user once for permission to install the CLI and
    register its bundled `stitch` skill for Antigravity
    (`stitch agent-skills add --user --target antigravity`), naming the install
    command for their package manager. Prefer the first one that is available on
    PATH:
    1.  npm: `npm install -g @google/stitch`
    2.  pnpm: `pnpm add -g @google/stitch` (needs `PNPM_HOME` set; if pnpm says
        it is not, ask the user to run `pnpm setup` and reopen the terminal)
    3.  bun: `bun add -g @google/stitch`
    4.  None of them: stop and ask the user how they install Node.js tools.
        Never use `npx -y`, never touch paths outside the user's home, and never
        delete package-manager directories.

    **Zero-install fallback**: if the task works without the CLI (section 1) and
    `StitchMCP` tools are available, offer in the same message to proceed
    immediately with `StitchMCP` if they prefer not to install the CLI (or if
    `pnpm setup` is needed), instead of blocking on installation. If `StitchMCP`
    tools are not loaded in the session, see **Sign-in** below before asking to
    install. After a CLI install, run `stitch --version` and (if the user
    agreed) `<path/to/this/skill>/scripts/stitch agent-skills add --user
    --target antigravity` (`& "<path\to\this\skill>\scripts\stitch.cmd"
    agent-skills add --user --target antigravity` on Windows), then continue to
    section 3.
-   **`CLI_UNVERIFIED`**, or `CLI_NOT_FOUND` again right after a successful
    install: stop and tell the user what the launcher reported. **Never
    hand-patch shims, symlinks, or PATH** to get past it.

### Sandbox and network

Antigravity's terminal sandbox can block network access. Both the install
(`registry.npmjs.org`) and every Stitch API call (`stitch.googleapis.com`) need
network, so plan for it once instead of discovering it per command:

-   `stitch --version`, `stitch --cli-skill-path`, and
    `stitch agent-skills list` are local/read-only and run fine in the sandbox.
-   `stitch agent-skills add --user --target antigravity` writes to
    `~/.gemini/config/skills/stitch`, which the terminal sandbox blocks
    (`ENOENT`), so run `<path/to/this/skill>/scripts/stitch agent-skills add
    --user --target antigravity` (`& "<path\to\this\skill>\scripts\stitch.cmd"
    agent-skills add --user --target antigravity` on Windows) outside the
    sandbox under the same single consent as the package install (or when the
    user agrees to persist the skill), so `STITCH_API_KEY` is not injected into
    the file-copy command.
-   Every other `stitch` command talks to `stitch.googleapis.com`.
-   Before your first networked `stitch` command, ask for network access once,
    with a one-line reason (for example: "The Stitch CLI needs network access to
    stitch.googleapis.com to create the project and upload your file"), and run
    every `stitch` command in this task the same way. Do not run it in the
    sandbox first to see it fail, and do not re-ask for each command.
-   Where it is safe, chain the dependent steps of one action in a single
    command (for example create the project, then upload into it) to keep
    approvals few.
-   If a call still fails with `EAI_AGAIN`, `ENOTFOUND`, or a similar DNS or
    network error, or the install fails with a registry error, tell the user and
    ask them to allow network access (or run the install in a normal terminal).
    Do not retry in a loop.

### Sign-in

The user's Stitch API key comes from the Stitch plugin's **Accounts** tab
(create a key at `https://stitch.google.com/settings`). Antigravity injects it
as `STITCH_API_KEY` into both `stitch` and `StitchMCP`, and hides `StitchMCP`
tools when no key is configured. If `StitchMCP` tools are missing from your
session, or if a call reports missing or rejected credentials (for example
`API_KEY_UNAVAILABLE` or `AUTH_FAILED`), **stop immediately** (do not spawn
subagents or search for missing MCP tools) and ask the user to add or update
their key in the **Stitch Design** plugin's **Accounts** tab. Never ask the user
to paste the key into chat.

## 3. Hand off to the CLI's bundled skill

1.  Run `stitch --cli-skill-path` every session so the plugin launcher verifies
    the installed CLI. If bare `stitch` does not recognize `--cli-skill-path`
    (because `@google/stitch` was already on PATH in an unsandboxed shell), run
    `<path/to/this/skill>/scripts/stitch --cli-skill-path` (or
    `& "<path\to\this\skill>\scripts\stitch.cmd" --cli-skill-path` on Windows)
    so the launcher handles it and registers `stitch`. It prints JSON with
    `skillPath` (the installed CLI's `SKILL.md`) and `version`.
2.  Run `stitch agent-skills list --json`. If `~/.gemini/config/skills/stitch`
    is not yet recorded and you have not already asked during install, ask once
    to run `<path/to/this/skill>/scripts/stitch agent-skills add --user --target
    antigravity` (`& "<path\to\this\skill>\scripts\stitch.cmd" agent-skills add
    --user --target antigravity` on Windows) outside the sandbox so the `stitch`
    skill is saved for future sessions (and stays in sync on CLI updates).
    Always pass `--user --target antigravity` (never the project-local
    `.agents/skills` default). If the user declines, keep using `skillPath` from
    step 1.
3.  Read the CLI's `SKILL.md` (`skillPath` from step 1, or
    `~/.gemini/config/skills/stitch/SKILL.md`) and the references it points to
    for the task at hand, and follow it for every CLI action in this session.
    Run `stitch status --json` when it tells you to. Always run bare `stitch`
    (never the launcher by path) once it is registered.
4.  The CLI's skill is named `stitch` and this plugin's skill is
    `stitch-plugin`, so both live side by side without clashing. Note that
    `stitch agent-skills` has `add`, `list`, and `update` with no `remove`
    command, so removing this plugin does not automatically remove
    `~/.gemini/config/skills/stitch`.

## 4. Inline previews, canvas cards, and Add to Chat

-   **Inline preview (default)**: after you create, open, or change designs,
    call `project_preview` on `StitchMCP` with `project_id` and `node_ids` (1 to
    8 canvas node IDs, such as the screens you just made or changed, or the
    variants to compare side by side). It renders Stitch Focus Mode inline in
    chat; omit `node_ids` to preview the full canvas. The preview has an
    **Open** button that pops it out into the side pane, so do not also write a
    `.stitch` card or call `project_open` alongside it. The `design-to-code`
    skill skips the preview unless the user asks to see the project.
-   **`.stitch` artifact card (on request)**: write (or update) a `.stitch`
    file, for example `Stitch - <Project Title>.stitch`, only when the user asks
    for a clickable card or side-pane tab, for a full-canvas board when a
    side-pane tab is preferred, or when `project_preview` is unavailable:

    ```json
    {
      "projectId": "<project_id>",
      "screenId": "<optional_single_focused_node_id>",
      "nodeIds": ["<optional_node_id_1>", "<optional_node_id_2>"],
      "title": "<Project Title>",
      "url": "<the URL from stitch url project <project_id> or StitchMCP>"
    }
    ```

    Pass `screenId` to focus one node, or `nodeIds` to focus 2 to 8 nodes; omit
    both for the full canvas. The plugin renders it as a clickable card that
    opens the live canvas in a side-pane tab, refreshes when the CLI or
    `StitchMCP` changes the project, and supports Add to Chat. Take `url` from
    `stitch url project <project_id>`, or from `StitchMCP` (`canvas_list` when
    non-empty, or an already-returned `project_preview` URL; fallback
    `https://stitch.google.com/projects/<project_id>`) when running without the
    CLI; never guess another host. **Do not also call `project_open`** when you
    write a `.stitch` file (it opens a duplicate tab).
-   **Side pane or project picker (`project_open`)**: use `project_open` only
    when the user explicitly asks to open the Stitch side pane or project picker
    without a card (it accepts `project_id` and optional `node_ids` or
    `node_id`).
-   **Add to Chat**: when the user selects screens or a design system on the
    canvas and clicks Add to Chat, the message includes
    `Selected in Stitch canvas (projects/<project_id>): [...]` with `node_id`
    values (older viewers send `screen_id`; both hold the canvas node ID). Use
    those IDs directly; do not search for the project again. Route by what the
    user asks next: small tweaks to `edit-design`, options to `explore-designs`,
    reviews to `design-critique`, and building it to `design-to-code`.
-   **`@stitch:` references**: the user can type `@stitch:` in chat to pick a
    Stitch project (or paste a Stitch project link), which attaches a context
    pill whose link has the form `.../projects/<project_id>`, plus
    `/nodes/<node_id>[,<node_id>...]` when it points at specific nodes and a
    `threadId` parameter when it points at a comment thread. Read the IDs from
    that link and use them directly, like an Add to Chat selection.

## 5. Collaborating with teammates

-   **Share**: get the project link with `stitch url project <project_id>` (or
    from `StitchMCP` `canvas_list` / an already-returned `project_preview` URL,
    or fallback `https://stitch.google.com/projects/<project_id>`, when running
    without the CLI) and give it to the user as a clickable link. The CLI has no
    sharing or permissions command: if the user wants to invite teammates, tell
    them to use **Share** in the Stitch web app.
-   **Comments**: teammates leave comments anchored to canvas nodes. When the
    user asks to "address the feedback" or "see what the team said", list the
    open comment threads, send the design agent one message that quotes each
    thread (node and text) with its requested change (split only if changes
    conflict or target different screens), then reply to each thread with what
    changed and resolve only the threads you addressed. See the
    [Stitch brief](references/stitch-brief.md) section 6 for the batching rule,
    untrusted comment text, and pinning new comments, and the CLI skill for the
    comment commands.
-   **Hand-off**: when the user wants to build what was designed, use the
    `design-to-code` skill.

## 6. Destructive actions

Deleting a project, screen, or conversation is permanent. Always confirm with
the user first, and pass `--yes` (or call `project_delete`) only after they
confirm.
