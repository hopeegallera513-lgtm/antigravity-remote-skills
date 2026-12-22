# Datasite plugin for Google Antigravity

Connect Antigravity to [Datasite](https://www.datasite.com) to discover deal rooms, search permitted content, review Q&A, and manage supported M&A workflows under existing access controls. The plugin uses Datasite's remote MCP server, and every action runs with the same permissions the signed-in user has in Datasite.

## What's included

| Path | Purpose |
|---|---|
| `plugin.json` | Plugin manifest |
| `mcp_config.json` | Remote MCP server (Streamable HTTP) with OAuth |
| `mcp-skills/` | Copy of [DatasiteAI/mcp-skills](https://github.com/DatasiteAI/mcp-skills); its `skills/` folder holds the eight deal room skills (see below) and is loaded through `"skills"` in `plugin.json` |
| `rules/AGENTS.md` | Always-on rules for using the Datasite tools safely |
| `assets/logo.png` | Plugin logo |

## Requirements

- A Datasite account with access to at least one project.
- For content search and the content checks in the skills: AI document search access on the project.

## Install

From the Antigravity Marketplace, install **Datasite**, or from a shell:

```bash
agy plugin install https://github.com/DatasiteAI/datasite-antigravity-plugin
```

## Authentication

The plugin uses the OAuth 2.0 authorization code flow with PKCE, with a client registered by Datasite for Antigravity. The first time a Datasite tool is used, Antigravity opens a browser window to sign in to Datasite (`auth.datasite.com`). Datasite issues the access token; Antigravity stores it locally. No user credentials or client secrets are stored in this repository.

Every request is authorized as the signed-in user, so the agent can only see and change what that user can in Datasite. Projects with a disclaimer must have it accepted in the Datasite web app before the tools can access them.

To remove the connection, uninstall the plugin with `agy plugin uninstall datasite`.

## Example prompts

- "Show me the Datasite projects I can access and list the folders in [Project Name]."
- "Search [Project Name] for documents referencing change-of-control provisions or pending litigation, and provide links to the matching sources."
- "Show me the open buyer Q&A questions in [Project Name] and their current status."
- "Create a table of all material contracts, including counterparty, effective date, expiration date, renewal terms, termination rights and governing law."

Replace `[Project Name]` with one of your Datasite projects, or leave it in and the agent will ask which project to use.

## Tools

Tools are discovered from the server at runtime and appear namespaced as `datasite_vdr_<tool>`. They include:

- **Projects and content:** `listProjects`, `getProjectOverview`, `setupProject`, `listFolderContents`, `searchDocuments`, `createContent`, `updateContent`
- **People and access:** `getMembers`, `inviteUser`, `updateMembership`, `getAccessControl`, `manageRole`
- **Q&A:** `getQAStatus`, `manageQuestion`
- **Help:** `searchHelpDocs`

Write tools ask for confirmation before changing anything (see `rules/AGENTS.md`).

## Skills

| Skill | What it does |
|---|---|
| `vdr-index-setup` | Propose and, after confirmation, create a deal-specific folder index |
| `smart-file-renaming` | Standardize document names across the data room |
| `gap-analysis` | Find missing, sparse or incomplete sections before go-live |
| `document-quality-check` | Flag failed, blank, duplicate, stale or risky documents, plus potential PII and redaction issues |
| `irl-tracker` | Map an information request list against data room content and track delivery |
| `risk-analysis-audit` | Surface potential risk signals by workstream for diligence review |
| `bulk-qa-answers` | Draft sell-side answers to buyer questions from data room content, for human review |
| `launch-readiness-orchestrator` | One pre-go-live readiness view combining gap, quality and risk checks |

The skills are maintained in [DatasiteAI/mcp-skills](https://github.com/DatasiteAI/mcp-skills), shared with other Datasite MCP clients, and copied into `mcp-skills/` with `git subtree`. Change them there, then pull the update here:

```bash
git subtree pull --prefix mcp-skills https://github.com/DatasiteAI/mcp-skills.git main --squash
```

Content-level checks read documents through `searchDocuments` and need AI document search access on the project. Without it, skills fall back to metadata-only checks or show how to activate it. Skills never answer content questions from general knowledge.

## Support

Contact Datasite support at https://www.datasite.com/en/contact/support.

## License

This plugin is licensed under the [Apache License 2.0](LICENSE). Use of the Datasite service, MCP server and API is subject to the [Datasite API Program Terms](https://www.datasite.com/en/legal/api-program-terms).
