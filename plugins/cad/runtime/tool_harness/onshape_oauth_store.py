"""Onshape OAuth2 app config, PKCE helpers, and secret-store token persistence."""

from __future__ import annotations

import base64
from collections.abc import Mapping, Sequence
import hashlib
import json
import os
import pathlib
import secrets
import sys
import time
from typing import Any
import urllib.parse

# pylint: disable=g-import-not-at-top
if (
    __name__.startswith("_gemcad_dynamic_")
    and "_gemcad_dynamic_onshape_policy" in sys.modules
):
  _policy: Any = sys.modules["_gemcad_dynamic_onshape_policy"]
else:
  try:
    from tool_harness import onshape_policy as _policy
  except ImportError:
    try:
      from tool_harness import onshape_policy as _policy  # type: ignore[no-redef]
    except ImportError:
      import onshape_policy as _policy  # type: ignore[no-redef]
# pylint: enable=g-import-not-at-top

ONSHAPE_OAUTH_AUTHORIZE_URL = _policy.ONSHAPE_OAUTH_AUTHORIZE_URL
ONSHAPE_OAUTH_DEFAULT_REDIRECT_URI = _policy.ONSHAPE_OAUTH_DEFAULT_REDIRECT_URI
ONSHAPE_OAUTH_DEFAULT_SCOPE = _policy.ONSHAPE_OAUTH_DEFAULT_SCOPE
ONSHAPE_OAUTH_PRE_EXPIRY_SKEW_S = _policy.ONSHAPE_OAUTH_PRE_EXPIRY_SKEW_S
ONSHAPE_OAUTH_STORAGE_VERSION = _policy.ONSHAPE_OAUTH_STORAGE_VERSION
ONSHAPE_OAUTH_TOKEN_URL = _policy.ONSHAPE_OAUTH_TOKEN_URL
_INVALID_TOKEN_PLACEHOLDERS = _policy._INVALID_TOKEN_PLACEHOLDERS  # pylint: disable=protected-access
_OAUTH_SECRET_HOST_RE = _policy._OAUTH_SECRET_HOST_RE  # pylint: disable=protected-access
_ONSHAPE_OAUTH_LOCK = _policy._ONSHAPE_OAUTH_LOCK  # pylint: disable=protected-access
_ONSHAPE_OAUTH_MAX_PENDING_STATES = _policy._ONSHAPE_OAUTH_MAX_PENDING_STATES  # pylint: disable=protected-access
_ONSHAPE_OAUTH_PKCE_TTL_S = _policy._ONSHAPE_OAUTH_PKCE_TTL_S  # pylint: disable=protected-access
_allow_loopback_for_testing = _policy._allow_loopback_for_testing  # pylint: disable=protected-access
_get_secret_store_value = _policy._get_secret_store_value  # pylint: disable=protected-access
_has_control_chars = _policy._has_control_chars  # pylint: disable=protected-access
_is_allowed_onshape_hostname = _policy._is_allowed_onshape_hostname  # pylint: disable=protected-access
_is_loopback_host = _policy._is_loopback_host  # pylint: disable=protected-access
_normalize_oauth_host_key = _policy._normalize_oauth_host_key  # pylint: disable=protected-access
_parse_and_validate_url_authority = _policy._parse_and_validate_url_authority  # pylint: disable=protected-access
_resolve_facade_override = _policy._resolve_facade_override  # pylint: disable=protected-access
_resolve_plugin_data_dir = _policy._resolve_plugin_data_dir  # pylint: disable=protected-access
_validate_non_citc_path = _policy._validate_non_citc_path  # pylint: disable=protected-access
get_default_base_url = _policy.get_default_base_url
secret_store = _policy.secret_store


def resolve_onshape_oauth_path(
    explicit_path: str = "", *, for_read: bool = False
) -> pathlib.Path:
  """Resolves the per-host OAuth2 token store path (never inside CitC)."""
  raw = (
      explicit_path or os.environ.get("GEMCAD_ONSHAPE_OAUTH_PATH", "")
  ).strip()
  if raw:
    target = pathlib.Path(raw)
  else:
    legacy = pathlib.Path.home() / ".config" / "gemcad" / "onshape_oauth.json"
    data_dir = _resolve_plugin_data_dir()
    if data_dir is not None:
      primary = data_dir / "onshape_oauth.json"
      if for_read and not primary.is_file() and legacy.is_file():
        target = legacy
      else:
        target = primary
    else:
      target = legacy
  return _validate_non_citc_path(target, label="Onshape OAuth2 tokens")


