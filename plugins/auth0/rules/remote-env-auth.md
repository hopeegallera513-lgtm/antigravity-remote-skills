---
trigger: always_on
description: Enable AUTH0_CLI_AUTH_MODE=env, pinned non-sudo ~/.local/bin CLI and CheckMate installs, and Management API fallback on headless remote hosts.
---

# Remote Guidance for Auth0 Environment Auth and CLI

On headless remote sessions (Linux containers with no local browser, no OS
keychain, no Homebrew, and no interactive `sudo`), prefer environment-variable
authentication and user-writable tooling:

- **Use `AUTH0_CLI_AUTH_MODE=env` directly when Auth0 env vars are set.**
  Before running interactive `auth0 login` or device-code flows, check presence
  by variable name only:
  `test -n "${AUTH0_DOMAIN:-}" && (test -n "${AUTH0_API_TOKEN:-}" || (test -n "${AUTH0_CLIENT_ID:-}" && test -n "${AUTH0_CLIENT_SECRET:-}"))`.
  When set, run CLI commands with `AUTH0_CLI_AUTH_MODE=env` (and
  `--agent-mode` if needed) so credentials stay in memory and are never written
  to disk or an OS keychain. Never print, echo, log, write to disk (including
  `~/.auth0-checkmate.env`), commit, or ask the user to paste `AUTH0_API_TOKEN`,
  `AUTH0_CLIENT_SECRET`, or `AUTH0CHECKMATE_CLIENT_SECRET` in chat.
- **If credentials are missing on a headless remote host**, ask the user to add
  `AUTH0_DOMAIN` plus either `AUTH0_API_TOKEN` or `AUTH0_CLIENT_ID` and
  `AUTH0_CLIENT_SECRET` via `Settings > Environment` (or the host's credential
  prompt; never ask the user to paste secrets in chat) instead of blocking on
  browser/device-code `auth0 login`. For purely local code tasks (adding SDKs,
  debugging, migration, or Terraform authoring), proceed without tenant
  credentials.
- **Install or locate the `auth0` CLI in `~/.local/bin` (no `brew`, `sudo`, or
  piped install scripts).** Check `PATH` and `"$HOME/.local/bin/auth0"` first
  (each shell command runs in a fresh session, so prepend
  `export PATH="$HOME/.local/bin:$PATH"` or invoke `"$HOME/.local/bin/auth0"`).
  When missing on Linux, ask for explicit user confirmation before installing
  and override `brew`, `install.sh` (never pipe remote scripts to `sh`),
  `-b /usr/local/bin`, and `sudo mv ./auth0 /usr/local/bin`: download the pinned
  `v1.40.0` Linux `.tar.gz` from `github.com/auth0/auth0-cli/releases`
  (`auth0-cli_1.40.0_Linux_x86_64.tar.gz` SHA-256
  `2c4324297dae5b3c94030fd336b08c48f91fec01fa8fc43439547c3faac31dcf`, or
  `auth0-cli_1.40.0_Linux_arm64.tar.gz` SHA-256
  `73ca4e6cd7a46d935f8497a3b46a09131ad851aa51f00ea20f7a880eade1c6e7`),
  verify its SHA-256 checksum before extracting `auth0` into `~/.local/bin`
  (`mkdir -p "$HOME/.local/bin"`), or when Go >= 1.26 is available run:

  ```bash
  GOBIN="$HOME/.local/bin" \
    go install github.com/auth0/auth0-cli/cmd/auth0@v1.40.0
  ```
- **Run CheckMate (`a0checkmate`) and PDF rendering non-interactively.** Check
  `PATH` and `"$HOME/.local/bin/a0checkmate"` first. If missing, ask for
  explicit user confirmation before installing (noting CheckMate installs
  Puppeteer) and install the pinned package without `sudo`: run
  `npm install -g @auth0/auth0-checkmate@1.9.3` when `npm prefix -g` is
  user-writable, else
  `npm install -g --prefix "$HOME/.local" @auth0/auth0-checkmate@1.9.3` (then
  prepend `export PATH="$HOME/.local/bin:$PATH"` or invoke
  `"$HOME/.local/bin/a0checkmate"`). Always pass
  `AUTH0CHECKMATE_DISABLE_PDF_REPORTING=true`,
  `AUTH0CHECKMATE_SHOW_VALIDATORS=false`, an absolute
  `AUTH0CHECKMATE_FILE_PATH`, and `AUTH0CHECKMATE_DOMAIN` /
  `AUTH0CHECKMATE_CLIENT_ID` / `AUTH0CHECKMATE_CLIENT_SECRET` via process
  environment (reusing `AUTH0_*` when already set, without writing secrets to
  `~/.auth0-checkmate.env`) so `a0checkmate` does not block on interactive
  prompts. Resolve `scripts/render_pdf.sh` relative to the loaded `auth0`
  `SKILL.md` directory instead of relying on `$CLAUDE_SKILL_DIR`.
- **Fall back to direct Management API v2 REST calls and handle restricted
  network egress cleanly.** When CLI installation is blocked or unnecessary,
  verify `AUTH0_DOMAIN` is a valid bare hostname (no scheme, path, `@`, or
  whitespace) and call `https://$AUTH0_DOMAIN/api/v2/...` with a Bearer token
  (from `AUTH0_API_TOKEN` or a token exchange) passed via stdin/config (e.g.,
  `curl --config -`, never `-v` or CLI-arg secrets). If outbound requests to
  `github.com`, `release-assets.githubusercontent.com`, `registry.npmjs.org`,
  `auth0.com`, or `*.auth0.com` fail in a restricted network mode, report the
  blocked hosts so the user can allowlist them or switch to open network mode,
  and continue any offline SDK/code work.
