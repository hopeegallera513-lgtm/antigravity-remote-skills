---
name: design-revision
description: 'Modify an existing Designkit design or an uploaded design reference:
  change copy or colors, make a reference-guided redesign, or adapt the layout to
  new sizes. Use the existing room for revisions; not a new unrelated creative project.'
---

# Design Revision

Use the [bundled preset catalog](references/presets.json) to match the user's requested outcome, including natural-language phrases or an alias they explicitly use. Present a short menu only when asked to browse or when the goal is genuinely ambiguous. The local catalog supplies creative workflow guidance; it is not a live server catalog.

For the selected entry, load only its linked guide and [the MCP workflow](references/mcp-workflow.md). Reuse the user's supplied brief and materials. Ask only for missing inputs that affect the requested result. A complete creation or revision request should proceed without an extra planning ceremony.

Preserve the requested count, language, references, product facts and unchanged elements. Translate the chosen preset into a coherent task message using the existing MCP schemas. Do not add an invented `preset_id` argument, claim a native slash command was registered, or call a nonexistent preset-resolver tool.

Distinguish browsing, creative advice, generation, revision, status and preview. Browsing or critique alone must not submit a paid task. Return actual artifacts and the existing room's state; a chosen preset is not evidence of a completed design.

## Preset-specific guides

- [Revision Guide](references/revision-guide.md)

For partial slide-deck revisions, preserve the complete ordered page set,
including unchanged pages. Read [the PPTX export procedure](../get-started/references/pptx.md)
when the user requests an exported deck; the latest room response may contain
only revised pages.