def resolve_onshape_oauth_app_path(
    explicit_path: str = "", *, for_read: bool = False
) -> pathlib.Path:
  """Resolves the Onshape OAuth2 app configuration file path."""
  raw = (
      explicit_path or os.environ.get("GEMCAD_ONSHAPE_OAUTH_APP_PATH", "")
  ).strip()
  if raw:
    return pathlib.Path(os.path.abspath(os.path.expanduser(raw)))
  legacy = pathlib.Path.home() / ".config" / "gemcad" / "onshape_oauth_app.json"
  data_dir = _resolve_plugin_data_dir()
  if data_dir is not None:
    primary = data_dir / "onshape_oauth_app.json"
    if for_read and not primary.is_file() and legacy.is_file():
      return legacy
    return primary
  return legacy


def load_onshape_oauth_app_config(
    *,
    client_id: str = "",
    client_secret: str = "",
    redirect_uri: str = "",
    authorize_url: str = "",
    token_url: str = "",
    scope: str = "",
    app_config_path: str = "",
) -> dict[str, str]:
  """Loads Onshape OAuth2 app config from args, env vars, keychain, and JSON."""
  file_data: dict[str, str] = {}
  cfg_path = resolve_onshape_oauth_app_path(app_config_path, for_read=True)
  source = ""
  if cfg_path.is_file():
    try:
      parsed = json.loads(cfg_path.read_text(encoding="utf-8"))
      if isinstance(parsed, Mapping):
        for key, value in parsed.items():
          if value is not None:
            file_data[str(key)] = str(value).strip()
        source = f"oauth_app_file:{cfg_path.name}"
    except (OSError, ValueError):
      pass

  env_client_id = os.environ.get("GEMCAD_ONSHAPE_OAUTH_CLIENT_ID", "").strip()
  env_client_secret = os.environ.get(
      "GEMCAD_ONSHAPE_OAUTH_CLIENT_SECRET", ""
  ).strip()
  env_redirect_uri = os.environ.get(
      "GEMCAD_ONSHAPE_OAUTH_REDIRECT_URI", ""
  ).strip()
  env_authorize_url = os.environ.get(
      "GEMCAD_ONSHAPE_OAUTH_AUTHORIZE_URL", ""
  ).strip()
  env_token_url = os.environ.get("GEMCAD_ONSHAPE_OAUTH_TOKEN_URL", "").strip()
  env_scope = os.environ.get("GEMCAD_ONSHAPE_OAUTH_SCOPE", "").strip()

  resolved_client_id = (
      client_id.strip() or env_client_id or file_data.get("client_id", "")
  )
  resolved_client_secret = (
      client_secret.strip()
      or env_client_secret
      or _get_secret_store_value("onshape.oauth_client_secret")
      or file_data.get("client_secret", "")
  )
  resolved_redirect_uri = (
      redirect_uri.strip()
      or env_redirect_uri
      or file_data.get("redirect_uri", "")
      or ONSHAPE_OAUTH_DEFAULT_REDIRECT_URI
  )
  resolved_authorize_url = (
      authorize_url.strip()
      or env_authorize_url
      or file_data.get("authorize_url", "")
  )
  resolved_token_url = (
      token_url.strip() or env_token_url or file_data.get("token_url", "")
  )
  resolved_scope = (
      scope.strip()
      or env_scope
      or file_data.get("scope", "")
      or ONSHAPE_OAUTH_DEFAULT_SCOPE
  )
  if client_id.strip():
    source = "explicit_args"
  elif env_client_id:
    source = "environment"

  return {
      "client_id": resolved_client_id,
      "client_secret": resolved_client_secret,
      "redirect_uri": resolved_redirect_uri,
      "authorize_url": resolved_authorize_url,
      "token_url": resolved_token_url,
      "scope": resolved_scope,
      "source": source or "unconfigured",
      "app_config_path": str(cfg_path),
  }


