# AI Puffer for Google Antigravity

Manage your WordPress website through natural-language requests: read content, create drafts, update WooCommerce products, improve SEO and work with supported page builders.

## Connect your website

1. Install and activate [AI Puffer](https://wordpress.org/plugins/gpt3-ai-content-generator/) on your WordPress website.
2. In WordPress, open **AI Puffer → Settings → Connections → Manage my website**. Complete Cloud account setup if requested.
3. Under **Add an assistant**, review the WordPress user and safety level. Select **Set it up manually** and complete any displayed connection step in your browser.
4. Install this package in Antigravity, then authenticate its AI Puffer MCP server. Finish authorization in the same browser used for WordPress, within ten minutes of starting setup.
5. Check the website, acting user and access level shown on the consent screen before allowing access.

If authorization asks you to start from WordPress, repeat the WordPress setup step, then retry authentication. No API key or WordPress password belongs in the package configuration.

## Install from GitHub

With Git and Google’s Antigravity CLI installed, run:

```sh
git clone https://github.com/aipuffer/antigravity.git ai-puffer
agy plugin validate --strict ./ai-puffer
agy plugin install ./ai-puffer
```

This repository contains the connector package for Marketplace review. A public repository is not an approved Marketplace listing.

Open `/plugin` in Antigravity, expand **ai-puffer** under Installed, and choose **Sign in** after starting setup in WordPress. Complete the browser authorization and paste its code back into Antigravity.

## First requests

- “Use AI Puffer to show an overview of my WordPress website. Do not change anything.”
- “Use AI Puffer to draft a welcome post for my website without publishing it.”
- “Use AI Puffer to find five products whose descriptions could be improved.”

Available operations depend on your installed plugins, edition, WordPress permissions and chosen access level. Read only access cannot make changes; Standard may require approval. Paid-only WordPress features still require their normal license.

Successful website operations use your Website actions allowance. Website actions and AI credits are separate balances. See [plans and usage](https://aipower.org/docs/reference/plans-and-usage/) for current details.

## Privacy and control

AI Puffer connects Antigravity to your selected WordPress site through its hosted MCP service. Tool results may include website content requested by the assistant. Review access in WordPress and revoke the connection when it is no longer needed. Do not retry an uncertain write blindly: the assistant should inspect the original operation and verify the result first.

The package contains only connector metadata and a logo. The hosted service provides the tools and current workflow guidance; this package does not run shell hooks, background jobs or local models.

[Manual](https://aipower.org/docs/) · [Support](mailto:support@aipower.org)

## License

This connector package is licensed under the [MIT License](LICENSE).
