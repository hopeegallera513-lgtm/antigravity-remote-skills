# GC AI plugin for Antigravity

**AI assistant for legal teams**

GC AI brings your legal work into Antigravity. Connect your GC AI workspace and put the AI built for in-house legal teams right in the chat. This plugin bundles a GC AI connector with workflow skills, so Antigravity can upload documents, run review playbooks, and answer questions grounded in your own files and legal brain.

Requests run as the authenticated GC AI user and are scoped to what that user can access. Usage is billed to your organization, the same as the rest of GC AI.

## What you can do with GC AI

- Ask legal questions and get answers grounded in your documents
- Draft contracts, memos, and emails
- Review and redline agreements
- Run your team's playbooks and automations
- Work with the files and projects in your workspace

## Bundled Components

- **MCP Server (`gc-ai`):** Connects to your GC AI workspace at `https://app.gc.ai/api/mcp` via OAuth.
- **Skills:**
  - `ask` — Ask legal questions grounded in your GC AI knowledge base and documents.
  - `review-document` — Run one or more documents through a GC AI review playbook and summarize findings.
  - `organize-matter` — Group documents into a GC AI project (matter) for scoped review and Q&A.
  - `analyze-vault` — Query, filter, analyze, and manage GC AI Contract Intelligence vaults.
- **Subagent:**
  - `gc-ai-analyst` — Autonomously runs end-to-end document reviews or legal research tasks in the background and reports back with cited findings.

## Example Prompts

- "Review this contract against my NDA playbook and flag the risky clauses"
- "Summarize the key obligations and deadlines in these uploaded agreements"
- "Which US state privacy laws are in effect or take effect within 12 months? Include dates and citations"
- "Which contracts in my vault renew in the next 90 days, and what are their notice deadlines?"

## Prerequisites

1. A GC AI account on a paid plan.
2. MCP access enabled for your organization under **Settings > API** in GC AI.
3. Antigravity and the `agy` CLI installed.

## Local Validation & Installation

```bash
agy plugin validate --strict .
agy plugin install .
agy plugin list
```

## Connecting

1. Open Antigravity and run `/plugin` (or open the plugin's MCP settings).
2. Expand `gc-ai` under **Installed** and choose **Sign in** to complete the GC AI OAuth flow in your browser.
3. Approve access and return to Antigravity. Every request runs scoped to your signed-in GC AI account (`https://app.gc.ai/api/mcp`).

## Legal
This plugin is provided under the MIT License, with no warranty. It is not part of the "Services" under the Service Agreement. Any use of the GC AI Platform through the plugin remains governed by gc.ai/service-agreement or gc.ai/terms, as applicable, and/or the customer's Order Form.