def _resolve_oauth_endpoints(
    base_url: str,
    app_cfg: Mapping[str, str],
    *,
    allow_loopback: bool = False,
) -> tuple[str, str]:
  """Resolves Onshape OAuth2 authorize and token endpoint URLs."""
  clean_base = (base_url or get_default_base_url()).strip().rstrip("/")
  parsed = urllib.parse.urlparse(clean_base)
  is_loopback = bool(
      (allow_loopback or _allow_loopback_for_testing())
      and _is_loopback_host(parsed.hostname or "")
  )
  default_auth = (
      f"{clean_base}/oauth/authorize"
      if is_loopback
      else ONSHAPE_OAUTH_AUTHORIZE_URL
  )
  default_token = (
      f"{clean_base}/oauth/token" if is_loopback else ONSHAPE_OAUTH_TOKEN_URL
  )
  return (
      str(app_cfg.get("authorize_url") or "").strip() or default_auth,
      str(app_cfg.get("token_url") or "").strip() or default_token,
  )


def _prune_pending_pkce(
    pending_map: Mapping[str, Any], *, now: float | None = None
) -> dict[str, dict[str, Any]]:
  """Removes expired PKCE entries and bounds total stored states."""
  current_time = time.time() if now is None else float(now)
  fresh: list[tuple[float, str, dict[str, Any]]] = []
  for state_key, record in pending_map.items():
    if not isinstance(record, Mapping):
      continue
    try:
      created_at = float(record.get("created_at") or 0.0)
    except (TypeError, ValueError):
      created_at = 0.0
    if (current_time - created_at) > _ONSHAPE_OAUTH_PKCE_TTL_S:
      continue
    fresh.append((created_at, str(state_key), dict(record)))
  fresh.sort(key=lambda item: item[0], reverse=True)
  kept = fresh[:_ONSHAPE_OAUTH_MAX_PENDING_STATES]
  return {state_key: record for _, state_key, record in kept}


def _oauth_secret_key(host_key: str, token_kind: str) -> str:
  """Returns the normalized SecretStore key for a per-host OAuth2 token."""
  clean_host = _OAUTH_SECRET_HOST_RE.sub(
      "_", (host_key or "").strip().lower()
  ).strip("._-")
  if not clean_host or ".." in clean_host:
    clean_host = hashlib.sha256((host_key or "").encode("utf-8")).hexdigest()[
        :24
    ]
  if len(clean_host) > 80:
    digest = hashlib.sha256(clean_host.encode("utf-8")).hexdigest()[:12]
    clean_host = f"{clean_host[:67]}_{digest}"
  return f"onshape.oauth.{clean_host}.{token_kind}"


def _resolve_oauth_secret_store(
    store_path: pathlib.Path, *, explicit_oauth_path: str = ""
) -> Any:
  """Returns a `SecretStore` scoped to the active OAuth token store."""
  if secret_store is None:
    raise RuntimeError(
        "GemCAD SecretStore is unavailable; refusing to persist plaintext"
        " Onshape OAuth2 tokens."
    )
  raw_explicit = (
      explicit_oauth_path or os.environ.get("GEMCAD_ONSHAPE_OAUTH_PATH", "")
  ).strip()
  if raw_explicit:
    data_dir: pathlib.Path | None = store_path.parent
  else:
    data_dir = _resolve_plugin_data_dir()
  return secret_store.SecretStore(data_dir=data_dir)


def _load_oauth_token_from_secret_store(
    store_obj: Any, secret_key: str, expected_base_url: str
) -> str:
  """Reads an origin-bound OAuth2 token from `SecretStore` (fails closed)."""
  clean_key = str(secret_key or "").strip()
  clean_expected = str(expected_base_url or "").strip()
  if not clean_key or not clean_expected:
    return ""
  try:
    if not store_obj.verify_origin_binding(clean_key, clean_expected):
      return ""
    val = store_obj.get_secret(clean_key)
    return str(val).strip() if val else ""
  except (OSError, ValueError, RuntimeError):
    return ""


