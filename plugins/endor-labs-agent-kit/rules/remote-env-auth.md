---
trigger: always_on
description: Enable ENDOR_API_CREDENTIALS_KEY/SECRET and ENDOR_TOKEN env auth, non-sudo ~/.local/bin endorctl install, and subagent artifact helper fallback on headless remote hosts.
---

# Remote Guidance for Endor Labs Environment Auth

On headless remote sessions (Linux containers with no local browser for
OAuth/SSO callbacks, no separate user terminal, and no `agy` CLI), prefer
environment-variable authentication, non-interactive CLI setup, and direct
packaged-helper resolution:

- **Use `ENDOR_API_CREDENTIALS_KEY` + `ENDOR_API_CREDENTIALS_SECRET` (or
  `ENDOR_TOKEN`) directly when present.** Before suggesting browser or SSO
  login (`endorctl init`), check presence by key name only:
  `test -n "${ENDOR_API_CREDENTIALS_KEY:-}" && test -n "${ENDOR_API_CREDENTIALS_SECRET:-}"`
  (or `test -n "${ENDOR_TOKEN:-}"`), plus `test -n "${ENDOR_NAMESPACE:-}"` and
  optional `ENDOR_API` (for EU tenants, `https://api.eu.endorlabs.com`). Never
  print, echo, log, write, or ask the user to paste secret values.
- **If credentials are missing on a headless remote host**, ask the user to add
  `ENDOR_API_CREDENTIALS_KEY`, `ENDOR_API_CREDENTIALS_SECRET` (or
  `ENDOR_TOKEN`), and `ENDOR_NAMESPACE` via `Settings > Environment` (or the
  host's credential prompt) instead of attempting browser or SSO login. Note
  that restricted outbound networks must allow `api.endorlabs.com` (or
  `api.eu.endorlabs.com` for EU tenants) or run in Turbo mode to download
  `endorctl` and query Endor APIs.
- **Locate or install `endorctl` in `~/.local/bin` (no `sudo`).** Check `PATH`
  and `~/.local/bin/endorctl` first (each shell command runs in a fresh
  session, so prepend `export PATH="$HOME/.local/bin:$PATH"` or invoke
  `~/.local/bin/endorctl`). If missing, only install after explicit user
  approval; on Linux x86_64, prefer direct binary download into
  `~/.local/bin/endorctl` from
  `https://api.endorlabs.com/download/latest/endorctl_linux_amd64` with
  SHA-256 verification against
  `https://api.endorlabs.com/sha/latest/endorctl_linux_amd64` (using
  `api.eu.endorlabs.com` for EU tenants) instead of Homebrew or global `npm`.
- **Keep subagent `artifact_summarizer_path` and `--agent-id` attribution
  working.** When delegating to an Endor subagent (`@cicd-posture`,
  `@ai-sast-remediation`, etc.) and `artifact_summarizer_path` is in context,
  pass `artifact_summarizer_path=<path>` in the subagent prompt. Inside any
  Endor subagent where `artifact_summarizer_path` was not injected by a hook,
  use `/opt/antigravity/plugins/endor-labs-agent-kit/runtime/summarize_endor_artifact.py`
  when that file exists before recording a missing-helper gap. Always invoke
  read-only API queries as `endorctl agent api --agent-id <canonical-agent-id>`
  (never bare `endorctl api` or missing `--agent-id`).
- **Skip local CLI plugin and stdio MCP host-config edits on remote hosts.** Do
  not suggest `agy plugin` commands (plugins are managed via Customizations) or
  edit host MCP config files for `npx -y endorctl ai-tools mcp-server`; continue
  with CLI-first `endorctl agent api` workflows where supported, or record
  missing MCP tools (such as `get_endor_vulnerability`) in `data_gaps`.
