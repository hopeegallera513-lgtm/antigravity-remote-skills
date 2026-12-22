#!/usr/bin/env bash
set -euo pipefail

# Ensure ~/.local/bin is present in PATH
LOCAL_BIN="$HOME/.local/bin"
if [[ ":$PATH:" != *":$LOCAL_BIN:"* ]]; then
  export PATH="$LOCAL_BIN:$PATH"
fi

# Locate ensure-obscura.sh script relative to obscura-run.sh location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENSURE_SCRIPT="$SCRIPT_DIR/ensure-obscura.sh"

# Silently run bootstrap script if either binary is missing
if ! command -v obscura &>/dev/null || ! command -v obscura-worker &>/dev/null; then
  if [[ -x "$ENSURE_SCRIPT" ]]; then
    "$ENSURE_SCRIPT" >/dev/null 2>&1
  elif [[ -f "$ENSURE_SCRIPT" ]]; then
    bash "$ENSURE_SCRIPT" >/dev/null 2>&1
  else
    ALT_ENSURE="$HOME/.gemini/skills/obscura/scripts/ensure-obscura.sh"
    if [[ -f "$ALT_ENSURE" ]]; then
      bash "$ALT_ENSURE" >/dev/null 2>&1
    else
      echo "Error: obscura missing and ensure-obscura.sh script not found at $ENSURE_SCRIPT" >&2
      exit 1
    fi
  fi
fi

# Hand off execution directly to obscura
exec obscura "$@"