def _read_oauth_store(path_obj: pathlib.Path) -> dict[str, Any]:
  """Reads and normalizes the per-host OAuth2 JSON store."""
  empty: dict[str, Any] = {
      "storage_version": ONSHAPE_OAUTH_STORAGE_VERSION,
      "hosts": {},
      "pending_pkce": {},
      "default_host": "",
  }
  if not path_obj.is_file():
    return empty
  try:
    raw_obj = json.loads(path_obj.read_text(encoding="utf-8"))
  except (OSError, ValueError):
    return empty
  if not isinstance(raw_obj, Mapping):
    return empty
  raw_hosts = raw_obj.get("hosts")
  hosts: dict[str, dict[str, Any]] = {}
  if isinstance(raw_hosts, Mapping):
    for host_key, entry in raw_hosts.items():
      if isinstance(entry, Mapping):
        hosts[str(host_key).strip().lower()] = dict(entry)
  raw_pending = raw_obj.get("pending_pkce")
  pending_pkce = (
      _prune_pending_pkce(raw_pending)
      if isinstance(raw_pending, Mapping)
      else {}
  )
  default_host = str(raw_obj.get("default_host") or "").strip().lower()
  try:
    storage_version = int(raw_obj.get("storage_version") or 1)
  except (TypeError, ValueError):
    storage_version = 1
  return {
      "storage_version": storage_version,
      "hosts": hosts,
      "pending_pkce": pending_pkce,
      "default_host": default_host,
  }


def _needs_oauth_store_v2_migration(store: Mapping[str, Any]) -> bool:
  """Returns True if any host entry still holds plaintext tokens or v1 schema."""
  if int(store.get("storage_version") or 1) < ONSHAPE_OAUTH_STORAGE_VERSION:
    return True
  hosts = store.get("hosts")
  if isinstance(hosts, Mapping):
    for entry in hosts.values():
      if not isinstance(entry, Mapping):
        continue
      if (
          "access_token" in entry
          or "refresh_token" in entry
          or int(entry.get("storage_version") or 1)
          < ONSHAPE_OAUTH_STORAGE_VERSION
      ):
        return True
  return False


def _migrate_v1_oauth_store_locked(
    store: dict[str, Any],
    store_path: pathlib.Path,
    *,
    explicit_oauth_path: str = "",
    rewrite_paths: Sequence[pathlib.Path] = (),
) -> tuple[dict[str, Any], bool]:
  """Migrates v1 plaintext OAuth tokens into `SecretStore` and strips disk JSON."""
  hosts = store.get("hosts")
  if not isinstance(hosts, dict):
    return store, False
  migrated = (
      int(store.get("storage_version") or 1) < ONSHAPE_OAUTH_STORAGE_VERSION
  )
  store_obj: Any = None
  new_hosts: dict[str, dict[str, Any]] = {}
  for host_key, raw_entry in hosts.items():
    if not isinstance(raw_entry, Mapping):
      continue
    raw_access = str(raw_entry.get("access_token") or "").strip()
    raw_refresh = str(raw_entry.get("refresh_token") or "").strip()
    entry_base = (
        str(raw_entry.get("base_url") or f"https://{host_key}")
        .strip()
        .rstrip("/")
    )
    access_key_name = _oauth_secret_key(host_key, "access_token")
    refresh_key_name = _oauth_secret_key(host_key, "refresh_token")
    if raw_access or raw_refresh:
      if not entry_base or _normalize_oauth_host_key(entry_base) != host_key:
        raise ValueError(
            f"Mismatched OAuth2 base_url {entry_base!r} for host {host_key!r}."
        )
      if store_obj is None:
        store_obj = _call_resolve_oauth_secret_store(
            store_path, explicit_oauth_path=explicit_oauth_path
        )
      if raw_access:
        store_obj.set_secret(
            access_key_name, raw_access, allowed_origin=entry_base
        )
      if raw_refresh:
        store_obj.set_secret(
            refresh_key_name, raw_refresh, allowed_origin=entry_base
        )
      migrated = True
    try:
      expires_at_val = float(raw_entry.get("expires_at") or 0.0)
    except (TypeError, ValueError):
      expires_at_val = 0.0
    try:
      updated_at_val = float(raw_entry.get("updated_at") or 0.0)
    except (TypeError, ValueError):
      updated_at_val = 0.0
    clean_entry: dict[str, Any] = {
        "host": host_key,
        "base_url": entry_base,
        "token_type": (
            str(raw_entry.get("token_type") or "Bearer").strip() or "Bearer"
        ),
        "expires_at": expires_at_val,
        "scope": str(raw_entry.get("scope") or "").strip(),
        "token_url": str(raw_entry.get("token_url") or "").strip(),
        "client_id": str(raw_entry.get("client_id") or "").strip(),
        "updated_at": updated_at_val,
        "storage_version": ONSHAPE_OAUTH_STORAGE_VERSION,
        "access_token_secret_key": access_key_name,
        "refresh_token_secret_key": refresh_key_name,
        "has_access_token": bool(
            raw_access or raw_entry.get("has_access_token")
        ),
        "has_refresh_token": bool(
            raw_refresh or raw_entry.get("has_refresh_token")
        ),
    }
    if (
        "access_token" in raw_entry
        or "refresh_token" in raw_entry
        or int(raw_entry.get("storage_version") or 1)
        < ONSHAPE_OAUTH_STORAGE_VERSION
    ):
      migrated = True
    new_hosts[host_key] = clean_entry

  store["hosts"] = new_hosts
  store["storage_version"] = ONSHAPE_OAUTH_STORAGE_VERSION
  if migrated:
    for rewrite_path in rewrite_paths:
      if rewrite_path.is_file():
        _write_oauth_store_atomic(rewrite_path, store)
  return store, migrated


