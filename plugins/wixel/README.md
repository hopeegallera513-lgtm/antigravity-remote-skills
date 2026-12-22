<div align="center">

<a href="https://www.wix.com/wixel/explore/mcp"><img src="assets/hero.jpg" alt="Wixel MCP: a design studio inside your AI assistant" width="100%"></a>

<br><br>

  <a href="https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Wixel&connectorUrl=https%3A%2F%2Fmcp.wix.com%2Fwixel%3Fref%3Dgithub"><picture><source media="(prefers-color-scheme: dark)" srcset="https://img.shields.io/badge/Add_to_Claude-ffffff?style=for-the-badge"><img alt="Add to Claude" src="https://img.shields.io/badge/Add_to_Claude-000000?style=for-the-badge"></picture></a>
  <a href="https://chatgpt.com/plugins/plugin_asdk_app_6a12aae311d8819191625c2e688b153f"><picture><source media="(prefers-color-scheme: dark)" srcset="https://img.shields.io/badge/Add_to_ChatGPT-ffffff?style=for-the-badge"><img alt="Add to ChatGPT" src="https://img.shields.io/badge/Add_to_ChatGPT-000000?style=for-the-badge"></picture></a>
  <a href="https://cursor.com/en-US/install-mcp?name=wixel&config=eyJ1cmwiOiJodHRwczovL21jcC53aXguY29tL3dpeGVsP3JlZj1jdXJzb3IifQ%3D%3D"><picture><source media="(prefers-color-scheme: dark)" srcset="https://img.shields.io/badge/Add_to_Cursor-ffffff?style=for-the-badge"><img alt="Add to Cursor" src="https://img.shields.io/badge/Add_to_Cursor-000000?style=for-the-badge"></picture></a>
  <a href="https://insiders.vscode.dev/redirect/mcp/install?name=wixel&config=%7B%22url%22%3A%22https%3A%2F%2Fmcp.wix.com%2Fwixel%3Fref%3Dvscode%22%2C%22type%22%3A%22http%22%7D"><picture><source media="(prefers-color-scheme: dark)" srcset="https://img.shields.io/badge/Add_to_VS_Code-ffffff?style=for-the-badge"><img alt="Add to VS Code" src="https://img.shields.io/badge/Add_to_VS_Code-000000?style=for-the-badge"></picture></a>

<br><br>

<a href="https://www.wix.com/wixel/explore/mcp"><b>Wixel MCP page</b></a> &nbsp;·&nbsp; <a href="#connect"><b>Connect</b></a> &nbsp;·&nbsp; <a href="#what-you-can-ask-for"><b>Examples</b></a> &nbsp;·&nbsp; <a href="#tools"><b>Tools</b></a> &nbsp;·&nbsp; <a href="#faq"><b>FAQ</b></a> &nbsp;·&nbsp; <a href="#support-and-privacy"><b>Support</b></a>

</div>

<br>

# Wixel MCP: AI design in Claude, ChatGPT, Cursor and other AI apps

