---
name: sculta
description: Create, modify, inspect, render, and export watertight 3D polyhedral models in milliseconds using Sculta (a ~1.7 MB native / ~0.8 MB WASM pure-Rust headless 3D modeling engine). Use whenever a task involves 3D mesh/CAD generation, mechanical parts, gears, enclosures, brackets, threads, lofts, pipes, booleans, .glb/analytic B-Rep .step/.3mf/.stl/.obj/.blend export, 4-view .png studio previews, or dimensioned .svg engineering blueprints.
---

# Sculta — Headless 3D Modeling Skill

Sculta is a lightweight pure-Rust headless 3D modeling engine (~1.7 MB native / ~0.8 MB WASM) built for AI agents. It evaluates a compact declarative pipe language (`Sculta-Pipe`) into strict, watertight polyhedral solid geometry in ~5–17 ms with zero GPU required.

## Quick-Start Checklist
1. **Initialize:** Set `units("mm")` (or `usd`) at the top of your script.
2. **Define:** Use `def` macros for reusable parts and `let` for scoped variables.
3. **Eval:** Use `eval` (MCP) or `sculta eval` (CLI) with `--scene` to export assemblies.
4. **Verify:** Check `WT=ok` and `NM=0` in the returned diff.
5. **Export:** Use `--out` for files and `--render` for studio previews.

## 1. Choose Your Interface

### Option A — MCP Server (Iterative Modeling)
Connect `sculta-mcp` (native binary) or `npx -y -p sculta-3d sculta-mcp`.
- `eval` — **Parameters:** `strict` (bool), `on_error` ("continue" | "rollback"), `log` (bool), `out` (list), `scene` (bool), `view` (string).
- `inspect` — Read invariants, `lint: true` (craftsmanship + contact graph), or load `topic`.
- `tx` — `checkpoint`, `rollback`, `undo`, `reset`.
- `export` — Export to `.glb`, `.step`, `.3mf`, `.stl`, `.obj`, `.usd`, `.svg`, `.png`, `.blend`.

### Option B — CLI (Unix Pipes & Batching)
```bash
# --recover: skip failed ops and continue
# --log: output JSONL session journal
# --batch: process multiple files
# --unit: set scale (e.g., --unit mm, --unit usd)
sculta eval --recover --log session.jsonl --scene --out scene.glb <<'EOF'
units("mm")
...
EOF

# Batch multiple scripts sequentially
sculta batch part1.sculta part2.sculta assembly.sculta
```

## 2. Sculta-Pipe Language Extensions

### Conditional Expressions (`if`/`else`)
Inline ternary: `if cond then expr_a else expr_b`.
- Chains: `if a then x else if b then y else z`.

### Variable Bindings (`let`)
Scoped local binding: `let x = expr in body`.
- `x` is visible only inside `body`; does not persist across MCP `eval` calls.

### Typed Macro Definitions
```sculta
def name(p1: type, p2: type=default) -> return_type = expr
```

## 3. Error Recovery & Agentic Workflows
- **`on_error: "continue"` (MCP) / `--recover` (CLI):** Collects errors, returns a partial scene, and logs warnings instead of aborting.
- **Agentic Retry Pattern:**
  1. `eval` with `on_error: "continue"`.
  2. If `WT != "ok"` or `NM > 0`, inspect the error log.
  3. Adjust parameters or geometry logic.
  4. Re-eval.
- **Transactional `tx`:** Use `tx(action="checkpoint", tag="v1")` before risky operations.

## 4. Troubleshooting & Gotchas
| Symptom | Probable Cause | Resolution |
| :--- | :--- | :--- |
| `WT=fail` or `NM > 0` | Coplanar faces | Overlap parts by `0.01` units. |
| Part missing in export | Missing `--scene` flag | Use `scene: true` (MCP) or `--scene` (CLI). |
| Scale mismatch | Unit mismatch | Explicitly set `units("mm")` or `units("in")`. |
| `SyntaxError` in `if` | Missing keywords | Use `if condition then expr_a else expr_b`. |
| `TypeError` in macro | Argument mismatch | Check `inspect()` for expected types. |

- **Through-cuts:** Always make cutting cylinders/boxes taller than the target solid to avoid grazing coplanar ambiguity.
- **Overlapping joins:** Overlap solids slightly (`0.02` units) rather than kissing at an exact zero-thickness plane.
- **Bevel order:** Apply `bevel` *before* `shell` when hollowing an enclosure.
- **Units:** `unit("mm")` is an alias for `units("mm")`. Use `units("usd")` for USD-scale scenes.