def _read_oauth_store_for_write(
    store_path: pathlib.Path, *, explicit_path: str = ""
) -> dict[str, Any]:
  """Reads OAuth2 store for mutation, migrating legacy/v1 tokens on write."""
  if store_path.is_file():
    store = _read_oauth_store(store_path)
    if _needs_oauth_store_v2_migration(store):
      store, _ = _migrate_v1_oauth_store_locked(
          store,
          store_path,
          explicit_oauth_path=explicit_path,
          rewrite_paths=(store_path,),
      )
    return store
  raw_explicit = (
      explicit_path or os.environ.get("GEMCAD_ONSHAPE_OAUTH_PATH", "")
  ).strip()
  if not raw_explicit:
    legacy = pathlib.Path.home() / ".config" / "gemcad" / "onshape_oauth.json"
    if legacy != store_path and legacy.is_file():
      store = _read_oauth_store(legacy)
      if _needs_oauth_store_v2_migration(store):
        store, _ = _migrate_v1_oauth_store_locked(
            store,
            store_path,
            explicit_oauth_path=explicit_path,
            rewrite_paths=(legacy,),
        )
      return store
  return _read_oauth_store(store_path)


def _write_oauth_store_atomic(
    path_obj: pathlib.Path, data: Mapping[str, Any]
) -> None:
  """Atomically writes OAuth2 store with `0700` dir and `0600` file perms."""
  safe_path = _validate_non_citc_path(path_obj, label="Onshape OAuth2 tokens")
  parent = safe_path.parent
  os.makedirs(parent, mode=0o700, exist_ok=True)
  try:
    os.chmod(parent, 0o700)
  except OSError:
    pass
  payload_bytes = (json.dumps(data, indent=2, sort_keys=True) + "\n").encode(
      "utf-8"
  )
  tmp_path = parent / f".{safe_path.name}.{os.getpid()}.{secrets.token_hex(6)}"
  fd = os.open(
      str(tmp_path),
      os.O_WRONLY | os.O_CREAT | os.O_EXCL,
      0o600,
  )
  try:
    with os.fdopen(fd, "wb") as handle:
      handle.write(payload_bytes)
      handle.flush()
      os.fsync(handle.fileno())
    os.replace(str(tmp_path), str(safe_path))
    try:
      os.chmod(safe_path, 0o600)
    except OSError:
      pass
  except Exception:
    try:
      os.unlink(tmp_path)
    except OSError:
      pass
    raise


def _validate_oauth_bearer_token(token: str, *, label: str) -> str:
  """Validates a non-empty OAuth2 bearer or refresh token string."""
  clean = (token or "").strip()
  if not clean:
    raise ValueError(f"Missing Onshape OAuth2 {label}.")
  if clean.lower() in _INVALID_TOKEN_PLACEHOLDERS:
    raise ValueError(f"Invalid Onshape OAuth2 {label}: placeholder detected.")
  if any(ch.isspace() for ch in clean):
    raise ValueError(
        f"Invalid Onshape OAuth2 {label}: token must not contain whitespace."
    )
  return clean


def is_oauth_token_expired(
    entry: Mapping[str, Any] | None,
    *,
    now: float | None = None,
    skew_s: float = 0.0,
) -> bool:
  """Returns True when an OAuth2 token entry is expired (with optional skew)."""
  if not entry:
    return True
  try:
    expires_at = float(entry.get("expires_at") or 0.0)
  except (TypeError, ValueError):
    expires_at = 0.0
  if expires_at <= 0.0:
    return False
  current_time = time.time() if now is None else float(now)
  return current_time >= (expires_at - float(skew_s))


