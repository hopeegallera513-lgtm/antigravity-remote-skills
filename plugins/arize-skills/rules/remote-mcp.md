---
trigger: always_on
description: Prefer attached Arize AX MCP server tools over local ax CLI auth on remote hosts.
---

# Remote / DevBox MCP Guidance for Arize AX

When the attached Arize AX MCP server (`arize-skills` on DevBox,
`arize-skills_ax` on Desktop) is connected (for example on remote or DevBox
sessions where `ARIZE_API_KEY` is bound only to the MCP server and is not
exported as a shell environment variable), prefer the attached Arize AX MCP
server tools over running the local `ax` CLI.

- Do not ask the user to export `ARIZE_API_KEY`, run `ax profiles create`, or
  install `arize-ax-cli` when the attached Arize AX MCP server tools can answer
  the request.
- Only fall back to the local `ax` CLI on hosts where `ax` is already installed
  and authenticated, or for operations that have no MCP tool equivalent.
