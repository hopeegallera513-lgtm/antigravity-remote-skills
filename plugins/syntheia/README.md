# Syntheia for Google Antigravity

[Syntheia](https://syntheia.io) is a legal document analysis platform. This plugin connects
Antigravity to your Syntheia workspace, so an agent can answer questions from your contracts with the
clause text quoted, find provisions across every document, and redline two versions of an agreement.

The plugin contains no code. It points Antigravity at Syntheia's hosted MCP server:

| | |
|---|---|
| Endpoint | `https://mcp.us.supercomparer.com/mcp` |
| Transport | Streamable HTTP |
| Authentication | OAuth 2.1 with PKCE, signed in through your Syntheia account |

## Requirements

- Google Antigravity (app, IDE or the `agy` CLI).
- A Syntheia account. Sign up or request access at [syntheia.io](https://syntheia.io).

## Install

Install **Syntheia** from the Antigravity Marketplace, or straight from this repository:

```shell
agy plugin install https://github.com/asksyntheia/syntheia-antigravity-plugin
```

## Sign in

There are no API keys to create or paste.

1. The first time an agent uses a Syntheia tool, Antigravity opens the Syntheia sign-in page in your
   browser.
2. A consent page names the application asking for access and the address that will receive it.
   Review it and approve.
3. Sign in with your Syntheia account. If your organisation uses single sign-on, the same policy
   applies here.
4. The browser returns to Antigravity and the Syntheia tools become available. The sign-in is reused
   in later sessions.

Each person signs in for themselves, and an agent can only reach what that person can open in
Syntheia.

To disconnect, open the Syntheia web portal and go to **Settings › Developers › Connected Apps**,
then revoke the Antigravity connection. You can also disable or uninstall the plugin in Antigravity.

## What you can do

| Area | What the agent can do |
|---|---|
| Documents | List and find documents, filter them by tag, upload PDF and Word files, check indexing status, download a document |
| Questions and search | Answer from the clause text of one document, a group of documents or the whole workspace, and search for provisions by meaning or by exact wording |
| Instant Compare | Redline two versions of a document, list the changes, reopen, export, rename and delete saved comparisons |
| Workspaces and account | Show the signed-in account, list workspaces, switch workspace, create and update workspaces |

Things to try:

- "List the documents in my Syntheia workspace and their indexing status"
- "What is the termination notice period in each of my agreements? Quote the clause."
- "Does any contract cap liability? What is the amount?"
- "Redline the two Word documents in this folder with Syntheia and summarise the key changes"

## Permissions

Access is granted through OAuth scopes. A tool is available only when the sign-in holds its scope.

| Scope | Allows |
|---|---|
| `syntheia` | Connecting, and reading the signed-in account and current workspace |
| `documents:read` | Listing, searching, reading and downloading documents |
| `documents:write` | Uploading documents |
| `comparisons:read` | Listing, opening and exporting comparisons |
| `comparisons:write` | Creating, renaming and deleting comparisons |
| `workspaces:read` | Listing and switching workspaces (administrators only on Syntheia SaaS) |
| `workspaces:write` | Creating and updating workspaces (administrators only on Syntheia SaaS) |
| `offline_access` | Staying signed in between sessions |

## Data and security

- Tool calls travel over HTTPS from Antigravity to Syntheia's MCP server. The clause text or report a
  tool returns goes back to Antigravity. Syntheia's MCP server never calls a language model itself.
- Every call is authorised as the signed-in user, against the same workspace permissions as the
  Syntheia web app.
- Access tokens last one hour and refresh tokens rotate. Tokens are bound to the endpoint above and
  are not accepted anywhere else.
- Uploaded files go to Syntheia storage over a short-lived signed URL.

More detail: [security](https://syntheia.io/security) ·
[privacy policy](https://syntheia.io/privacy-policy) ·
[terms of use](https://syntheia.io/terms-of-use)

## Support

Contact us at [syntheia.io/contact](https://syntheia.io/contact).

## Licence

The files in this repository are licensed under the [Apache License 2.0](https://github.com/asksyntheia/syntheia-antigravity-plugin/blob/main/LICENSE). The licence covers
this plugin only. It does not cover the Syntheia service, which is provided under the
[terms of use](https://syntheia.io/terms-of-use). "Syntheia" and the Syntheia logo are trademarks of
their owner, and the licence grants no right to use them.