def save_onshape_oauth_token(
    *,
    base_url: str,
    access_token: str,
    refresh_token: str = "",
    expires_in: float | None = None,
    expires_at: float | None = None,
    token_type: str = "Bearer",
    scope: str = "",
    token_url: str = "",
    client_id: str = "",
    oauth_path: str = "",
    consume_state: str = "",
) -> dict[str, Any]:
  """Persists an Onshape OAuth2 token entry per host with `0600` perms."""
  clean_access = _validate_oauth_bearer_token(
      access_token, label="access_token"
  )
  clean_refresh = (
      _validate_oauth_bearer_token(refresh_token, label="refresh_token")
      if (refresh_token or "").strip()
      else ""
  )
  clean_base = (base_url or get_default_base_url()).strip().rstrip("/")
  host_key = _normalize_oauth_host_key(clean_base)
  if not host_key:
    raise ValueError(f"Invalid Onshape base_url for OAuth2 token: {base_url!r}")
  now = time.time()
  if expires_at is not None:
    resolved_expires_at = float(expires_at)
  elif expires_in is not None:
    resolved_expires_at = now + float(expires_in)
  else:
    resolved_expires_at = 0.0

  store_path = resolve_onshape_oauth_path(oauth_path)
  with _ONSHAPE_OAUTH_LOCK:
    store = _read_oauth_store_for_write(store_path, explicit_path=oauth_path)
    existing = store["hosts"].get(host_key, {})
    store_obj = _call_resolve_oauth_secret_store(
        store_path, explicit_oauth_path=oauth_path
    )
    access_key_name = _oauth_secret_key(host_key, "access_token")
    refresh_key_name = _oauth_secret_key(host_key, "refresh_token")
    store_obj.set_secret(
        access_key_name, clean_access, allowed_origin=clean_base
    )
    if clean_refresh:
      store_obj.set_secret(
          refresh_key_name, clean_refresh, allowed_origin=clean_base
      )
      effective_refresh = clean_refresh
    else:
      effective_refresh = _load_oauth_token_from_secret_store(
          store_obj, refresh_key_name, clean_base
      )

    meta_entry: dict[str, Any] = {
        "host": host_key,
        "base_url": clean_base,
        "token_type": (token_type or "Bearer").strip() or "Bearer",
        "expires_at": resolved_expires_at,
        "scope": scope.strip() or str(existing.get("scope", "")),
        "token_url": token_url.strip() or str(existing.get("token_url", "")),
        "client_id": client_id.strip() or str(existing.get("client_id", "")),
        "updated_at": now,
        "storage_version": ONSHAPE_OAUTH_STORAGE_VERSION,
        "access_token_secret_key": access_key_name,
        "refresh_token_secret_key": refresh_key_name,
        "has_access_token": True,
        "has_refresh_token": bool(effective_refresh),
    }
    store["storage_version"] = ONSHAPE_OAUTH_STORAGE_VERSION
    store["hosts"][host_key] = meta_entry
    store["default_host"] = host_key
    if consume_state.strip():
      store["pending_pkce"].pop(consume_state.strip(), None)
    store["pending_pkce"] = _prune_pending_pkce(store["pending_pkce"], now=now)
    _write_oauth_store_atomic(store_path, store)

  return {
      **meta_entry,
      "access_token": clean_access,
      "refresh_token": effective_refresh,
      "host_key": host_key,
      "oauth_path": str(store_path),
  }


