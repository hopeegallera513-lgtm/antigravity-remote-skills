# Tolstoy for Antigravity

Tolstoy is the agentic platform for AI-native ecommerce brands. This plugin connects Antigravity to your Tolstoy workspace through Tolstoy's hosted MCP server, `https://apilb.gotolstoy.com/mcp/v1/mcp`.

## What you can do

- Search your store's products and read your brand profile.
- Search your media library, read a media item's details, and upload images and videos.
- Ask the Tolstoy Agent to create images and videos from your products, and read the generations it saves.
- Find your saved models, templates and projects.
- Read your workspace's credit usage and your store's analytics report.

The full tool list is in the [repository README](https://github.com/GoTolstoy/mcp#tools).

## Sign-in

The server uses OAuth 2.1 with PKCE. Antigravity opens your browser to sign in to Tolstoy when the server first connects. There's no API key to paste. If you don't have a Tolstoy workspace yet, create one at [platform.gotolstoy.com](https://platform.gotolstoy.com).

## Good to know

- Every tool call goes to Tolstoy's hosted server and acts on the workspace you signed in to.
- Some tools spend your workspace's credits, such as Tolstoy Agent requests, generations and media analysis.
- The plugin bundles no local code.

## Privacy, terms and support

- [Privacy policy](https://www.gotolstoy.com/privacy-policy)
- [Terms of use](https://www.gotolstoy.com/terms-of-use)
- Support: [support@gotolstoy.com](mailto:support@gotolstoy.com)
