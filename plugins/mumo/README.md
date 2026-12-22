# mumo — Google Antigravity plugin

**Multi-model deliberation panel for Google Antigravity.** When your agent is about to make an architecture choice, design tradeoff, or security-sensitive change worth checking across labs, mumo runs a panel of frontier models in parallel — Claude, GPT, Grok, DeepSeek, Kimi, and more — and returns each model's full response plus typed cross-model reactions: what each model keeps, challenges, or wants explored in the others' claims.

## Requirements

- Google Antigravity (the Desktop app or the `agy` CLI).
- A Google account. Your first sign-in creates your mumo account, with free credit each month.
- mumo is available in the United States and Canada, excluding Quebec.

## Your data

Sessions run through this plugin are used only to answer your request. They are not used for Platform Improvement or Dataset Contribution. See the [Privacy Policy](https://mumo.chat/legal/privacy) and the [providers that serve each model](https://mumo.chat/legal/providers).

## Install

### In the Antigravity Desktop app

1. Install **mumo** from the Marketplace: in the app under **Customizations → Marketplace**, or with **Open in Antigravity** on the [Marketplace page](https://antigravity.google/docs/marketplace/?plugin=mumo#browse-marketplace-plugins).
2. Your browser opens to **Connect Google Antigravity to mumo**. Sign in with Google, click **Continue**, then **Allow access**.
3. On the Antigravity confirmation page, click **Copy to Clipboard**. Paste the code into the **Paste code** field on the plugin's **Accounts** tab and click **Submit**.

No API key and no terminal are needed. To sign in again later, open the mumo plugin page, go to **Accounts**, choose **Sign out** if it shows as connected, then **Sign in**.

### With the Antigravity CLI

```bash
agy plugin install mumo@antigravity-plugins-partners
```

Then start an `agy` session, open the plugin manager with `/plugin`, expand `mumo` under **Installed**, and choose **Sign in**. Complete the sign-in in your browser, copy the authorization code from the confirmation page, and paste it back into `agy`.

To install straight from this repository instead: `agy plugin install https://github.com/mumo-chat/mumo-antigravity`.

### Disconnecting

Choose **Sign out** on the plugin's **Accounts** tab, then remove **Google Antigravity** under **Settings → API Keys → Connected apps** at [mumo.chat/settings/api-keys](https://mumo.chat/settings/api-keys).

### Run your first panel

Start with a two-model panel. Ask Antigravity:

> Is there anything we've discussed recently, or in this project, that could benefit from another perspective? Give me a few options, then have Claude and GPT weigh in on the one I pick.

Pick one, and Antigravity sends it to both models through mumo. Each answers, then reacts to the other's answer: what it keeps, what it challenges, and what it wants explored. A round usually takes one to two minutes. You get a summary of where they agree and disagree, with a link to the full round on `mumo.chat`.

If nothing comes back, check that the plugin's **Accounts** tab shows you as signed in, then try again.

## Updating and removing

In the Desktop app, update or reinstall mumo from **Customizations → Marketplace**. With the CLI, uninstall and install again:

```bash
agy plugin uninstall mumo
agy plugin install mumo@antigravity-plugins-partners
```

Your sign-in is kept. To remove the plugin, uninstall it in the Desktop app or run `agy plugin uninstall mumo`; to also revoke its access to your mumo account, remove **Google Antigravity** under Connected apps as described above.

## Using the panel

mumo is at its best in the middle of the work, when your agent already holds the plan, the code and what you disagree about. You say one line. Your agent writes the full prompt from that context.

- **You have a plan.** "Before we move forward, share the plan with Claude and GPT via mumo. Ask them what we're missing."
- **You and your agent disagree.** "We're going in circles. Let's call a mumo panel and ask them to weigh in."
- **A design keeps growing.** "Get fresh eyes on this. Run a mumo panel and ask what we should cut."
- **You want a quick check.** "Use mumo to ask GPT if this approach holds up."

When you omit a model list, mumo seats a default panel of models from other labs, so you get independent perspectives alongside Gemini. A free account's default panel has two models; name others, such as Kimi or Grok, to add them. Antigravity calls `create_deliberation`, then `wait_for_round`, reads the grouped reactions first, summarizes the round with a link to the session on `mumo.chat`, and only appends another round when you agree.

## When to use mumo

**Run a panel** when something would benefit from multiple perspectives:

- Architecture decisions with non-obvious tradeoffs
- Plan or design review before commitment
- Pre-launch pressure tests
- Debugging that is still stuck after repeated attempts
- Adversarial review of a risky diff before commit (auth, payments, migrations)
- Strategy questions with multiple defensible framings

**Ask one model** when a single outside opinion is enough: a question for a specific lab's model, or a second read on a design choice or a stubborn bug.

Skip mumo for factual lookups, routine refactors, formatting, syntax help, or anything where writing a test is cheaper.

## What's in the box

- **`plugin.json`** — Antigravity plugin manifest (name, version, display metadata, suggested prompts).
- **`mcp_config.json`** — mumo MCP server config (Streamable HTTP against `https://mumo.chat/api/mcp/oauth` with browser OAuth sign-in; loads the four core deliberation tools eagerly and utility tools lazily).
- **`rules/AGENTS.md`** — a short rule telling the agent when to offer a panel. It only ever offers; you decide whether a round runs.
- **`skills/mumo/SKILL.md`** — the canonical skill teaching Antigravity how to use mumo: when to invoke, the deliberation loop (create → wait → read → summarize → append/stop), how to read reactions, how to write your own, and when to verify session creation.
- **`skills/mumo/playbooks/`** — cognitive-shape playbooks loaded on demand: `contested-decision`, `design-review`, `uncertainty-expansion`, `red-team`.
- **`skills/mumo/references/`** — reference docs: `reading-reactions`, `writing-reactions`, `model-selection`, `synthesis`, `takeaway`, `operating-notes`.
- **`assets/logo.png`** — mumo plugin icon.

## Links

- Product — https://mumo.chat
- Install guide — https://mumo.chat/install/antigravity
- MCP reference — https://mumo.chat/docs/mcp
- REST API — https://mumo.chat/docs/api
- Privacy Policy — https://mumo.chat/legal/privacy
- Terms of Service — https://mumo.chat/legal/terms
- Support — support@mumo.chat
- Issues — https://github.com/mumo-chat/mumo-antigravity/issues

## License

MIT
