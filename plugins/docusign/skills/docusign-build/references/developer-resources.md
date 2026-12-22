# Official developer resources

Read the relevant current source rather than treating this file as an API specification.

- eSignature overview: https://developers.docusign.com/docs/esign-rest-api/
- Quickstart: https://developers.docusign.com/docs/esign-rest-api/quickstart/overview/
- Authentication: https://developers.docusign.com/platform/auth/
- Authorization Code Grant: https://developers.docusign.com/platform/auth/authcode/
- Template-based signing: https://developers.docusign.com/docs/esign-rest-api/how-to/request-signature-template-remote/
- API reference: https://developers.docusign.com/docs/esign-rest-api/reference/
- Docusign MCP: https://developers.docusign.com/docs/mcp/
- Custom connector setup: https://www.docusign.com/blog/developers/claude-docusign-mcp-connector-guide
- Antigravity MCP configuration: https://antigravity.google/docs/mcp

The Docusign custom connector guide is written for Claude. Its developer endpoint is useful here, but its client redirect URIs must not be copied into an Antigravity OAuth setup. Consult Antigravity's current OAuth instructions and configure the correct client registration.

For an exploration, record the developer request, resources used, application result, manual interventions, blocker, and proposed improvement. Distinguish a documentation gap from a missing execution capability; neither automatically requires a new MCP server.

- Existing CLI skills and command documentation: https://developers.docusign.com/docusign-cli/ai-tools/
- Official Node SDK version metadata: https://registry.npmjs.org/docusign-esign/latest

Use the CLI skill coverage reference in this directory for reuse decisions. This plugin remains usable without MCP or the CLI; never make either a prerequisite for an ordinary code-planning request.

- Public ACG/PKCE and client-type configuration: https://developers.docusign.com/platform/auth/public-authcode-get-token/
- Individual and administrator consent: https://developers.docusign.com/platform/auth/consent/
- Transaction-ID recovery after a lost create response: https://developers.docusign.com/docs/esign-rest-api/reference/envelopes/envelopes/liststatuschanges/
- Authenticated account and base-URI discovery: https://developers.docusign.com/platform/auth/reference/user-info/
