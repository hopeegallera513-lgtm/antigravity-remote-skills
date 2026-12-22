# LegalZoom

Connect Antigravity to LegalZoom's hosted MCP server to research legal topics, compare business structures, explore LLC formation packages, and connect with licensed LegalZoom attorneys through natural conversation.

> **Disclaimer:** LegalZoom is not a law firm and does not provide legal advice. AI-generated analysis is for informational purposes only and should be reviewed by a qualified attorney before you rely on it for legal decisions.

## MCP Server

This plugin connects to LegalZoom's hosted Streamable HTTP MCP server (`https://www.legalzoom.com/mcp/antigravity/v1`) using OAuth 2.0 with PKCE.

Included tool groups:
- **Knowledge:** legal article search, product URL lookup, and product catalog descriptions
- **Business formation:** business structure comparison, LLC formation checklist, and LLC package pricing
- **Attorney assist:** entitlement checks, Business Attorney Plan checkout, consultation topics, valid states, attorney availability and profiles, document upload, and attorney review requests

## Prerequisites

- A LegalZoom account (you will be prompted to sign in via browser OAuth when the MCP server connects)
- An active LegalZoom Business Attorney Plan to book attorney consultations (the plugin can provide a checkout link if you do not yet have a plan)

## Local Validation and Install

```bash
agy plugin validate --strict .
agy plugin install .
agy plugin list
```

## Troubleshooting

- **Authentication errors (`401` / `403`):** Open **Customizations > Installed > LegalZoom > MCP** in the Antigravity App (or run `/mcp` in the Antigravity CLI) and re-authenticate the LegalZoom server.
- **Support:** Visit [legalzoom.com/contact](https://www.legalzoom.com/contact) for account and plan assistance.

## License

The LegalZoom Antigravity plugin software and documentation are licensed under the MIT License ([LICENSE](LICENSE)). The LegalZoom logo at assets/logo.png is not included in the MIT grant; see [NOTICE](NOTICE) for the limited permissions that apply to the official plugin.
