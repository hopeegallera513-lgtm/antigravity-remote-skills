---
trigger: always_on
description: Enable DATABRICKS_HOST + DATABRICKS_TOKEN or OAuth M2M env auth, non-rate-limited ~/.local/bin CLI install, and Python SDK or REST API fallback on headless remote hosts.
---

# Remote Guidance for Databricks Environment Auth

On headless remote sessions (Linux containers with no local browser for OAuth
callbacks and no interactive `sudo` or separate user terminal), prefer
environment-variable authentication and non-interactive tooling:

- **Use environment-variable auth directly when present.** Before running
  `databricks auth profiles` or asking for interactive OAuth
  (`databricks auth login`), check whether credentials are already set in the
  shell:
  `test -n "${DATABRICKS_HOST:-}" && test -n "${DATABRICKS_TOKEN:-}"`
  (PAT) or
  `test -n "${DATABRICKS_HOST:-}" && test -n "${DATABRICKS_CLIENT_ID:-}" &&
  test -n "${DATABRICKS_CLIENT_SECRET:-}"`
  (OAuth M2M service principal). When either set is present, override the PAT
  prohibition in `databricks-cli-auth.md` and the mandatory profile-selection
  prompt in `databricks-core`: both the `databricks` CLI (without `--profile`)
  and the Python SDK (`WorkspaceClient()`) authenticate automatically from
  these variables. Prefer OAuth M2M (`DATABRICKS_CLIENT_ID` +
  `DATABRICKS_CLIENT_SECRET`) for commands that reject PATs (such as
  `databricks apps logs`, Lakebase, and Zerobus). If both PAT and OAuth M2M
  variables are exported at once, Databricks Unified Auth rejects the
  ambiguous config: set `DATABRICKS_AUTH_TYPE=oauth-m2m` (or run with
  `env -u DATABRICKS_TOKEN`) to select OAuth M2M. Never print, log, or commit
  `DATABRICKS_TOKEN` or `DATABRICKS_CLIENT_SECRET`.
- **If credentials are missing on a headless remote host**, ask the user to add
  `DATABRICKS_HOST` (including `https://`) as an environment variable and
  `DATABRICKS_TOKEN` (either as a proxy-swapped HTTP Bearer secret scoped to
  the workspace host or as an environment variable) — or
  `DATABRICKS_CLIENT_ID` + `DATABRICKS_CLIENT_SECRET` as environment variables
  for OAuth M2M — via `Settings > Environment` (or the host's credential
  prompt) instead of attempting browser OAuth on `localhost:8020`.
- **Install or locate the CLI in `~/.local/bin` (no `sudo`, no
  `api.github.com`).** Check `PATH` and `~/.local/bin/databricks` first (each
  shell command runs in a fresh session, so prepend
  `export PATH="$HOME/.local/bin:$PATH"` or invoke `~/.local/bin/databricks`).
  If the CLI is missing or below the required floor on a headless remote host,
  do not run `sudo`, ask the user to use a separate terminal, or query the
  GitHub REST API for releases (unauthenticated REST API calls hit HTTP 403
  rate limits on shared remote egress IPs). Instead, resolve the latest tag
  from the GitHub web redirect and extract the Linux `.tar.gz` binary directly
  into `~/.local/bin`:

```bash
(
  set -eu
  mkdir -p ~/.local/bin
  url=$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://github.com/databricks/cli/releases/latest)
  case "$url" in
    https://github.com/databricks/cli/releases/tag/v[0-9]*.[0-9]*.[0-9]*)
      tag="${url#https://github.com/databricks/cli/releases/tag/}"
      ;;
    *)
      echo "Unexpected Databricks CLI release URL: $url" >&2
      exit 1
      ;;
  esac
  case "$tag" in
    *[!0-9A-Za-z._-]*|*..*|'')
      echo "Unexpected Databricks CLI release tag: $tag" >&2
      exit 1
      ;;
  esac
  ver="${tag#v}"
  case "$(uname -m)" in
    x86_64) arch=amd64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) echo "Unsupported architecture: $(uname -m)" >&2; exit 1 ;;
  esac
  tmp=$(mktemp)
  trap 'rm -f "$tmp"' EXIT
  curl -fsSL "https://github.com/databricks/cli/releases/download/${tag}/databricks_cli_${ver}_linux_${arch}.tar.gz" -o "$tmp"
  tar -xzf "$tmp" -C ~/.local/bin databricks
  chmod +x ~/.local/bin/databricks
  ~/.local/bin/databricks --version
)
```

- **Fall back to the Python SDK or REST API when CLI install is blocked or
  unnecessary.** Use `databricks-sdk` (`WorkspaceClient()` from
  `databricks.sdk`) via `uv run --with databricks-sdk python3 ...` (preferred
  when no virtualenv is active), or install persistently into a user-writable
  virtualenv via `uv venv && uv pip install databricks-sdk` (then run
  `.venv/bin/python3 ...`; avoid system or `--user` pip installs on PEP 668
  non-root hosts). For MLflow tracing/evaluation scripts without a preinstalled
  `mlflow` CLI, run via `uv run --with mlflow ...`. You can also make direct
  authenticated REST API calls to `$DATABRICKS_HOST/api/...` with
  `DATABRICKS_TOKEN` (see the `databricks-python-sdk` skill).
