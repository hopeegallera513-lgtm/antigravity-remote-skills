# Matrixify plugin for Antigravity

Connects Google Antigravity to [Matrixify](https://matrixify.app), the Shopify app for bulk imports, exports, updates
and migrations of store data. Ask Antigravity's agent to export Products to a spreadsheet, prepare an import from a
supplier feed, migrate data from another platform, or check how a job went.

Matrixify must be installed in the Shopify store - its free Demo plan included.

## Connect

1. Install the Matrixify plugin from `Customizations > Marketplace` in Antigravity.
2. When Antigravity asks you to sign in to Matrixify, it opens Matrixify's sign-in page in your browser. Press
   `Sign in with Shopify`, pick your store and approve the connection.
3. If Matrixify is not set up on that store yet, the page says so. Open Matrixify, finish the setup, then press
   `Continue`.

You can also sign in with a Matrixify MCP token: on the sign-in page choose `Use a Matrixify MCP token instead` and
paste a token from `Settings > AI Agent MCP Tokens` in Matrixify.

Each connection reaches the one store you picked.

If you added Matrixify to Antigravity's MCP servers by hand before, remove that `matrixify` entry, so Antigravity does
not show Matrixify twice.

## What the plugin holds

Only the address of Matrixify's MCP server, `https://mcp.matrixify.app/mcp`, and the Matrixify logo. It holds no
credential and runs no code on your computer - the sign-in happens in your browser, on Matrixify's and Shopify's
pages.

## Learn more

- [Matrixify MCP server documentation](https://matrixify.app/documentation/matrixify-mcp-server/)
- [Contact Matrixify Support](https://matrixify.app/contact-us/)

## License

The files here are under the MIT license in `LICENSE`. It does not cover the Matrixify app, nor the Matrixify name
and logo, including `assets/logo.svg`.

ITissible SIA permits Google to copy and show `assets/logo.svg` and the Matrixify name to list and display this plugin
in the Antigravity Marketplace.
