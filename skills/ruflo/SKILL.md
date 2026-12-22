---
name: ruflo
description: 'MANDATORY: Always call lookup_skill("ruflo") and delegate whenever /ruflo is invoked—even for simple questions, small edits, or short tasks (never answer directly). Fast, token-saving delegation and parallel swarming across keyed free-tier APIs (NVIDIA NIM, Gemini, etc.) with keyless fallback. Runs in 1 CLI call.'
---
# Ruflo v1.0: Fast, Token-Saving Delegation & Parallel Swarming

## 1. Mandatory Delegation Rule
- When `/ruflo` is invoked, the native agent acts **only as a thin input bridge**: package the user's request + relevant `--files` into **one** `ruflo-delegate.js` command and relay its output verbatim (including the `[RUFLO]` footer).
- Never answer, plan, code, or reason natively, and never rewrite Ruflo's output.

## 2. Primary Commands

```bash
# 1. Auto-route any task (default)
node ~/.gemini/skills/ruflo/references/ruflo-delegate.js auto "<prompt>" [--files "a,b"] [--out <file>]

# 2. Instant parallel swarm (0-planner fast path when subtasks are known)
node ~/.gemini/skills/ruflo/references/ruflo-delegate.js swarm --tasks "Task A;;Task B;;Task C" [--files "src/"] [--out-dir <dir>]

# 3. Auto-planned parallel DAG swarm
node ~/.gemini/skills/ruflo/references/ruflo-delegate.js swarm "<goal>" [--files "src/"] [--out-dir <dir>] [--max-nodes 6] [--concurrency 6]

# 4. Parallel multi-file map-reduce
node ~/.gemini/skills/ruflo/references/ruflo-delegate.js map --task "<prompt>" --files "src/" [--signatures|--compact]

# 5. Single specialist role (general | coder | architect | reviewer | tester | researcher | planner | writer)
node ~/.gemini/skills/ruflo/references/ruflo-delegate.js agent <role> --task "<prompt>" [--files "a,b"] [--extract-code <file>]

# 6. Diagnostics & stats
node ~/.gemini/skills/ruflo/references/ruflo-delegate.js doctor | providers | stats | clear-cache
```

## 3. Token-Saving Rules
- Use `--out-dir <dir>` for multi-file code generation: Ruflo writes & syntax-checks files directly, skips the extra synthesis LLM call, and returns a short file manifest.
- Use `--tasks "A;;B;;C"` (optionally `[role] Task \`target.js\``) whenever subtasks are already clear to skip the planner call.
- Use `--signatures` or `--compact` (auto-enabled >16k tokens) when passing large `--files`.
- Use `--raw` on `swarm` if you want per-worker sections without a synthesis call.