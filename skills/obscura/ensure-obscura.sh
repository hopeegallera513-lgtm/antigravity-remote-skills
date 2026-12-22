#!/usr/bin/env bash
# ==============================================================================
# ensure-obscura.sh
# Idempotent installer/verifier for Obscura browser binaries in Linux VMs.
#
# Requirements:
#   - Detects architecture (x86_64-linux / aarch64-linux)
#   - Prefers stealth variant asset (obscura-<arch>-stealth.tar.gz)
#   - Fallback to standard variant if stealth asset download fails
#   - Verifies SHA256SUMS checksum
#   - Installs both `obscura` and `obscura-worker` into ~/.local/bin
#   - Fast-path exit (<100ms) if executable binaries already exist
# ==============================================================================

set -euo pipefail

REPO="h4ckf0r0day/obscura"
DEFAULT_VERSION="v0.2.9"
INSTALL_DIR="${OBSCURA_INSTALL_DIR:-$HOME/.local/bin}"
VERSION="${OBSCURA_VERSION:-$DEFAULT_VERSION}"
VARIANT="${OBSCURA_VARIANT:-stealth}"
FORCE_REINSTALL=0

# Parse arguments
while [[ $# -gt 0 ]]; do
  case "$1" in
    --force|-f)
      FORCE_REINSTALL=1
      shift
      ;;
    --version|-v)
      VERSION="$2"
      shift 2
      ;;
    --variant)
      VARIANT="$2"
      shift 2
      ;;
    --dir)
      INSTALL_DIR="$2"
      shift 2
      ;;
    --help|-h)
      echo "Usage: ensure-obscura.sh [options]"
      echo "Options:"
      echo "  --force, -f        Force reinstall even if binaries exist"
      echo "  --version, -v VER  Obscura version to install (default: $DEFAULT_VERSION)"
      echo "  --variant VAR      Asset variant: 'stealth' or 'standard' (default: stealth)"
      echo "  --dir DIR          Target binary installation directory (default: ~/.local/bin)"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

# Fast-path check for idempotency
OBSCURA_BIN="${INSTALL_DIR}/obscura"
WORKER_BIN="${INSTALL_DIR}/obscura-worker"

if [[ "$FORCE_REINSTALL" -eq 0 ]] && [[ -x "$OBSCURA_BIN" ]] && [[ -x "$WORKER_BIN" ]]; then
  echo "[ensure-obscura] Obscura binaries are present at ${INSTALL_DIR}"
  exit 0
fi

# Detect Architecture
RAW_ARCH="$(uname -m)"
case "$RAW_ARCH" in
  x86_64|amd64)
    ARCH_TAG="x86_64-linux"
    ;;
  aarch64|arm64)
    ARCH_TAG="aarch64-linux"
    ;;
  *)
    echo "[ensure-obscura] Error: Unsupported architecture '$RAW_ARCH'" >&2
    exit 1
    ;;
esac

echo "[ensure-obscura] Preparing installation for $ARCH_TAG (Version: $VERSION, Variant: $VARIANT)..."

# Ensure target directory exists
mkdir -p "$INSTALL_DIR"

# Temporary workspace setup
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

cd "$TMP_DIR"

# Build candidate asset filenames
if [[ "$VARIANT" == "stealth" ]]; then
  PRIMARY_ASSET="obscura-${ARCH_TAG}-stealth.tar.gz"
  FALLBACK_ASSET="obscura-${ARCH_TAG}.tar.gz"
else
  PRIMARY_ASSET="obscura-${ARCH_TAG}.tar.gz"
  FALLBACK_ASSET=""
fi

