# Harvey

Bring Harvey's legal intelligence into Antigravity for general legal inquiries,
Vault project analysis, and specialized knowledge source research. The Harvey
MCP server connects your agent to Harvey (`https://api.harvey.ai/hosted_mcp/mcp`)
so you can ask general legal questions, analyze documents across your Vault
projects, and query specialized legal and regulatory research knowledge sources.

## What you can do

-   **Legal Q&A (`ask_harvey`)**: Ask general legal questions and get an answer
    from Harvey's broad legal knowledge, without referencing specific documents.
-   **List Vault projects (`list_vault_projects`)**: See the Vault projects your
    Harvey account can access.
-   **Vault project analysis (`ask_about_vault`)**: Ask a question about the
    documents in one Vault project to review contracts, extract key clauses, and
    summarize findings.
-   **List knowledge sources (`list_knowledge_sources`)**: See the research
    knowledge sources enabled for your account.
-   **Knowledge source research (`ask_with_knowledge_source`)**: Ask a question
    against one research knowledge source.

Each answer includes a "Continue in Harvey" link that opens the full thread in
Harvey.

## Requirements

-   **An active Harvey account** with Hosted MCP server access enabled for your
    organization.
-   **Harvey OAuth 2.0 credentials (Client ID and Client Secret)** provisioned
    by your Harvey workspace administrator or Harvey representative (see the
    [Harvey MCP Guide](https://developers.harvey.ai/guides/harvey_mcp)).
-   **Registered redirect URI**: Your Harvey OAuth 2.0 client must have
    `https://antigravity.google/oauth-callback` registered as an allowed
    redirect URI.

## Setup

1.  Add the Harvey plugin from the Antigravity Marketplace. Because the plugin
    requires OAuth credentials, it installs disabled until configured.
2.  Enable the plugin and enter the values Antigravity prompts you for:
    -   **OAuth 2.0 Client ID**: the OAuth 2.0 Client ID obtained from your
        Harvey workspace administrator or Harvey representative.
    -   **OAuth 2.0 Client Secret**: the matching OAuth 2.0 Client Secret for
        that client.
3.  Confirm that `https://antigravity.google/oauth-callback` is registered as a
    redirect URI on your Harvey OAuth client, then complete the browser sign-in
    prompt when Antigravity connects to `https://api.harvey.ai/hosted_mcp/mcp`.
4.  Verify the connection by asking:
    `"What Vault projects and knowledge sources do I have access to in Harvey?"`

## Try it

-   `"What Vault projects and knowledge sources are available in my Harvey
    workspace?"`
-   `"Analyze the agreements in my Series B Vault project and summarize the
    indemnification caps and governing law provisions."`
-   `"Compare the change-of-control and termination clauses across the contracts
    in my M&A due diligence Vault project."`
-   `"List my Harvey knowledge sources, then use the most relevant one to answer
    my question about capital gains tax for non-residents."`
-   `"Ask Harvey to outline the key legal considerations for drafting a SaaS
    data processing addendum under GDPR and CCPA."`

## Learn more

-   [Harvey MCP Guide](https://developers.harvey.ai/guides/harvey_mcp)
-   [Harvey](https://www.harvey.ai)