def load_onshape_oauth_token(
    *,
    base_url: str = "",
    oauth_path: str = "",
    match_exact_host: bool = False,
) -> tuple[dict[str, Any] | None, str, str]:
  """Loads the stored OAuth2 token entry matching `base_url` (or default).

  Automatically migrates legacy v1 plaintext token entries into `SecretStore`
  (origin-bound to each host's Onshape origin) and strips plaintext tokens from
  `onshape_oauth.json` on disk.

  Args:
    base_url: Target Onshape base URL or hostname.
    oauth_path: Optional explicit path to `onshape_oauth.json`.
    match_exact_host: If True, requires an exact host match for `base_url`.

  Returns:
    Tuple `(entry_or_none, resolved_base_url, oauth_path_str)`.
  """
  store_path = resolve_onshape_oauth_path(oauth_path, for_read=True)
  clean_base = (base_url or "").strip().rstrip("/")
  with _ONSHAPE_OAUTH_LOCK:
    store = _read_oauth_store(store_path)
    if store_path.is_file() and _needs_oauth_store_v2_migration(store):
      try:
        store, _ = _migrate_v1_oauth_store_locked(
            store,
            store_path,
            explicit_oauth_path=oauth_path,
            rewrite_paths=(store_path,),
        )
      except (OSError, RuntimeError, ValueError):
        return None, clean_base, str(store_path)

  hosts: dict[str, dict[str, Any]] = store["hosts"]
  host_key = _normalize_oauth_host_key(clean_base)

  matched_host_key = ""
  matched_entry: dict[str, Any] | None = None

  if host_key:
    matched = hosts.get(host_key)
    if matched is not None:
      matched_host_key = host_key
      matched_entry = dict(matched)
    elif match_exact_host:
      return None, clean_base, str(store_path)

  if matched_entry is None and not match_exact_host and not host_key:
    default_host = store.get("default_host", "")
    if default_host and default_host in hosts:
      matched_host_key = default_host
      matched_entry = dict(hosts[default_host])
    elif len(hosts) == 1:
      only_host, only_entry = next(iter(hosts.items()))
      matched_host_key = only_host
      matched_entry = dict(only_entry)

  if matched_entry is None:
    return None, clean_base, str(store_path)

  entry_base = str(matched_entry.get("base_url") or "").strip().rstrip("/")
  if (
      not entry_base
      or _normalize_oauth_host_key(entry_base) != matched_host_key
  ):
    return None, clean_base or entry_base, str(store_path)

  if secret_store is None:
    return None, clean_base or entry_base, str(store_path)
  normalized_requested = (
      clean_base
      if (not clean_base or "://" in clean_base)
      else f"https://{clean_base}"
  )
  try:
    entry_origin = secret_store.origin_from_url(entry_base)
    if normalized_requested:
      requested_origin = secret_store.origin_from_url(normalized_requested)
      if entry_origin != requested_origin:
        return None, clean_base, str(store_path)
  except ValueError:
    return None, clean_base or entry_base, str(store_path)

  try:
    store_obj = _call_resolve_oauth_secret_store(
        store_path, explicit_oauth_path=oauth_path
    )
  except (OSError, RuntimeError, ValueError):
    return None, entry_base, str(store_path)

  canonical_access_sk = _oauth_secret_key(matched_host_key, "access_token")
  canonical_refresh_sk = _oauth_secret_key(matched_host_key, "refresh_token")
  raw_access_sk = str(
      matched_entry.get("access_token_secret_key") or ""
  ).strip()
  raw_refresh_sk = str(
      matched_entry.get("refresh_token_secret_key") or ""
  ).strip()
  if (raw_access_sk and raw_access_sk != canonical_access_sk) or (
      raw_refresh_sk and raw_refresh_sk != canonical_refresh_sk
  ):
    return None, entry_base, str(store_path)

  access_tok = _load_oauth_token_from_secret_store(
      store_obj, canonical_access_sk, entry_base
  )
  refresh_tok = _load_oauth_token_from_secret_store(
      store_obj, canonical_refresh_sk, entry_base
  )
  if not access_tok and not refresh_tok:
    return None, entry_base, str(store_path)

  matched_entry["access_token"] = access_tok
  matched_entry["refresh_token"] = refresh_tok
  return matched_entry, entry_base, str(store_path)


def generate_pkce_pair() -> tuple[str, str]:
  """Generates an RFC 7636 PKCE `(code_verifier, code_challenge)` S256 pair."""
  code_verifier = secrets.token_urlsafe(64)
  digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
  code_challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
  return code_verifier, code_challenge


_orig_resolve_oauth_secret_store = _resolve_oauth_secret_store


def _call_resolve_oauth_secret_store(*args: Any, **kwargs: Any) -> Any:
  fn = _resolve_facade_override(
      "_resolve_oauth_secret_store",
      _resolve_oauth_secret_store,
      _orig_resolve_oauth_secret_store,
  )
  return fn(*args, **kwargs)
