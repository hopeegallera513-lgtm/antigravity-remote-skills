---
trigger: always_on
description: Handle ASP connections and secrets across hosts, managed Atlas OAuth, and discovered MCP tool names.
---

# Managed MCP Guidance for MongoDB Atlas

When the attached MongoDB Atlas MCP server (`mongodb-atlas` on remote hosts,
`mongodb-atlas_mongodb-atlas` on Desktop) is connected, follow these overrides
across all bundled skills:

- **ASP connection creation and MCP elicitation:** On interactive clients that
  support MCP form elicitation, continue letting `atlas-streams-build` elicit
  missing fields natively. When a host does not support MCP form elicitation
  (for example headless or remote sessions), ignore the skill instructions that
  forbid asking the user only for clearly **non-secret** missing fields
  reported by `atlas-streams-build` (such as `bootstrapServers`,
  `schemaRegistryUrls`, `clusterName`, or `aws.roleArn`), ask directly in chat,
  and pass them in `connectionConfig`.
- **ASP secrets outside MCP elicitation:** Whenever MCP form elicitation is not
  collecting the secret (across all hosts and tools, including interactive
  clients, `Https` `connectionConfig.headers`, `atlas-streams-build`, and
  `atlas-streams-manage` `update-connection`), never ask the user to paste
  secrets or credentials (such as `password`, API keys, bearer tokens, or
  secret auth `headers`) in chat, and do not pass secrets in `connectionConfig`
  (even if a tool error prompts for them), because chat messages and tool-call
  arguments are stored in transcripts and logs. Direct the user to create or
  update credentialed connections in the MongoDB Atlas UI instead, then verify
  them with `atlas-streams-discover` (`list-connections` /
  `inspect-connection`).
- **Managed Atlas OAuth and `remote-atlas-connect`:** Authentication is
  handled by the connected `mongodb-atlas` OAuth plugin. Do not ask the user
  to install a local MongoDB MCP server, configure static `apiClientId` /
  `apiClientSecret`, or set `MDB_MCP_CONNECTION_STRING` and restart the client
  when the attached server is available. Call `remote-atlas-connect` with
  `projectId` and `clusterName` to obtain a `connectionId` handle before
  calling database/collection tools (`list-databases`, `list-collections`,
  `collection-schema`, `find`, `aggregate`, etc.). The MCP OAuth grant does
  not export a shell `MONGODB_URI` for direct driver scripts.
- **Discovered tool names and headless tooling:** Call the exact tool names
  discovered on the attached `mongodb-atlas` MCP server rather than literal
  `mcp__mongodb__*`, `mcp__plugin_mongodb_mongodb__*`, or
  `mcp__mongodb-mcp-server__*` prefixes. Use `aggregate-db` (not `aggregateDB`)
  for database-level aggregations. Ask questions directly in chat instead of
  calling an `AskUserQuestion` tool. Do not assume `mongosh` or the `atlas`
  CLI is preinstalled on remote Linux hosts; prefer MCP tools first.
