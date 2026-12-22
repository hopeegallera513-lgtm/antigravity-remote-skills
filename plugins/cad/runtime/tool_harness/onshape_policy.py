"""Onshape host policy, URL/SSRF validation, redaction, and API error helpers."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
import http.client
import json
import os
import pathlib
import re
import secrets
import ssl
import sys
import threading
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

# pylint: disable=g-import-not-at-top
try:
  import corp_overlay
except ImportError:
  try:
    import corp_overlay  # type: ignore[no-redef]
  except ImportError:
    try:
      from gemcad import corp_overlay  # type: ignore[no-redef]
    except ImportError:
      corp_overlay = None  # type: ignore[assignment]

try:
  import secret_store
except ImportError:
  try:
    import secret_store  # type: ignore[no-redef]
  except ImportError:
    try:
      from gemcad import secret_store  # type: ignore[no-redef]
    except ImportError:
      secret_store = None  # type: ignore[assignment]

try:
  import connector_engine
except ImportError:
  try:
    import connector_engine  # type: ignore[no-redef]
  except ImportError:
    try:
      from gemcad import connector_engine  # type: ignore[no-redef]
    except ImportError:
      connector_engine = None  # type: ignore[assignment]
# pylint: enable=g-import-not-at-top

_INITIAL_CONNECTOR_ENGINE = connector_engine


def _resolve_facade_override(
    name: str, local_value: Any, orig_value: Any
) -> Any:
  """Honors test patches applied to the `onshape_stateful_tools` facade."""
  if local_value is not orig_value:
    return local_value
  pkg = __name__.rpartition(".")[0]
  candidates = (
      f"{pkg}.onshape_stateful_tools" if pkg else "onshape_stateful_tools",
      "onshape_stateful_tools",
      "_gemcad_dynamic_onshape_stateful_tools",
  )
  for mod_name in candidates:
    mod = sys.modules.get(mod_name)
    if mod is not None and name in mod.__dict__:
      facade_val = mod.__dict__[name]
      if facade_val is not orig_value:
        return facade_val
  return local_value


def _allow_loopback_for_testing() -> bool:
  """Returns whether loopback hosts are explicitly enabled by a unit test."""
  return bool(
      _resolve_facade_override(
          "_ALLOW_LOOPBACK_FOR_TESTING", _ALLOW_LOOPBACK_FOR_TESTING, False
      )
  )


PUBLIC_DEFAULT_BASE_URL = "https://cad.onshape.com"
_VALID_WVM_TYPES: frozenset[str] = frozenset({"w", "v", "m"})


def _normalize_wvm(wvm: str) -> str:
  """Normalizes and validates optional Onshape `wvm` (`'w'`, `'v'`, `'m'`)."""
  norm_wvm = (wvm or "").strip().lower()
  if norm_wvm and norm_wvm not in _VALID_WVM_TYPES:
    raise ValueError(
        f"Invalid wvm {wvm!r}. Expected 'w' (workspace), 'v' (version), "
        "or 'm' (microversion)."
    )
  return norm_wvm


PUBLIC_CREDENTIALS_REMEDIATION = (
    "Open the local OS-keychain vault card via "
    "gemcad_manage_secrets(title='Onshape API Keys', "
    "keys=[{'key': 'onshape.access_key', 'label': 'Onshape Access Key'}, "
    "{'key': 'onshape.secret_key', 'label': 'Onshape Secret Key'}]) "
    "(never paste API keys into chat), or set ONSHAPE_ACCESS_KEY / "
    "ONSHAPE_SECRET_KEY or save them in ~/.onshape_client_config.yaml "
    "(chmod 600) / ~/.onshape_env (generate keys at "
    "https://dev-portal.onshape.com). For orgs with API keys disabled, "
    "authenticate with OAuth2 PKCE via "
    "onshape_entitlement_audit(action='oauth_start', "
    "base_url='https://<tenant>.onshape.com') after configuring "
    "GEMCAD_ONSHAPE_OAUTH_CLIENT_ID (and optional client secret via "
    "gemcad_manage_secrets key 'onshape.oauth_client_secret' or "
    "GEMCAD_ONSHAPE_OAUTH_CLIENT_SECRET)."
)


def _onshape_vault_next_action() -> dict[str, Any]:
  """Returns an actionable next_action hint to open the Onshape vault card."""
  return {
      "tool": "gemcad_manage_secrets",
      "arguments": {
          "title": "Onshape API Credentials",
          "keys": [
              {"key": "onshape.access_key", "label": "Onshape Access Key"},
              {"key": "onshape.secret_key", "label": "Onshape Secret Key"},
          ],
          "instructions": (
              "Generate API keys at https://dev-portal.onshape.com. Saved"
              " locally in your OS keychain (never enters chat)."
          ),
      },
      "note": (
          "Call `gemcad_manage_secrets` to open the inline local OS-keychain"
          " card. Never ask the user to paste API keys in chat or pass raw"
          " secrets to `gemcad_setup`."
      ),
  }


def _resolve_plugin_data_dir() -> pathlib.Path | None:
  """Returns writable `${PLUGIN_DATA}` when configured outside `${PLUGIN_ROOT}`."""
  plugin_root_raw = os.environ.get("GEMCAD_PLUGIN_ROOT", "").strip()
  plugin_root = (
      pathlib.Path(plugin_root_raw).expanduser().resolve()
      if plugin_root_raw
      else None
  )
  for env_key in ("GEMCAD_DATA_DIR", "ANTIGRAVITY_PLUGIN_DATA", "PLUGIN_DATA"):
    raw = os.environ.get(env_key, "").strip()
    if not raw:
      continue
    candidate = pathlib.Path(raw).expanduser().resolve()
    if plugin_root is not None:
      try:
        candidate.relative_to(plugin_root)
        continue
      except ValueError:
        pass
    return candidate
  return None


def _get_secret_store_value(key: str) -> str:
  """Safely reads a secret from `secret_store` if available."""
  if secret_store is None:
    return ""
  try:
    val = secret_store.get_secret(key)
    return str(val).strip() if val else ""
  except (OSError, ValueError, RuntimeError):
    return ""


def _delete_secret_store_value(key: str) -> None:
  """Safely removes a transient secret from `secret_store` if available."""
  if secret_store is None:
    return
  try:
    secret_store.delete_secret(key)
  except (OSError, ValueError, RuntimeError):
    pass


def _is_external_mode() -> bool:
  """Returns True when running in External Antigravity mode."""
  if corp_overlay is not None:
    return bool(corp_overlay.is_external_mode())
  return os.environ.get("GEMCAD_EXTERNAL_MODE", "").strip().lower() in (
      "1",
      "true",
      "yes",
      "on",
  )


def _load_corp_onshape() -> Any:
  """Dynamically loads optional_enterprise_overlay.corp_onshape when internal."""
  if corp_overlay is None or _is_external_mode():
    return None
  return corp_overlay.load_corp_module("corp_onshape")


def get_default_base_url() -> str:
  """Returns the active default Onshape base URL for external or internal mode."""
  if _is_external_mode():
    return PUBLIC_DEFAULT_BASE_URL
  corp_mod = _load_corp_onshape()
  if corp_mod is not None:
    return str(
        getattr(
            corp_mod, "DEFAULT_ENTERPRISE_BASE_URL", PUBLIC_DEFAULT_BASE_URL
        )
    )
  return PUBLIC_DEFAULT_BASE_URL


def get_credentials_remediation() -> str:
  """Returns mode-appropriate Onshape credential remediation guidance."""
  if _is_external_mode():
    return PUBLIC_CREDENTIALS_REMEDIATION
  corp_mod = _load_corp_onshape()
  if corp_mod is not None:
    return str(
        getattr(
            corp_mod,
            "CORP_CREDENTIALS_REMEDIATION",
            PUBLIC_CREDENTIALS_REMEDIATION,
        )
    )
  return PUBLIC_CREDENTIALS_REMEDIATION


_CORP_ONSHAPE_BOOT = _load_corp_onshape()
if _CORP_ONSHAPE_BOOT is not None:
  DEFAULT_BASE_URL = str(
      getattr(
          _CORP_ONSHAPE_BOOT,
          "DEFAULT_ENTERPRISE_BASE_URL",
          PUBLIC_DEFAULT_BASE_URL,
      )
  )
else:
  DEFAULT_BASE_URL = PUBLIC_DEFAULT_BASE_URL
GDM_SCRAPYARD_FOLDER_ID = (
    str(getattr(_CORP_ONSHAPE_BOOT, "GDM_SCRAPYARD_FOLDER_ID", ""))
    if _CORP_ONSHAPE_BOOT is not None
    else ""
)
ENTERPRISE_ANNUAL_API_QUOTA_PER_SEAT = 10000
ONSHAPE_LABS_MCP_URL = "https://fs-mcp.labs.onshape.app/mcp"
ONSHAPE_OAUTH_AUTHORIZE_URL = "https://oauth.onshape.com/oauth/authorize"
ONSHAPE_OAUTH_TOKEN_URL = "https://oauth.onshape.com/oauth/token"
ONSHAPE_OAUTH_DEFAULT_REDIRECT_URI = "http://127.0.0.1:8765/oauth/callback"
ONSHAPE_OAUTH_DEFAULT_SCOPE = "OAuth2Read OAuth2Write"
ONSHAPE_OAUTH_PRE_EXPIRY_SKEW_S = 60.0
ONSHAPE_OAUTH_STORAGE_VERSION = 2
_OAUTH_SECRET_HOST_RE = re.compile(r"[^a-z0-9_.-]+")
_ONSHAPE_OAUTH_PKCE_TTL_S = 900.0
_ONSHAPE_OAUTH_MAX_PENDING_STATES = 20
_ONSHAPE_OAUTH_LOCK = threading.Lock()
_CITC_PREFIXES: tuple[str, ...] = (
    "/nonexistent/workspace/",
    "/Volumes/nonexistent/workspace/",
)
ONSHAPE_CREDENTIALS_MISSING_ERROR_CODE = "onshape_credentials_missing"
ONSHAPE_OAUTH_APP_MISSING_ERROR_CODE = "onshape_oauth_app_not_configured"
if _CORP_ONSHAPE_BOOT is not None:
  ONSHAPE_CREDENTIALS_REMEDIATION = str(
      getattr(
          _CORP_ONSHAPE_BOOT,
          "CORP_CREDENTIALS_REMEDIATION",
          PUBLIC_CREDENTIALS_REMEDIATION,
      )
  )
else:
  ONSHAPE_CREDENTIALS_REMEDIATION = PUBLIC_CREDENTIALS_REMEDIATION


def build_onshape_keyless_guidance(
    oauth_mcp_configured: bool,
) -> dict[str, Any]:
  """Returns keyless OAuth MCP guidance when HMAC API keys are absent."""
  if not oauth_mcp_configured:
    return {}
  return {
      "keyless_alternatives": [
          (
              "Use the already-configured OAuth `onshape-featurescript` MCP"
              f" ({ONSHAPE_LABS_MCP_URL}) for FeatureScript and Part Studio"
              " tasks without creating API keys."
          ),
          (
              "Configure Onshape HMAC API keys only when REST"
              " Part Studio, Assembly, or Drawing mutations/exports via GemCAD"
              " are required."
          ),
      ],
      "remediation": (
          "OAuth `onshape-featurescript` MCP is already configured and can be"
          " used for keyless FeatureScript/Part Studio workflows without API"
          " keys. If you need GemCAD REST/Assembly/Drawing mutations, "
          + get_credentials_remediation()
      ),
  }


_CA_BUNDLE = "/etc/ssl/certs/ca-certificates.crt"


# Enterprise hostnames loaded dynamically via optional_enterprise_overlay when
# running internally (empty in external mode).
GOOGLE_ENTERPRISE_HOSTS: frozenset[str] = (
    frozenset(getattr(_CORP_ONSHAPE_BOOT, "GOOGLE_ENTERPRISE_HOSTS", ()))
    if _CORP_ONSHAPE_BOOT is not None
    else frozenset()
)


_INVALID_TOKEN_PLACEHOLDERS: frozenset[str] = frozenset({
    "your_access_key",
    "your_secret_key",
    "placeholder_access_key",
    "placeholder_secret_key",
    "<access_key>",
    "<secret_key>",
    "access_key",
    "secret_key",
    "todo",
    "none",
    "null",
})

_URL_PATTERN = re.compile(
    r"^(?P<scheme>https?)://(?P<host>[^/\s@\\?#;]+)/documents/(?:d/)?"
    r"(?P<did>[a-fA-F0-9]{24})"
    r"(?:/(?P<wvm>[wvmWVM])/(?P<wvmid>[a-fA-F0-9]{24}))?"
    r"(?:/e/(?P<eid>[a-fA-F0-9]{24}))?",
    re.IGNORECASE,
)

_ALLOW_LOOPBACK_FOR_TESTING: bool = False  # Test-only; never set via MCP/env.
_LOOPBACK_ALLOWLIST: tuple[str, ...] = ("127.0.0.1", "localhost", "::1")
_DNS_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_ALLOWED_DOWNLOAD_REDIRECT_SUFFIXES: tuple[str, ...] = (
    ".amazonaws.com",
    ".cloudfront.net",
)
_BINARY_DOWNLOAD_PATH_RE = re.compile(
    r"^/api/(?:v\d+/)?(?:.+/(?:externaldata|blobelements|thumbnails)(?:/|$)"
    r"|(?:externaldata|blobelements|thumbnails)(?:/|$)"
    r"|.+/(?:stl|parasolid|gltf|step)/?$)",
    re.IGNORECASE,
)
_PERCENT_TRAVERSAL_RE = re.compile(r"%(?:2e|2f|5c)", re.IGNORECASE)
_URL_QUERY_RE = re.compile(r"(https?://[^\s'\"<>?]+)\?[^\s'\"<>]+")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
  """Disables automatic redirects so 301/302/307 responses can be re-signed."""

  def redirect_request(
      self,
      req: urllib.request.Request,
      fp: Any,
      code: int,
      msg: str,
      headers: Any,
      newurl: str,
  ) -> urllib.request.Request | None:
    del req, fp, code, msg, headers, newurl
    return None


def _is_loopback_host(hostname: str) -> bool:
  raw = (hostname or "").strip().lower()
  if raw.startswith("[") and "]" in raw:
    raw = raw[1 : raw.index("]")]
  elif raw.count(":") == 1:
    raw = raw.split(":", 1)[0]
  return raw in _LOOPBACK_ALLOWLIST


def _is_valid_dns_hostname(hostname: str) -> bool:
  """Returns True for strict ASCII DNS names without trailing or empty labels."""
  return bool(
      hostname
      and len(hostname) <= 253
      and hostname.isascii()
      and not hostname.startswith(".")
      and not hostname.endswith(".")
      and all(_DNS_LABEL_RE.match(lbl) for lbl in hostname.lower().split("."))
  )


def _is_allowed_onshape_hostname(hostname: str) -> bool:
  """Returns True strictly for `onshape.com` or valid `<labels>.onshape.com`."""
  if not _is_valid_dns_hostname(hostname):
    return False
  low = hostname.lower()
  return low == "onshape.com" or low.endswith(".onshape.com")


def _has_control_chars(text: str) -> bool:
  """Returns True if `text` contains any C0, DEL, or C1 control character."""
  return any(
      ord(ch) < 0x20 or ord(ch) == 0x7F or 0x80 <= ord(ch) <= 0x9F
      for ch in text
  )


def _is_safe_binary_download_path(clean_path: str) -> bool:
  """Returns True only for canonical Onshape API binary download paths."""
  try:
    raw_url_path = urllib.parse.urlsplit(clean_path).path
  except ValueError:
    return False
  if (
      not raw_url_path
      or "\\" in raw_url_path
      or _PERCENT_TRAVERSAL_RE.search(raw_url_path)
  ):
    return False
  decoded = raw_url_path
  for _ in range(3):
    next_decoded = urllib.parse.unquote(decoded)
    if next_decoded == decoded:
      break
    decoded = next_decoded
  if "\\" in decoded:
    return False
  for candidate in (raw_url_path, decoded):
    for seg in candidate.split("/"):
      if seg in (".", "..") or seg.split(";", 1)[0] in (".", ".."):
        return False
  return bool(
      _BINARY_DOWNLOAD_PATH_RE.match(raw_url_path)
      and _BINARY_DOWNLOAD_PATH_RE.match(decoded)
  )


def _strip_url_query(url: str) -> str:
  """Strips userinfo, query strings, and fragments for safe error messages."""
  raw = str(url or "").strip()
  if not raw:
    return ""
  try:
    p = urllib.parse.urlsplit(raw)
    if p.scheme and p.netloc:
      return urllib.parse.urlunsplit(
          (p.scheme, p.netloc.rsplit("@", 1)[-1], p.path, "", "")
      )
  except ValueError:
    pass
  no_q = raw.split("?", 1)[0].split("#", 1)[0]
  if "://" in no_q:
    scheme_part, rest = no_q.split("://", 1)
    host_part, sep, path_part = rest.partition("/")
    return f"{scheme_part}://{host_part.rsplit('@', 1)[-1]}{sep}{path_part}"
  return no_q


def _redact_payload(payload: Any, secrets_to_redact: Sequence[str] = ()) -> Any:
  """Redacts active Onshape credentials and sensitive headers via secret_store."""
  if secret_store is not None:
    return secret_store.redact_secrets(
        payload, secrets_to_redact, redact_sensitive_headers=True
    )
  if isinstance(payload, str):
    out = payload
    for tok in secrets_to_redact:
      if tok and tok in out:
        out = out.replace(tok, "[REDACTED]")
    return out
  return payload


def _redact_bytes(data: bytes, secrets_to_redact: Sequence[str] = ()) -> bytes:
  """Redacts secret tokens from raw byte buffers via `secret_store`."""
  if not data or not secrets_to_redact:
    return data
  text = data.decode("utf-8", errors="surrogateescape")
  return str(_redact_payload(text, secrets_to_redact)).encode(
      "utf-8", errors="surrogateescape"
  )


def _scrub_error_text(text: str, secrets_to_redact: Sequence[str] = ()) -> str:
  """Strips embedded URL query strings and redacts secrets from error text."""
  return str(
      _redact_payload(
          _URL_QUERY_RE.sub(r"\1", str(text or "")), secrets_to_redact
      )
  )


def _parse_and_validate_url_authority(
    url_or_base: str, *, require_base_only: bool = False
) -> tuple[str, str, int | None]:
  """Validates URL syntax, rejecting userinfo, control chars, and bad hosts."""
  raw_in = str(url_or_base or "")
  raw = raw_in.strip()
  if (
      _has_control_chars(raw_in)
      or not raw
      or any(ch.isspace() for ch in raw)
      or "\\" in raw
  ):
    raise OnshapeApiError(
        f"Invalid Onshape URL: {_strip_url_query(raw)!r}.",
        error_code="onshape_invalid_url",
    )
  try:
    parsed = urllib.parse.urlparse(raw)
    port = parsed.port
  except ValueError as exc:
    raise OnshapeApiError(
        f"Invalid Onshape URL syntax in {_strip_url_query(raw)!r}.",
        error_code="onshape_invalid_url",
    ) from exc
  if (
      not parsed.netloc
      or not parsed.netloc.isascii()
      or parsed.username is not None
      or parsed.password is not None
      or "@" in parsed.netloc
  ):
    raise OnshapeApiError(
        "Invalid Onshape URL: malformed netloc or embedded credentials"
        f" ({_strip_url_query(raw)!r}).",
        error_code="onshape_invalid_url",
    )
  host = (parsed.hostname or "").strip().lower()
  if not host or host.endswith("."):
    raise OnshapeApiError(
        f"Invalid Onshape base URL: {_strip_url_query(raw)!r}",
        error_code="onshape_invalid_url",
    )
  if require_base_only and (
      parsed.path not in ("", "/") or any(ch in raw for ch in ("?", "#", ";"))
  ):
    raise OnshapeApiError(
        "Invalid Onshape base URL: must not contain path, query, fragment, or"
        f" parameters ({_strip_url_query(raw)!r}).",
        error_code="onshape_invalid_url",
    )
  return parsed.scheme.lower(), host, port


def is_google_enterprise_host(hostname: str) -> bool:
  """Returns True if `hostname` is an authorized enterprise host internally."""
  if _is_external_mode():
    return False
  host = hostname.strip().lower()
  if host.startswith("[") and "]" in host:
    host = host[1 : host.index("]")]
  elif host.count(":") == 1:
    host = host.split(":", 1)[0]
  if _allow_loopback_for_testing() and _is_loopback_host(host):
    return True
  corp_mod = _load_corp_onshape()
  if corp_mod is not None and hasattr(corp_mod, "is_google_enterprise_host"):
    return bool(corp_mod.is_google_enterprise_host(host))
  return host in GOOGLE_ENTERPRISE_HOSTS


def parse_onshape_url(url: str) -> dict[str, str]:
  """Parses an Onshape document URL into host, base_url, did, wvm, wvmid, eid."""
  raw_in = str(url or "")
  if _has_control_chars(raw_in):
    raise ValueError("Invalid Onshape URL: control characters are forbidden.")
  clean_url = raw_in.strip()
  match = _URL_PATTERN.match(clean_url)
  if not match:
    raise ValueError(
        f"Invalid Onshape URL {_strip_url_query(clean_url)!r}. Expected "
        "https://<tenant>.onshape.com/documents/<did>/w/<wid>/e/<eid>"
    )
  scheme = match.group("scheme").lower()
  host = match.group("host")
  base_url = f"{scheme}://{host}"
  try:
    parsed = urllib.parse.urlparse(base_url)
  except ValueError as exc:
    raise ValueError(
        f"Invalid Onshape URL {_strip_url_query(clean_url)!r}."
    ) from exc
  if parsed.netloc != host or not parsed.netloc.isascii():
    raise ValueError(f"Invalid Onshape URL {_strip_url_query(clean_url)!r}.")
  return {
      "host": host,
      "base_url": base_url,
      "did": match.group("did").lower(),
      "wvm": (match.group("wvm") or "w").lower(),
      "wvmid": (match.group("wvmid") or "").lower(),
      "eid": (match.group("eid") or "").lower(),
  }


def validate_api_tokens(
    access_key: str | None, secret_key: str | None
) -> tuple[str, str]:
  """Validates and normalizes Onshape API access and secret tokens."""
  ak = (access_key or "").strip()
  sk = (secret_key or "").strip()
  if not ak or not sk:
    raise ValueError(
        "Missing Onshape API credentials ('access_key' / 'secret_key')."
    )
  if (
      ak.lower() in _INVALID_TOKEN_PLACEHOLDERS
      or sk.lower() in _INVALID_TOKEN_PLACEHOLDERS
  ):
    raise ValueError(
        "Invalid Onshape API credentials: placeholder token value detected."
    )
  if any(ch.isspace() for ch in ak) or any(ch.isspace() for ch in sk):
    raise ValueError(
        "Invalid Onshape API credentials: tokens must not contain whitespace."
    )
  return ak, sk


def _load_yaml_config(yaml_path: str) -> dict[str, str]:
  """Parses ~/.onshape_client_config.yaml without requiring PyYAML."""
  with open(yaml_path, "r", encoding="utf-8") as handle:
    text = handle.read()
  result: dict[str, str] = {}
  m_stack = re.search(r"default_stack:\s*(\S+)", text)
  if m_stack:
    stack = m_stack.group(1).strip().strip('"').strip("'")
    block = re.search(
        rf"^{re.escape(stack)}:\s*\n((?:\s+.+\n?)+)", text, re.MULTILINE
    )
    if block:
      for line in block.group(1).strip().splitlines():
        key, _, value = line.strip().partition(":")
        value = value.strip().strip('"').strip("'")
        if key and value:
          result[key] = value
  for key in ("access_key", "secret_key", "base_url"):
    if key not in result:
      m_key = re.search(rf"^{key}:\s*(.+)", text, re.MULTILINE)
      if m_key:
        result[key] = m_key.group(1).strip().strip('"').strip("'")
  return result


def _load_env_file(env_path: str) -> dict[str, str]:
  """Parses KEY=VALUE pairs from ~/.onshape_env (matching onshape2mjcf)."""
  result: dict[str, str] = {}
  with open(env_path, "r", encoding="utf-8") as handle:
    for raw_line in handle:
      line = raw_line.strip()
      if not line or line.startswith("#") or "=" not in line:
        continue
      if line.startswith("export "):
        line = line[len("export ") :].strip()
      key, _, value = line.partition("=")
      key = key.strip()
      value = value.strip().strip('"').strip("'")
      if key in ("ONSHAPE_ACCESS_KEY", "ONSHAPE_API_ACCESS_KEY"):
        result["access_key"] = value
      elif key in ("ONSHAPE_SECRET_KEY", "ONSHAPE_API_SECRET_KEY"):
        result["secret_key"] = value
      elif key == "ONSHAPE_BASE_URL":
        result["base_url"] = value
  return result


def _load_json_creds(json_path: str) -> dict[str, str]:
  """Loads credentials from ~/.onshape_credentials.json."""
  with open(json_path, "r", encoding="utf-8") as handle:
    data = json.load(handle)
  if not isinstance(data, dict):
    raise ValueError(f"Expected JSON object in {json_path}")
  return {str(k): str(v) for k, v in data.items() if v is not None}


def _validate_non_citc_path(
    path_obj: pathlib.Path, *, label: str
) -> pathlib.Path:
  """Rejects paths inside world-readable CitC directories."""
  expanded = os.path.abspath(os.path.expanduser(str(path_obj)))
  resolved = os.path.realpath(expanded)
  for candidate in (expanded, resolved):
    for prefix in _CITC_PREFIXES:
      if candidate.startswith(prefix):
        raise ValueError(
            f"Refusing to store {label} inside world-readable CitC path:"
            f" {path_obj}"
        )
  return pathlib.Path(expanded)


def _normalize_oauth_host_key(base_url_or_host: str) -> str:
  """Normalizes an Onshape base URL or hostname into a per-host store key."""
  raw = (base_url_or_host or "").strip()
  if not raw:
    return ""
  parsed = urllib.parse.urlparse(raw if "://" in raw else f"https://{raw}")
  hostname = (parsed.hostname or "").strip().lower()
  if not hostname:
    return ""
  port = parsed.port
  if port and not (
      (parsed.scheme == "https" and port == 443)
      or (parsed.scheme == "http" and port == 80)
  ):
    return f"{hostname}:{port}"
  return hostname


def _require_connector_engine() -> Any:
  """Returns `connector_engine` or fails closed if SSRF pinning is missing."""
  ce = _resolve_facade_override(
      "connector_engine", connector_engine, _INITIAL_CONNECTOR_ENGINE
  )
  if ce is None:
    raise OnshapeApiError(
        "SSRF/IP-pinning module `connector_engine` is unavailable; refusing"
        " outbound Onshape request.",
        error_code="onshape_ssrf_module_unavailable",
    )
  return ce


def _check_onshape_host_policy(
    url_or_base: str,
    *,
    allow_public_onshape: bool = False,
    allow_loopback: bool = False,
    require_base_only: bool = False,
    allow_download_hosts: bool = False,
) -> bool:
  """Enforces `https://*.onshape.com` (+ optional CDN download redirect) policy."""
  scheme, host, port = _parse_and_validate_url_authority(
      url_or_base, require_base_only=require_base_only
  )
  if (
      (allow_loopback or _allow_loopback_for_testing())
      and _is_loopback_host(host)
      and scheme in ("http", "https")
  ):
    return True
  err_code = (
      "onshape_redirect_blocked"
      if allow_download_hosts
      else "onshape_host_policy_blocked"
  )
  if scheme != "https" or port not in (None, 443):
    raise OnshapeApiError(
        f"Blocked Onshape URL ({scheme!r}, port={port}): only https:// on"
        " port 443 is permitted.",
        error_code=err_code,
    )
  if _is_allowed_onshape_hostname(host):
    corp_mod = _load_corp_onshape()
    if corp_mod is not None and hasattr(corp_mod, "check_corp_host_policy"):
      if policy_err := corp_mod.check_corp_host_policy(
          url_or_base, allow_public_onshape=allow_public_onshape
      ):
        raise OnshapeApiError(policy_err)
    return True
  if (
      allow_download_hosts
      and _is_valid_dns_hostname(host)
      and any(
          host.endswith(sfx) and len(host) > len(sfx)
          for sfx in _ALLOWED_DOWNLOAD_REDIRECT_SUFFIXES
      )
  ):
    return False
  raise OnshapeApiError(
      f"Blocked disallowed Onshape host {host!r}: requests must target"
      " https://onshape.com or https://<tenant>.onshape.com.",
      error_code=err_code,
  )


def _validate_and_pin_url(
    url: str,
    *,
    allow_loopback: bool = False,
    resolve_host_fn: Callable[[str, int], list[str]] | None = None,
    secrets_to_redact: Sequence[str] = (),
) -> tuple[str, ...]:
  """Validates SSRF/DNS policy via `connector_engine` and returns pinned IPs."""
  ce = _require_connector_engine()
  _, host, _ = _parse_and_validate_url_authority(url)
  eff_loopback = bool(
      (allow_loopback or _allow_loopback_for_testing())
      and _is_loopback_host(host)
  )
  try:
    _, pinned_ips = ce.validate_and_resolve_target_url(
        url,
        allow_private_network=eff_loopback,
        resolve_dns=True,
        resolve_host_fn=resolve_host_fn,
        private_network_allowlist=_LOOPBACK_ALLOWLIST if eff_loopback else (),
    )
  except ce.ConnectorError as exc:
    raise OnshapeApiError(
        f"Blocked Onshape request to {_strip_url_query(url)!r}:"
        f" {_scrub_error_text(str(exc), secrets_to_redact)}",
        error_code="onshape_ssrf_blocked",
    ) from exc
  if not pinned_ips:
    raise OnshapeApiError(
        f"Failed to resolve validated IPs for {_strip_url_query(url)!r}.",
        error_code="onshape_ssrf_blocked",
    )
  return pinned_ips


def save_onshape_yaml_config(
    *,
    access_key: str,
    secret_key: str,
    base_url: str = "",
    config_path: str = "",
) -> str:
  """Writes Onshape HMAC credentials to ~/.onshape_client_config.yaml (0600)."""
  ak, sk = validate_api_tokens(access_key, secret_key)
  clean_base = (base_url or get_default_base_url()).strip().rstrip("/")
  _parse_and_validate_url_authority(clean_base, require_base_only=True)
  for field_label, field_val in (
      ("base_url", clean_base),
      ("access_key", ak),
      ("secret_key", sk),
  ):
    if (
        "'" in field_val
        or "\n" in field_val
        or "\r" in field_val
        or _has_control_chars(field_val)
    ):
      raise ValueError(
          f"Invalid Onshape `{field_label}`: single quotes and control"
          " characters are not allowed in YAML config."
      )
  target = pathlib.Path(
      config_path or (pathlib.Path.home() / ".onshape_client_config.yaml")
  ).expanduser()
  if os.path.islink(str(target)):
    raise ValueError(
        f"Refusing to write Onshape credentials through symlink: {target}"
    )
  safe_path = _validate_non_citc_path(target, label="Onshape API config")
  if os.path.islink(str(safe_path)):
    raise ValueError(
        f"Refusing to write Onshape credentials through symlink: {safe_path}"
    )
  safe_path.parent.mkdir(parents=True, exist_ok=True)
  content = (
      "default_stack: enterprise\n"
      "enterprise:\n"
      f"  base_url: '{clean_base}'\n"
      f"  access_key: '{ak}'\n"
      f"  secret_key: '{sk}'\n"
  )
  tmp_path = (
      safe_path.parent
      / f".{safe_path.name}.{os.getpid()}.{secrets.token_hex(6)}"
  )
  open_flags = (
      os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
  )
  fd = os.open(str(tmp_path), open_flags, 0o600)
  try:
    with os.fdopen(fd, "wb") as handle:
      handle.write(content.encode("utf-8"))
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
  return str(safe_path)


def _extract_error_violation(item: Mapping[str, Any]) -> dict[str, Any]:
  """Extracts concise validation fields from one Onshape error item."""
  entry: dict[str, Any] = {}
  msg = (
      item.get("message")
      or item.get("errorMessage")
      or item.get("detail")
      or item.get("error")
  )
  if msg is not None and str(msg).strip():
    entry["message"] = str(msg).strip()
  bt_type = item.get("btType")
  if bt_type is not None and str(bt_type).strip():
    entry["btType"] = str(bt_type).strip()
  field_path = item.get("path") or item.get("propertyPath") or item.get("field")
  if field_path is not None and str(field_path).strip():
    entry["path"] = str(field_path).strip()
  if "invalidValue" in item:
    entry["invalidValue"] = item["invalidValue"]
  return entry


def parse_onshape_api_error_body(
    body: str, *, status_code: int = 0
) -> dict[str, Any]:
  """Parses an Onshape JSON error body into concise diagnostic fields.

  Extracts `message`, `btType`, `status`, `code`, `path`, `invalidValue`, and
  up to 5 nested `violations` / `parameterViolations` / `errors` items.

  Args:
    body: Raw HTTP response body text from Onshape.
    status_code: HTTP status code from the response, used if JSON omits
      `status`.

  Returns:
    Concise dict of extracted error fields, or `{}` if `body` is not a JSON
    object/array of error objects.
  """
  raw = (body or "").strip()
  if not raw.startswith(("{", "[")):
    return {}
  try:
    parsed = json.loads(raw)
  except ValueError:
    return {}
  if isinstance(parsed, list):
    if not parsed or not isinstance(parsed[0], Mapping):
      return {}
    parsed = {"violations": parsed}
  if not isinstance(parsed, Mapping):
    return {}

  details = _extract_error_violation(parsed)
  status_val = parsed.get("status")
  if isinstance(status_val, int):
    details["status"] = status_val
  elif status_code:
    details["status"] = status_code
  code_val = parsed.get("code")
  if code_val not in (None, ""):
    details["code"] = code_val

  raw_violations = (
      parsed.get("violations")
      or parsed.get("parameterViolations")
      or parsed.get("errors")
  )
  if isinstance(raw_violations, Sequence) and not isinstance(
      raw_violations, (str, bytes)
  ):
    violations: list[dict[str, Any]] = []
    for item in raw_violations[:5]:
      if isinstance(item, Mapping):
        extracted = _extract_error_violation(item)
        if extracted:
          violations.append(extracted)
    if violations:
      details["violations"] = violations
      first = violations[0]
      if "path" not in details and "path" in first:
        details["path"] = first["path"]
      if "invalidValue" not in details and "invalidValue" in first:
        details["invalidValue"] = first["invalidValue"]
      if "message" not in details and "message" in first:
        details["message"] = first["message"]
  return details


def _format_onshape_api_error(
    method: str,
    path: str,
    status: int,
    raw_body: str,
    details: Mapping[str, Any],
    hint: str = "",
) -> str:
  """Formats a concise human/model-readable Onshape API error string."""
  parts: list[str] = []
  msg = str(details.get("message") or "").strip()
  if msg:
    parts.append(msg)
  if details.get("btType"):
    parts.append(f"btType={details['btType']}")
  if details.get("path"):
    parts.append(f"path={details['path']}")
  if "invalidValue" in details:
    parts.append(f"invalidValue={details['invalidValue']!r}")
  if details.get("code") not in (None, ""):
    parts.append(f"code={details['code']}")
  summary = " | ".join(parts) if parts else raw_body[:1200]
  if not hint and status == 403:
    if "resource does not exist" in summary.lower():
      hint = (
          " (Onshape returns HTTP 403 for deleted or non-existent documents,"
          " workspaces, or elements as well as missing permissions; verify IDs"
          " and element kind via onshape_list_documents_and_elements.)"
      )
    elif method.upper() in (
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
    ):
      hint = (
          " (HTTP 403 on write operations even for document owners usually"
          " indicates a read-only Onshape API key or OAuth2 token lacking write"
          " scope; verify key write permissions in the Onshape Developer"
          " Portal.)"
      )
  return (
      f"Onshape API Error ({status}) on {method.upper()} {path}:"
      f" {summary}{hint}"
  )


def _attach_api_error_fields(
    payload: dict[str, Any], err: Exception
) -> dict[str, Any]:
  """Attaches structured `OnshapeApiError` diagnostics to an error dict."""
  if isinstance(err, OnshapeApiError):
    if err.status_code:
      payload["http_status"] = err.status_code
    if err.error_code:
      payload["error_code"] = err.error_code
    if err.needs_setup:
      payload["needs_setup"] = True
    if err.remediation:
      payload["remediation"] = err.remediation
    if err.api_error_details:
      payload["api_error_details"] = err.api_error_details
  return payload


class OnshapeApiError(RuntimeError):
  """Raised when an Onshape REST request fails."""

  def __init__(
      self,
      message: str,
      status_code: int = 0,
      body: str = "",
      *,
      error_code: str = "",
      needs_setup: bool = False,
      remediation: str = "",
      api_error_details: Mapping[str, Any] | None = None,
  ) -> None:
    super().__init__(message)
    self.status_code = status_code
    self.body = body
    self.error_code = error_code
    self.needs_setup = needs_setup
    self.remediation = remediation
    self.api_error_details: dict[str, Any] = (
        dict(api_error_details) if api_error_details else {}
    )


def _build_pinned_onshape_opener() -> urllib.request.OpenerDirector:
  """Builds an IP-pinned no-redirect urllib opener honoring `_CA_BUNDLE`."""
  ce = _require_connector_engine()
  ctx = (
      ssl.create_default_context(cafile=_CA_BUNDLE)
      if os.path.isfile(_CA_BUNDLE)
      else None
  )
  return ce.build_pinned_opener(
      ssl_context=ctx, redirect_handler=_NoRedirectHandler()
  )


def _open_pinned_http(
    method: str,
    url: str,
    *,
    headers: Mapping[str, str],
    data: bytes | None,
    timeout: float,
    opener: Any,
    allow_loopback: bool = False,
    resolve_host_fn: Callable[[str, int], list[str]] | None = None,
    secrets_to_redact: Sequence[str] = (),
    error_context: str = "Onshape",
    needs_setup_on_error: bool = False,
    on_before_open: Callable[[], None] | None = None,
) -> tuple[int, dict[str, str], bytes]:
  """Validates SSRF/DNS, builds a pinned request, and executes one HTTP call."""
  pinned_ips = _validate_and_pin_url(
      url,
      allow_loopback=allow_loopback,
      resolve_host_fn=resolve_host_fn,
      secrets_to_redact=secrets_to_redact,
  )
  ce = _require_connector_engine()
  req = ce.make_pinned_request(
      url,
      data=data,
      headers=dict(headers),
      method=method.upper(),
      pinned_ips=pinned_ips,
  )
  if on_before_open is not None:
    on_before_open()
  safe_url = _strip_url_query(url)
  rem = get_credentials_remediation() if needs_setup_on_error else ""
  try:
    with opener.open(req, timeout=timeout) as resp:
      return (
          int(resp.status),
          {k.lower(): v for k, v in resp.headers.items()},
          resp.read(),
      )
  except urllib.error.HTTPError as http_err:
    try:
      body_bytes = http_err.read() if http_err.fp else b""
    finally:
      http_err.close()
    return (
        int(http_err.code),
        {k.lower(): v for k, v in http_err.headers.items()},
        body_bytes,
    )
  except ce.ConnectorError as conn_err:
    raise OnshapeApiError(
        f"Blocked {error_context} request ({safe_url}):"
        f" {_scrub_error_text(str(conn_err), secrets_to_redact)}",
        error_code="onshape_ssrf_blocked",
        needs_setup=needs_setup_on_error,
        remediation=rem,
    ) from conn_err
  except (urllib.error.URLError, OSError, http.client.HTTPException) as err:
    raise OnshapeApiError(
        f"Network error contacting {error_context} ({safe_url}):"
        f" {_scrub_error_text(str(err), secrets_to_redact)}",
        needs_setup=needs_setup_on_error,
        remediation=rem,
    ) from err
