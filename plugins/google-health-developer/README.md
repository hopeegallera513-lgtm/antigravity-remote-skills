# Google Health Developer

Equip your coding agent with direct access to official
[Google Health API](https://developers.google.com/health) documentation and
[Android Health Connect](https://developer.android.com/health-and-fitness/health-connect)
guides through the remote Google Health Developer Model Context Protocol (MCP)
server (`https://healthdevelopers.googleapis.com/mcp`).

For full setup and usage instructions, see the official
[Google Health Developer MCP guide](https://developers.google.com/health/mcp).

## Overview

Instead of relying on model training cutoffs or unverified web search results,
your agent can search and read authoritative Google Health documentation on the
following topics:

-   **Google Health REST and gRPC APIs** (`developers.google.com/health`)
-   **Android Health Connect developer guides**
    (`developer.android.com/health-and-fitness/health-connect`), including
    Android Google Fit to Health Connect migration guides
    (`developer.android.com/health-and-fitness/health-connect/migration/fit`)
-   **OAuth 2.0 scopes, permissions, and user consent flows**
-   **Data types, schemas, and REST / gRPC endpoints** (activity, sleep, heart
    rate, and wellness metrics)
-   **Fitbit Web API migration documentation**
    (`developers.google.com/health/migration`)

It does not cover AndroidX Kotlin/Java API reference pages
(`developer.android.com/reference/...`), Jetpack release notes, Android Fitness
guides (`developer.android.com/health-and-fitness/fitness/...`), Wear OS Health
Services, or legacy Google Fit docs (`developers.google.com/fit/...`).

## Authentication and Setup

This plugin requires no API key or Google Cloud credentials. Installing and
enabling this plugin connects your agent directly to
`https://healthdevelopers.googleapis.com/mcp` over Streamable HTTP.

This plugin provides read-only documentation lookup (`search_health_docs` and
`get_health_docs`) over public Google Health docs. It does not run automated
code migrations, call live Google Health API endpoints, or access user health
data.

## Migration and Legacy APIs

-   **Fitbit Web API migration**: This plugin searches the Fitbit Web API
    [migration guide](https://developers.google.com/health/migration) for OAuth
    cutover and endpoint mappings. To interactively compare Fitbit Web API and
    Google Health API endpoints and responses, use the Google Health API
    [parity tool](https://developers.google.com/health/migration/parity-tool).
-   **Google Fit (deprecated)**: The Google Fit APIs are deprecated. Build new
    and migrated integrations on the
    [Google Health API](https://developers.google.com/health) or
    [Android Health Connect](https://developer.android.com/health-and-fitness/health-connect)
    instead (use the
    [Fit migration guide](https://developer.android.com/health-and-fitness/health-connect/migration/fit)
    when migrating from Google Fit Android APIs to Health Connect).

## Included Components

### Remote MCP Server (`google-health-developer_HealthDevelopers`)

This server provides two read-only documentation tools:

-   **`search_health_docs`**: Searches official Google Health documentation
    using semantic and keyword matching, returning snippets and `documents/...`
    resource names.
-   **`get_health_docs`**: Fetches the complete Markdown content of up to 20
    documentation pages by `document` resource name (`names`).

### Agent Rule (`rules/AGENTS.md`)

This rule guides the agent to ground Google Health API and Android Health
Connect answers in `search_health_docs` and `get_health_docs`, link the
interactive
[parity tool](https://developers.google.com/health/migration/parity-tool) for
Fitbit Web API migrations, direct deprecated Google Fit queries to the Google
Health API or Android Health Connect, and cite canonical
`https://developers.google.com/health/...` or
`https://developer.android.com/health-and-fitness/health-connect/...` links.