**Wixel MCP** is the official [Model Context Protocol](https://modelcontextprotocol.io/introduction) (MCP) server for [Wixel](https://www.wix.com/wixel), the AI design studio by Wix. Add it to Claude, ChatGPT, Cursor, VS Code, Gemini or any other MCP client, and your AI app can create images, logos and brand kits, slide decks, videos, reels and stories, ads and social posts, game art and icons, documents and invitations, and run quick image edits such as background removal, upscaling and vectorizing.

You describe what you want in your AI app. Wixel makes it, and you get back links to the result, files you can save, and a link to keep editing it in Wixel.

<a href="https://www.wix.com/wixel/explore/mcp"><img src="assets/gallery.jpg" alt="Made with the Wixel MCP: logo concepts, a slide deck, a social post, an invitation set and a product shot" width="100%"></a>

## Wixel MCP at a glance

| | |
| --- | --- |
| **Server URL** | `https://mcp.wix.com/wixel` |
| **Type** | Remote MCP server, hosted by Wix. Nothing to install or run, and no API key. |
| **Transport** | Streamable HTTP |
| **Sign-in** | OAuth 2.1 in the browser, with your Wixel account |
| **Price** | Free to add. Creating uses Wixel credits, and a free account is enough to start. |
| **Works with** | Claude, ChatGPT, Cursor, VS Code, Claude Code, Antigravity, Gemini CLI, the Gemini app, Cline, Kiro, Goose, Codex, GitHub Copilot CLI, Devin Desktop (was Windsurf), Zed, Warp, Junie, and any other MCP client that supports remote servers |
| **MCP Registry name** | `com.wix/wixel` |

<a id="connect"></a>

## How to add Wixel to Claude, ChatGPT, Cursor and other AI apps

The server is hosted by Wix, so there is nothing to install or run:

```
https://mcp.wix.com/wixel
```

You sign in with your Wixel account the first time your AI app uses it. It's free to add. Creating uses Wixel credits, and a free account is enough to start.

| AI app | How to add Wixel |
| --- | --- |
| **Claude** | [Add to Claude](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Wixel&connectorUrl=https%3A%2F%2Fmcp.wix.com%2Fwixel%3Fref%3Dgithub): opens the Add custom connector dialog with the name and URL filled in. Or Settings → Connectors → Add custom connector, and paste the URL. |
| **ChatGPT** | Open [Wixel in the ChatGPT Plugins Directory](https://chatgpt.com/plugins/plugin_asdk_app_6a12aae311d8819191625c2e688b153f), click Add and sign in. Then ask ChatGPT to design with @Wixel. |
| **Cursor** | [Add to Cursor](https://cursor.com/en-US/install-mcp?name=wixel&config=eyJ1cmwiOiJodHRwczovL21jcC53aXguY29tL3dpeGVsP3JlZj1jdXJzb3IifQ%3D%3D) |
| **VS Code** | [Add to VS Code](https://insiders.vscode.dev/redirect/mcp/install?name=wixel&config=%7B%22url%22%3A%22https%3A%2F%2Fmcp.wix.com%2Fwixel%3Fref%3Dvscode%22%2C%22type%22%3A%22http%22%7D) |
| **Claude Code** | `claude mcp add --transport http wixel "https://mcp.wix.com/wixel?ref=claude-code"` |
| **Claude Code plugin** | `/plugin marketplace add wix/wixel-mcp`, then `/plugin install wixel@wixel-mcp` |
| **Antigravity** | `agy plugin install https://github.com/wix/wixel-mcp`, then sign in when Antigravity asks. |
| **Gemini CLI** | `gemini extensions install https://github.com/wix/wixel-mcp` |
| **Cline** | Add the server to Cline's MCP settings as in [llms-install.md](llms-install.md), or ask Cline to set it up from that file. |

### More AI apps

These apps connect to a hosted MCP server and open a browser window to sign in. The steps follow each app's own documentation.

| AI app | How to add Wixel |
| --- | --- |
| **Kiro** | [![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=wixel&config=%7B%22url%22%3A%22https%3A%2F%2Fmcp.wix.com%2Fwixel%3Fref%3Dkiro%22%7D) |
| **Goose** | `goose configure` → Add Extension → Remote Extension (Streamable HTTP), and paste `https://mcp.wix.com/wixel?ref=goose`. |
| **Codex** | Add the lines below to `~/.codex/config.toml`, then run `codex mcp login wixel`. |
| **GitHub Copilot CLI** | `copilot mcp add --transport http wixel "https://mcp.wix.com/wixel?ref=copilot-cli"` |
| **Devin Desktop** (was Windsurf) | `devin mcp add wixel "https://mcp.wix.com/wixel?ref=windsurf"`, then `devin mcp login wixel`. |
| **Zed** | Settings → AI → MCP Servers → Add Server → Add Remote Server, and paste `https://mcp.wix.com/wixel?ref=zed`. |
| **Warp** | Settings → Agents → MCP servers → Add, and paste `{ "wixel": { "url": "https://mcp.wix.com/wixel?ref=warp" } }`. |
| **Junie** (JetBrains) | Add the server to `~/.junie/mcp/mcp.json` as in [Any other MCP client](#any-other-mcp-client), with `https://mcp.wix.com/wixel?ref=junie`. Then open `/mcp`, pick Wixel and choose Authorize. |
| **Gemini app** | Open [Developer Mode](https://gemini.google.com/devmode), choose Create new, and enter `https://mcp.wix.com/wixel?ref=gemini-app` as the MCP server URL. |

Codex, in `~/.codex/config.toml`:

```toml
[mcp_servers.wixel]
url = "https://mcp.wix.com/wixel?ref=codex"
```

### Any other MCP client

Add this server to your MCP configuration:

```json
{
  "mcpServers": {
    "wixel": {
      "type": "http",
      "url": "https://mcp.wix.com/wixel?ref=github"
    }
  }
}
```

### Setting it up with an AI agent

Point your agent at [wix.com/wixel/explore/llms.txt](https://www.wix.com/wixel/explore/llms.txt): plain-text setup steps for each AI app, written for agents to read.

## What you can ask for

| What Wixel makes | Example prompt |
| --- | --- |
| **Logos** | "Make a logo for a neighborhood bakery called Rise." |
| **Slide decks and presentations** | "Create a 10-slide pitch deck for my climbing gym." |
| **Videos** | "Make a 15-second vertical video announcing our summer sale." |
| **Reels and stories** | "Make an Instagram reel that shows three ways to style this jacket." |
| **Ads and social posts** | "Create an ad for my coffee shop's new cold brew, for Instagram and Facebook." |
| **Game art and icons** | "Design the art for my puzzle game: a hero character, five enemies and an app icon." |
| **Invitations and documents** | "Design an invitation for a 40th birthday party." |
| **Brand kits** | "Create a brand from my website, then make an Instagram post with it." |
| **Image edits** (background removal, upscaling, vectorizing) | "Remove the background from these product photos." |
| **Changes to what it made** | "Make the logo blue" (a follow-up in the same conversation). |

Wixel may ask a question before it starts, for example which style you prefer. Your AI app shows the question and sends your answer back.

## Tools

Your AI app picks the tools itself. A request usually goes: send the request, check progress until it is done, then show the result or save its files.

| Tool                         | What it does                                                             |
| ---------------------------- | ------------------------------------------------------------------------ |
| `send_wixel_message`         | Send a request, a follow-up or an answer to Wixel.                       |
| `get_wixel_task`             | Check progress on a request until it is done.                            |
| `get_wixel_pending_question` | Show a question Wixel asked before it continues.                         |
| `get_wixel_asset_result`     | Show what Wixel made, with links to view and edit it.                    |
| `get_wixel_asset_files`      | Export what Wixel made as files (for example PNG, PDF or MP4).           |
| `get_wixel_image_upload`     | Let you pick images from your chat for Wixel to use.                     |
| `list_wixel_brands`          | List your brands, so a design can follow one of them.                    |
| `create_wixel_brand`         | Create a brand from your website or from a description.                  |
| `get_wixel_style_presets`    | List the slide styles a deck can use.                                    |
| `wixel_remove_background`    | Remove the background from one or more images.                           |
| `wixel_upscale_image`        | Enlarge an image to a higher resolution, keeping its content.            |
| `wixel_vectorize_image`      | Turn a logo, icon or flat illustration into a vector (SVG).              |
| `wixel_convert_image`        | Convert an image to PNG or JPEG.                                         |

<a id="design"></a>

## Wixel Design: the design-only connector

Wixel Design is a second address for the same server. It makes designs only: slide decks, documents, logos and brand kits. It does not make standalone images, video or audio, and it has no quick image edits. Use it where an AI app or a directory accepts design connectors but not media generation.

| | |
| --- | --- |
| **Server URL** | `https://mcp.wix.com/wixel-design` |
| **Makes** | Slide decks and presentations (with charts and diagrams), documents, logos, brand kits |
| **Does not make** | Standalone images or image edits, video, reels, audio. For these, use the full address, `https://mcp.wix.com/wixel`. |
| **Sign-in** | OAuth 2.1 in the browser, with your Wixel account |
| **Price** | Free to add. Creating uses Wixel credits, and a free account is enough to start. |

### How to add it

In Claude: [Add Wixel Design to Claude](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Wixel&connectorUrl=https%3A%2F%2Fmcp.wix.com%2Fwixel-design), or Settings → Connectors → Add custom connector, and paste the URL. In any other MCP client, add `https://mcp.wix.com/wixel-design` as a remote server, as in [Any other MCP client](#any-other-mcp-client).

### What you can ask for

| What it makes | Example prompt |
| --- | --- |
| **Slide decks** | "Create a 5-slide pitch deck for a coffee shop launch." |
| **Logos** | "Design a logo for a bakery called Crumb." |
| **Documents** | "Write a one-page company profile for a small architecture studio." |
| **Brand kits** | "Create a brand from my website, then make a deck with it." |
| **Changes to what it made** | "Make slide 2 shorter" (a follow-up in the same conversation). |

When a request is outside this, for example a photo or a video, Wixel Design says so in a sentence, makes nothing, and points to the full Wixel.

### Tools

| Tool | What it does | Changes data |
| --- | --- | --- |
| `send_wixel_message` | Send a request, a follow-up or an answer to Wixel. | Yes: starts a design in your Wixel account |
| `get_wixel_task` | Check progress on a request until it is done. | No |
| `get_wixel_pending_question` | Show a question Wixel asked before it continues. | No |
| `get_wixel_asset_result` | Show what Wixel made, with links to view and edit it. | No |
| `get_wixel_asset_files` | Export what Wixel made as files (for example PDF or PNG). | No |
| `get_wixel_image_upload` | Let you pick images from your chat for a design to use. | Yes: uploads the images you pick |
| `get_wixel_upload_urls` | Give upload addresses for files on your computer. | Yes: uploads the files you send |
| `get_wixel_style_presets` | List the slide styles a deck can use. | No |
| `list_wixel_brands` | List your brands, so a design can follow one of them. | No |
| `get_wixel_brand` | Read one brand's details, so a design can follow it. | No |
| `show_wixel_brand` | Show a brand in the chat. | No |
| `create_wixel_brand` | Create a brand from your website or from a description. | Yes: creates a brand in your Wixel account |

Everything it makes is saved in your Wixel account, where you can open, edit or delete it. Support and privacy are the same as for the full server: see [Support and privacy](#support-and-privacy).

## FAQ

### Is Wixel MCP free?

Adding Wixel MCP to your AI app is free. Creating uses Wixel credits, and a free Wixel account is enough to start.

### Which AI apps work with Wixel MCP?

Claude, ChatGPT, Cursor, VS Code, Claude Code, Antigravity, Gemini CLI, the Gemini app, Cline, Kiro, Goose, Codex, GitHub Copilot CLI, Devin Desktop, Zed, Warp and Junie, with steps for each under [How to add Wixel](#connect). Any other MCP client that supports remote servers over Streamable HTTP with OAuth can add `https://mcp.wix.com/wixel`.

### Do I need to install anything or get an API key?

No. Wixel MCP is a remote server hosted by Wix, so there is nothing to download, build or run, and no API key. You sign in with your Wixel account in the browser.

### How long does Wixel take to make something?

An image takes seconds; a slide deck or a video can take minutes. Your AI app checks progress and tells you where Wixel is.

### Can I change or keep editing what Wixel made?

Yes. Follow-ups in the same conversation keep the same characters, style and assets, so use one conversation per project. Everything made through Wixel MCP is also saved in your Wixel account, where you can open and edit it.

### Which file formats can I save?

Your AI app can export what Wixel made as files, for example PNG, PDF or MP4. Vectorizing gives you an SVG, and images can be converted to PNG or JPEG.

### Can Wixel MCP build a Wix website?

No. Wixel MCP makes designs, not websites. It can read your website and create designs for it, such as a brand kit, social posts, ads and images that match the site. This works with any website, whether or not it is built on Wix. To build or manage a Wix site from your AI app, use the [Wix MCP](https://github.com/wix/wix-mcp).

## Troubleshooting

- **Sign-in keeps failing or the tools disappear.** Remove the server from your AI app, add it again and sign in. If you switched Wix accounts, sign in with the account you want Wixel to use.
- **"Out of credits".** The reply includes a link to get more credits for your Wixel account.
- **A request seems stuck.** Ask your AI app to check the Wixel task again. A video can take several minutes.

## Support and privacy

- **Support:** [open an issue](https://github.com/wix/wixel-mcp/issues) in this repository, or contact [Wix Customer Care](https://support.wix.com/en/article/contacting-wix-customer-care-for-support).
- **Privacy:** the server is run by Wix. See the [Wix Privacy Policy](https://www.wix.com/about/privacy) and [Terms of Use](https://www.wix.com/about/terms-of-use).

## License

The files in this repository are released under the [MIT License](LICENSE). Use of Wixel itself is covered by the [Wix Terms of Use](https://www.wix.com/about/terms-of-use).

[![Wixel MCP connector](https://glama.ai/mcp/connectors/com.wix/wixel/badges/score.svg)](https://glama.ai/mcp/connectors/com.wix/wixel)

---

<div align="center">
  <a href="https://www.wix.com/wixel"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/wixel-logo-white.svg">
    <img alt="Wixel" src="assets/wixel-logo-black.svg" height="28">
  </picture></a>
  <br>
  <sub>The AI design studio by Wix</sub>
</div>