download_release_file() {
  local asset_name="$1"
  local ver="$2"
  local dest_path="$3"

  # Strategy 1: gh CLI
  if command -v gh &>/dev/null && gh auth status &>/dev/null; then
    if [[ "$ver" == "latest" ]]; then
      gh release download --repo "$REPO" --pattern "$asset_name" --dir "$TMP_DIR" --clobber &>/dev/null && return 0
    else
      gh release download "$ver" --repo "$REPO" --pattern "$asset_name" --dir "$TMP_DIR" --clobber &>/dev/null && return 0
    fi
  fi

  # Strategy 2: curl
  local download_url
  if [[ "$ver" == "latest" ]]; then
    download_url="https://github.com/${REPO}/releases/latest/download/${asset_name}"
  else
    download_url="https://github.com/${REPO}/releases/download/${ver}/${asset_name}"
  fi

  if curl -fsSL -o "$dest_path" "$download_url"; then
    return 0
  fi

  return 1
}

# Download Asset
TARGET_ASSET=""
echo "[ensure-obscura] Downloading ${PRIMARY_ASSET}..."
if download_release_file "$PRIMARY_ASSET" "$VERSION" "${TMP_DIR}/${PRIMARY_ASSET}"; then
  TARGET_ASSET="$PRIMARY_ASSET"
elif [[ -n "$FALLBACK_ASSET" ]]; then
  echo "[ensure-obscura] Stealth asset unavailable; attempting fallback to ${FALLBACK_ASSET}..."
  if download_release_file "$FALLBACK_ASSET" "$VERSION" "${TMP_DIR}/${FALLBACK_ASSET}"; then
    TARGET_ASSET="$FALLBACK_ASSET"
  fi
fi

if [[ -z "$TARGET_ASSET" ]]; then
  echo "[ensure-obscura] Error: Failed to download release asset for Obscura (${VERSION})" >&2
  exit 1
fi

# Download SHA256SUMS
echo "[ensure-obscura] Fetching checksums..."
if download_release_file "SHA256SUMS" "$VERSION" "${TMP_DIR}/SHA256SUMS"; then
  echo "[ensure-obscura] Verifying SHA256 checksum for ${TARGET_ASSET}..."
  if command -v sha256sum &>/dev/null; then
    (cd "$TMP_DIR" && sha256sum --ignore-missing -c SHA256SUMS)
  elif command -v shasum &>/dev/null; then
    EXPECTED_HASH="$(grep "$TARGET_ASSET" SHA256SUMS | awk '{print $1}')"
    ACTUAL_HASH="$(shasum -a 256 "${TMP_DIR}/${TARGET_ASSET}" | awk '{print $1}')"
    if [[ "$EXPECTED_HASH" != "$ACTUAL_HASH" ]]; then
      echo "[ensure-obscura] Error: Checksum mismatch for ${TARGET_ASSET}" >&2
      exit 1
    fi
  else
    echo "[ensure-obscura] Warning: Neither sha256sum nor shasum found; skipping checksum validation."
  fi
else
  echo "[ensure-obscura] Warning: Could not download SHA256SUMS file; proceeding without verification."
fi

# Extract and Install
echo "[ensure-obscura] Extracting binaries..."
tar -xzf "${TMP_DIR}/${TARGET_ASSET}" -C "$TMP_DIR"

if [[ ! -f "${TMP_DIR}/obscura" ]]; then
  echo "[ensure-obscura] Error: 'obscura' binary missing from extracted archive." >&2
  exit 1
fi

mv "${TMP_DIR}/obscura" "$OBSCURA_BIN"
chmod +x "$OBSCURA_BIN"

if [[ -f "${TMP_DIR}/obscura-worker" ]]; then
  mv "${TMP_DIR}/obscura-worker" "$WORKER_BIN"
  chmod +x "$WORKER_BIN"
else
  echo "[ensure-obscura] Warning: 'obscura-worker' not found in archive. Parallel scraping may be constrained."
fi

# Final Verification
if [[ -x "$OBSCURA_BIN" ]]; then
  INSTALLED_VER="$("$OBSCURA_BIN" --version 2>/dev/null || echo "obscura ready")"
  echo "[ensure-obscura] Successfully installed Obscura to ${INSTALL_DIR} (${INSTALLED_VER})"
else
  echo "[ensure-obscura] Error: Failed to install executable binary at ${OBSCURA_BIN}" >&2
  exit 1
fi
