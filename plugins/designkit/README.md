# Designkit

Create product images, marketing visuals, brand concepts, videos and
presentations through your connected Designkit account. Continue revisions
in the same design room and download the actual results.

## Availability

This is a preview integration and is not yet listed in the Antigravity
Marketplace. Each user signs in to their own Designkit account.

## Install

```bash
git clone https://github.com/Meitu-Designkit/designkit-antigravity-plugin.git
cd designkit-antigravity-plugin
agy plugin validate --strict .
agy plugin install .
```

## Connect

You need an Antigravity client with local plugin and HTTPS MCP support, a
[Designkit account](https://www.designkit.com), and sufficient Designkit
credits for generation. Generation and export can consume existing credits;
your Designkit account remains responsible for billing.

After installation, open Customizations
> Installed, find the Designkit MCP server and choose Authenticate. Complete
the Designkit account sign-in and consent in your browser, then follow the
client's instructions to finish connecting. Some clients ask you to copy an
authorization code from the browser and submit it in the plugin's Accounts
tab. Submit it only in that client field, never in a chat message. This is
separate from signing in to Antigravity. No Designkit API key is required.

This plugin runs in your local Antigravity client and connects to a remote
Designkit HTTPS server. It does not require a Remote Agents cloud project.

The configured remote server is
`https://designkitmcp.designkit.com/mcp/antigravity`. Antigravity manages OAuth
credentials and refreshes them. If authorization expires or is revoked, use
Authenticate to reconnect; never send credentials in a chat message.

## Workflows

The plugin carries the same five expert workflows and 21 local presets as
Designkit's ChatGPT plugin, with Antigravity-specific task and media handling:

| Expert Skill | Presets |
| --- | --- |
| `ecommerce-design` | Product image sets, A+ detail pages, white backgrounds, lifestyle images, product variants |
| `social-campaign-design` | Marketing posters, ad creatives, social brand content, knowledge posts, carousels |
| `brand-visual-design` | Logos, brand guidelines, packaging concepts, brand applications |
| `design-revision` | Copy replacement, recoloring, reference-guided redesign, multi-size adaptation |
| `video-creation` | Product promotion, UGC product video, product close-up video |

Use `get-started` to browse the expert menu, and `designkit-presentations`
for slide decks and PowerPoint export. These make seven packaged Skills in
all. Expert preset aliases are conversational shorthand, not extra server
arguments or automatically registered commands.

Use the starter prompts, or describe the output, language, dimensions and
style in your own words. Attach a product reference for a real product, or
explicitly request a fictional concept. Designkit may ask you to select a
style or generation option before continuing.

## Files and results

Local attachments require a short-lived upload ticket and an available
local-file/HTTP tool. The agent uses the returned upload limit and does not
send a local path as a remote attachment. If local upload is unavailable,
provide a suitable public file URL or continue in the returned Designkit room.

Generation is asynchronous. The agent follows progress in the same room,
shows actual questions, and returns original media or download links. Inline
previews depend on your client; ChatGPT-specific galleries and workbench UI
are not included. Video cover images are not finished videos.

Presentation PPTX files contain image-based slides. Editable PPTX export
attempts editable text and layout, can take longer, and may include fallback
image pages or layout warnings. After revisions, the agent preserves the
complete ordered page set before exporting.

This plugin does not publish media, deploy a site, send messages, or purchase
credits. Review and use downloaded results in your own workflow.

## License

The plugin configuration, Skills, and documentation in this repository are
licensed under the [MIT License](LICENSE). Designkit's logo (`assets/logo.png`)
and trademarks are reserved. Access to Designkit and its hosted services is
subject to the [Designkit Terms of Service](https://www.designkit.com/terms-of-service).
