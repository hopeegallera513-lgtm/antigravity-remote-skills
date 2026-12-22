```markdown:home/antigravity/.gemini/skills/fast-anything/SKILL.md
---
name: fast-anything
description: Speed up a slow Python, Node.js/TypeScript, Ruby, Java, Kotlin, Go, PHP, C, C++, CUDA, Swift, C#, R or PowerShell app by porting its hottest pure functions to Rust and proving each port gives the same results on real recorded calls. Use when the user wants their Python code faster, asks about hot paths or profiling, or says "rewrite the slow part in Rust".
---
# fast-anything

The `fast-anything` v3.2.0 CLI provides a structured workflow for measuring, porting, verifying, and optimizing code.

## CLI Reference

### Measure
- `fast-anything inspect`: View detailed profiling data for the current project.
- `fast-anything init`: Initialize the `.fast/` configuration directory.
- `fast-anything scan`: Analyze the workload to identify hot paths.
- `fast-anything context`: Display current environment and project state.
- `fast-anything plan`: Generate a porting strategy based on current metrics.

### Optimize
- `fast-anything go`: Execute the full optimization pipeline for a target.
- `fast-anything prepare`: Set up the build environment for a specific port.
- `fast-anything verify`: Run recorded calls against the Rust implementation.

### Review
- `fast-anything status`: Show current porting progress and active swaps.
- `fast-anything history`: View past optimization runs and results.
- `fast-anything report`: Generate a performance summary.
- `fast-anything diff`: Compare original vs. ported implementation behavior.
- `fast-anything apply`: Commit a verified port to the active codebase.
- `fast-anything undo`: Revert a specific port or all changes.

### Setup
- `fast-anything doctor`: Verify toolchain, language support, and environment health.
- `fast-anything languages`: List supported languages and their status.
- `fast-anything mcp`: Configure MCP tool integration.

### Global Flags
- `--native`: Use native compilation optimizations.
- `--port`: Specify a target port ID.
- `--script`: Run in script/non-interactive mode.
- `--json`: Output results in JSON format.
- `--compact`: Use compact output for logs and reports.

## Workflow & Efficiency

1. **Scan**: Use `fast-anything scan -- <command>`.
   - **No 2% self-time cutoff**: Use *Estimated Runtime Savings* prioritization. A function with high total time but low self-time may still yield significant savings if the Expected Speedup Factor is high. Skip only if Estimated Runtime Savings is effectively zero.
2. **Port**: Use `fast-anything plan` and `fast-anything prepare`. Read `TASK.md` for argument/return values.
3. **Write Rust**: Ensure same semantics (Unicode/UTF-16/grapheme handling), use `with_capacity`, and avoid needless allocations.
4. **Verify**: `fast-anything verify` builds in release mode and replays recorded calls.
   - **Mandatory edge-case verification**: Integer overflow/underflow, Unicode/UTF-16/grapheme boundaries, NaN/Inf/float precision, and empty inputs must pass.
5. **Enable/Report**: Use `fast-anything apply` then `fast-anything report`.

## Smart Cache & Regression Detection

- **Smart cache invalidation**: Fresh scans trigger if file hashes, `git HEAD`, CLI arguments, toolchain versions, or language runtimes change.
- **FFI Overhead Check**: The CLI calculates the cost of crossing the language boundary. This is subtracted from the *Estimated Runtime Savings* formula:
  `(Total Self-Time * Expected Speedup Factor * Portability Factor) - Estimated FFI Overhead`.
- **Automatic regression detection**: After applying a port, the CLI compares benchmarks. If a regression is detected, it prompts to `fast-anything undo`.

## Rules
- Do not edit the original function; the swap is handled via generated glue.
- Do not enable a port that hasn't passed `verify`.
- If a function shows ✗ (I/O, randomness, globals), suggest refactoring pure logic into a separate module.
```