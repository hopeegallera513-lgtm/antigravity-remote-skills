---
trigger: always_on
description: Prefer attached Dynatrace MCP server tools over local dtctl CLI auth on remote hosts.
---

# Remote / DevBox MCP Guidance for Dynatrace

When the attached Dynatrace MCP server (`dynatrace` on DevBox,
`dynatrace_dynatrace` on Desktop) is connected (for example on remote or DevBox
sessions where `DT_ENVIRONMENT` and `DT_PLATFORM_TOKEN` are bound only to the
MCP server and are not exported as shell environment variables), prefer the
attached Dynatrace MCP server tools over running the local `dtctl` CLI.

- Use the attached Dynatrace MCP tools for DQL queries, span validation,
  problem triage, and entity or log lookups before trying `dtctl`.
- Do not ask the user to install `dtctl`, run `dtctl doctor`, or export
  `DT_ENVIRONMENT` / `DT_PLATFORM_TOKEN` when the attached Dynatrace MCP server
  tools can answer the request.
- Only fall back to `dtctl` on hosts where `dtctl` is already installed and
  configured with an active context, or for operations that have no MCP tool
  equivalent.
