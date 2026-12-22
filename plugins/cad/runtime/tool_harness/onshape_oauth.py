"""Onshape OAuth2 PKCE flow, token exchange/refresh, and credential discovery."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import hmac
import json
import os
import pathlib
import secrets
import sys
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

# pylint: disable=g-import-not-at-top
if (
    __name__.startswith("_gemcad_dynamic_")
    and "_gemcad_dynamic_onshape_policy" in sys.modules
    and "_gemcad_dynamic_onshape_oauth_store" in sys.modules
):
  _policy: Any = sys.modules["_gemcad_dynamic_onshape_policy"]
  _oauth_store: Any = sys.modules["_gemcad_dynamic_onshape_oauth_store"]
else:
  try:
    from tool_harness import onshape_oauth_store as _oauth_store
    from tool_harness import onshape_policy as _policy
  except ImportError:
    try:
      from tool_harness import onshape_oauth_store as _oauth_store  # type: ignore[no-redef]
      from tool_harness import onshape_policy as _policy  # type: ignore[no-redef]
    except ImportError:
      import onshape_oauth_store as _oauth_store  # type: ignore[no-redef]
      import onshape_policy as _policy  # type: ignore[no-redef]
# pylint: enable=g-import-not-at-top

ONSHAPE_CREDENTIALS_MISSING_ERROR_CODE = (
    _policy.ONSHAPE_CREDENTIALS_MISSING_ERROR_CODE
)
ONSHAPE_OAUTH_APP_MISSING_ERROR_CODE = (
    _policy.ONSHAPE_OAUTH_APP_MISSING_ERROR_CODE
)
ONSHAPE_OAUTH_DEFAULT_REDIRECT_URI = _policy.ONSHAPE_OAUTH_DEFAULT_REDIRECT_URI
ONSHAPE_OAUTH_DEFAULT_SCOPE = _policy.ONSHAPE_OAUTH_DEFAULT_SCOPE
OnshapeApiError = _policy.OnshapeApiError
_ONSHAPE_OAUTH_LOCK = _policy._ONSHAPE_OAUTH_LOCK  # pylint: disable=protected-access
_build_pinned_onshape_opener = _policy._build_pinned_onshape_opener  # pylint: disable=protected-access
_check_onshape_host_policy = _policy._check_onshape_host_policy  # pylint: disable=protected-access
_get_secret_store_value = _policy._get_secret_store_value  # pylint: disable=protected-access
_is_external_mode = _policy._is_external_mode  # pylint: disable=protected-access
_load_env_file = _policy._load_env_file  # pylint: disable=protected-access
_load_json_creds = _policy._load_json_creds  # pylint: disable=protected-access
_load_yaml_config = _policy._load_yaml_config  # pylint: disable=protected-access
_normalize_oauth_host_key = _policy._normalize_oauth_host_key  # pylint: disable=protected-access
_onshape_vault_next_action = _policy._onshape_vault_next_action  # pylint: disable=protected-access
_open_pinned_http = _policy._open_pinned_http  # pylint: disable=protected-access
_redact_payload = _policy._redact_payload  # pylint: disable=protected-access
_resolve_facade_override = _policy._resolve_facade_override  # pylint: disable=protected-access
_resolve_plugin_data_dir = _policy._resolve_plugin_data_dir  # pylint: disable=protected-access
_scrub_error_text = _policy._scrub_error_text  # pylint: disable=protected-access
_strip_url_query = _policy._strip_url_query  # pylint: disable=protected-access
_validate_and_pin_url = _policy._validate_and_pin_url  # pylint: disable=protected-access
build_onshape_keyless_guidance = _policy.build_onshape_keyless_guidance
get_credentials_remediation = _policy.get_credentials_remediation
get_default_base_url = _policy.get_default_base_url
is_google_enterprise_host = _policy.is_google_enterprise_host
secret_store = _policy.secret_store
validate_api_tokens = _policy.validate_api_tokens

_prune_pending_pkce = _oauth_store._prune_pending_pkce  # pylint: disable=protected-access
_read_oauth_store = _oauth_store._read_oauth_store  # pylint: disable=protected-access
_read_oauth_store_for_write = _oauth_store._read_oauth_store_for_write  # pylint: disable=protected-access
_resolve_oauth_endpoints = _oauth_store._resolve_oauth_endpoints  # pylint: disable=protected-access
_write_oauth_store_atomic = _oauth_store._write_oauth_store_atomic  # pylint: disable=protected-access
generate_pkce_pair = _oauth_store.generate_pkce_pair
is_oauth_token_expired = _oauth_store.is_oauth_token_expired
load_onshape_oauth_app_config = _oauth_store.load_onshape_oauth_app_config
load_onshape_oauth_token = _oauth_store.load_onshape_oauth_token
resolve_onshape_oauth_path = _oauth_store.resolve_onshape_oauth_path
save_onshape_oauth_token = _oauth_store.save_onshape_oauth_token


def build_onshape_oauth_authorize_url(
    *,
    base_url: str = "",
    client_id: str = "",
    redirect_uri: str = "",
    authorize_url: str = "",
    token_url: str = "",
    scope: str = "",
    state: str = "",
    oauth_path: str = "",
    app_config_path: str = "",
    allow_public_onshape: bool = False,
    persist_state: bool = True,
) -> dict[str, Any]:
  """Builds an Onshape OAuth2 PKCE (`S256`) authorization URL and stores state.

  Args:
    base_url: Target Onshape base URL (defaults to `get_default_base_url()`).
    client_id: Optional OAuth2 client ID (overrides env/file config).
    redirect_uri: Optional OAuth2 redirect URI (overrides env/file config).
    authorize_url: Optional OAuth2 authorization endpoint URL override.
    token_url: Optional OAuth2 token endpoint URL override.
    scope: Optional space-delimited OAuth2 scopes.
    state: Must remain empty; CSRF state is generated strictly on the server and
      any caller-supplied value is rejected with `ValueError`.
    oauth_path: Optional explicit `onshape_oauth.json` path.
    app_config_path: Optional explicit `onshape_oauth_app.json` path.
    allow_public_onshape: Must remain False for internal enterprise policy.
    persist_state: If True, stores the pending PKCE verifier keyed by `state` in
      the owner-only (`0600`) OAuth store for later code exchange.

  Returns:
    Dict with `authorize_url`, `oauth_authorize_url`, `state`, `code_challenge`,
    `code_challenge_method`, `redirect_uri`, `base_url`, `token_url`, and
    `client_id`.

  Raises:
    ValueError: If `client_id` is missing, `state` is caller-supplied, or
      `oauth_path` points into CitC.
    OnshapeApiError: If `base_url` violates host policy.
  """
  clean_base = (base_url or get_default_base_url()).strip().rstrip("/")
  _check_onshape_host_policy(
      clean_base,
      allow_public_onshape=allow_public_onshape,
      require_base_only=True,
  )
  app_cfg = load_onshape_oauth_app_config(
      client_id=client_id,
      redirect_uri=redirect_uri,
      authorize_url=authorize_url,
      token_url=token_url,
      scope=scope,
      app_config_path=app_config_path,
  )
  eff_client_id = app_cfg["client_id"]
  if not eff_client_id:
    raise ValueError(
        "Missing Onshape OAuth2 client_id. Set GEMCAD_ONSHAPE_OAUTH_CLIENT_ID "
        "or configure ~/.config/gemcad/onshape_oauth_app.json."
    )
  eff_redirect = app_cfg["redirect_uri"]
  eff_scope = app_cfg["scope"]
  eff_auth_url, eff_token_url = _resolve_oauth_endpoints(clean_base, app_cfg)
  _check_onshape_host_policy(
      eff_auth_url, allow_public_onshape=allow_public_onshape
  )
  _check_onshape_host_policy(
      eff_token_url, allow_public_onshape=allow_public_onshape
  )

  code_verifier, code_challenge = generate_pkce_pair()
  if str(state or "").strip():
    raise ValueError(
        "Caller-supplied OAuth2 `state` override is not permitted; CSRF state"
        " is generated strictly on the server."
    )
  resolved_state = secrets.token_urlsafe(32)

  query: dict[str, str] = {
      "response_type": "code",
      "client_id": eff_client_id,
      "redirect_uri": eff_redirect,
      "code_challenge": code_challenge,
      "code_challenge_method": "S256",
      "state": resolved_state,
  }
  if eff_scope:
    query["scope"] = eff_scope

  sep = "&" if "?" in eff_auth_url else "?"
  full_authorize_url = f"{eff_auth_url}{sep}{urllib.parse.urlencode(query)}"

  if persist_state:
    store_path = resolve_onshape_oauth_path(oauth_path)
    now = time.time()
    with _ONSHAPE_OAUTH_LOCK:
      store = _read_oauth_store_for_write(store_path, explicit_path=oauth_path)
      pending = _prune_pending_pkce(store["pending_pkce"], now=now)
      pending[resolved_state] = {
          "code_verifier": code_verifier,
          "code_challenge": code_challenge,
          "redirect_uri": eff_redirect,
          "base_url": clean_base,
          "token_url": eff_token_url,
          "client_id": eff_client_id,
          "scope": eff_scope,
          "created_at": now,
      }
      store["pending_pkce"] = _prune_pending_pkce(pending, now=now)
      _write_oauth_store_atomic(store_path, store)

  return {
      "authorize_url": full_authorize_url,
      "oauth_authorize_url": full_authorize_url,
      "state": resolved_state,
      "code_challenge": code_challenge,
      "code_challenge_method": "S256",
      "redirect_uri": eff_redirect,
      "base_url": clean_base,
      "token_url": eff_token_url,
      "client_id": eff_client_id,
      "scope": eff_scope,
  }


def build_onshape_oauth2_guidance(
    *,
    base_url: str = "",
    oauth_path: str = "",
    app_config_path: str = "",
    allow_public_onshape: bool = False,
) -> dict[str, Any]:
  """Returns OAuth2 setup/login guidance and PKCE authorize URL if ready."""
  clean_base = (base_url or get_default_base_url()).strip().rstrip("/")
  app_cfg = load_onshape_oauth_app_config(app_config_path=app_config_path)
  app_configured = bool(app_cfg["client_id"])
  if _is_external_mode():
    summary_text = (
        "Native Onshape OAuth2 (Authorization Code + PKCE S256 + refresh"
        " token) supports Onshape orgs and accounts with API keys disabled."
    )
  else:
    summary_text = (
        "Native Onshape OAuth2 (Authorization Code + PKCE S256 + "
        "refresh token) supports enterprise orgs with API keys disabled "
        "(e.g. cad.onshape.com, google-css.onshape.com)."
    )
  guidance: dict[str, Any] = {
      "oauth_app_configured": app_configured,
      "oauth2_guidance": {
          "summary": summary_text,
          "token_store_path": "~/.config/gemcad/onshape_oauth.json",
          "token_store_env": "GEMCAD_ONSHAPE_OAUTH_PATH",
          "app_config_path": "~/.config/gemcad/onshape_oauth_app.json",
          "app_config_env_vars": [
              "GEMCAD_ONSHAPE_OAUTH_CLIENT_ID",
              "GEMCAD_ONSHAPE_OAUTH_CLIENT_SECRET",
              "GEMCAD_ONSHAPE_OAUTH_REDIRECT_URI",
          ],
          "steps": [
              (
                  "1. Configure GEMCAD_ONSHAPE_OAUTH_CLIENT_ID (or "
                  "~/.config/gemcad/onshape_oauth_app.json)."
              ),
              (
                  "2. Call onshape_entitlement_audit(action='oauth_start', "
                  f"base_url='{clean_base}') to obtain a PKCE S256 login URL."
              ),
              (
                  "3. Open the URL, authorize, enter the callback code via"
                  " `gemcad_manage_secrets` (key `'onshape.oauth_code'`) or"
                  " `GEMCAD_ONSHAPE_OAUTH_CODE`, and call"
                  " onshape_entitlement_audit(action='oauth_exchange_code',"
                  " state='<state>')."
              ),
          ],
      },
  }
  if app_configured:
    try:
      auth_info = build_onshape_oauth_authorize_url(
          base_url=clean_base,
          oauth_path=oauth_path,
          app_config_path=app_config_path,
          allow_public_onshape=allow_public_onshape,
          persist_state=True,
      )
    except OSError:
      auth_info = build_onshape_oauth_authorize_url(
          base_url=clean_base,
          oauth_path=oauth_path,
          app_config_path=app_config_path,
          allow_public_onshape=allow_public_onshape,
          persist_state=False,
      )
    except (ValueError, OnshapeApiError):
      auth_info = None
    if auth_info is not None:
      guidance["oauth_authorize_url"] = auth_info["oauth_authorize_url"]
      guidance["oauth_state"] = auth_info["state"]
      guidance["oauth_code_challenge"] = auth_info["code_challenge"]
      guidance["oauth_code_challenge_method"] = "S256"
  return guidance


def discover_onshape_credentials(
    *,
    creds_path: str = "",
    access_key: str = "",
    secret_key: str = "",
    base_url: str = "",
    oauth_path: str = "",
    app_config_path: str = "",
) -> dict[str, Any]:
  """Discovers Onshape HMAC API key or OAuth2 Bearer credentials.

  Checks in priority order:
    1. Existing API keys (`access_key` + `secret_key` via args, env vars
       `ONSHAPE_ACCESS_KEY`/`ONSHAPE_SECRET_KEY`, explicit `creds_path` /
       `ONSHAPE_CREDENTIALS_PATH`, `~/.onshape_client_config.yaml`,
       `~/.onshape_credentials.json`, or `~/.onshape_env`).
    2. Native OAuth2 per-host Bearer token store (`~/.config/gemcad/`
       `onshape_oauth.json` or `GEMCAD_ONSHAPE_OAUTH_PATH`) matching target
       `base_url` (or default host when `base_url` is unset).
    3. Neither present: returns `status="needs_credentials"` with both API key
       guidance and OAuth2 PKCE setup/login guidance.

  Args:
    creds_path: Optional explicit HMAC credentials file path.
    access_key: Optional explicit HMAC access key.
    secret_key: Optional explicit HMAC secret key.
    base_url: Optional target Onshape base URL.
    oauth_path: Optional explicit OAuth2 token store file path.
    app_config_path: Optional explicit OAuth2 app config file path.

  Returns:
    Sanitized dict with `status`, `configured`, `auth_mode`, `access_key`,
    `secret_key`, `base_url`, `source`, `oauth_configured`,
    `oauth_app_configured`, `oauth_expires_in_s`, `oauth_mcp_configured`, and
    `error` (if invalid).
  """
  home = pathlib.Path.home()
  explicit = (
      creds_path or os.environ.get("ONSHAPE_CREDENTIALS_PATH", "")
  ).strip()
  ak = (
      access_key
      or os.environ.get("ONSHAPE_ACCESS_KEY", "")
      or os.environ.get("ONSHAPE_API_ACCESS_KEY", "")
  ).strip()
  sk = (
      secret_key
      or os.environ.get("ONSHAPE_SECRET_KEY", "")
      or os.environ.get("ONSHAPE_API_SECRET_KEY", "")
  ).strip()
  bu = (base_url or os.environ.get("ONSHAPE_BASE_URL", "")).strip()
  explicit_base_provided = bool(bu)
  source = "environment" if (ak and sk) else ""

  if not (ak and sk) and not explicit:
    store_ak = _get_secret_store_value("onshape.access_key")
    store_sk = _get_secret_store_value("onshape.secret_key")
    if store_ak and store_sk:
      ak = ak or store_ak
      sk = sk or store_sk
      source = source or "secret_store:onshape"

  candidates: list[tuple[str, pathlib.Path]] = []
  if explicit:
    candidates.append(("explicit_file", pathlib.Path(explicit).expanduser()))
  else:
    candidates.extend([
        ("yaml_config", home / ".onshape_client_config.yaml"),
        ("json_creds", home / ".onshape_credentials.json"),
        ("env_file", home / ".onshape_env"),
    ])

  load_error = ""
  for label, path_obj in candidates:
    if ak and sk and bu:
      break
    if not path_obj.is_file():
      continue
    try:
      if path_obj.suffix.lower() in (".yaml", ".yml"):
        parsed = _load_yaml_config(str(path_obj))
      elif path_obj.suffix.lower() == ".json":
        parsed = _load_json_creds(str(path_obj))
      else:
        parsed = _load_env_file(str(path_obj))
      if not ak and parsed.get("access_key"):
        ak = parsed["access_key"].strip()
        source = source or f"{label}:{path_obj.name}"
      if not sk and parsed.get("secret_key"):
        sk = parsed["secret_key"].strip()
        source = source or f"{label}:{path_obj.name}"
      if not bu and parsed.get("base_url"):
        bu = parsed["base_url"].strip()
        explicit_base_provided = True
    except (OSError, ValueError) as err:
      load_error = str(err)

  oauth_tokens_path = home / ".gemini" / "antigravity" / "mcp_oauth_tokens.json"
  oauth_mcp_configured = False
  if oauth_tokens_path.is_file():
    try:
      raw_tok = oauth_tokens_path.read_text(encoding="utf-8")
      oauth_mcp_configured = "fs-mcp.labs.onshape.app" in raw_tok
    except OSError:
      pass

  resolved_base = (bu or get_default_base_url()).strip().rstrip("/")
  configured = False
  auth_mode = "none"
  validation_error = load_error
  if ak and sk:
    try:
      ak, sk = validate_api_tokens(ak, sk)
      configured = True
      auth_mode = "hmac"
    except ValueError as err:
      validation_error = str(err)

  app_cfg = load_onshape_oauth_app_config(app_config_path=app_config_path)
  oauth_app_configured = bool(app_cfg["client_id"])
  oauth_entry: dict[str, Any] | None = None
  resolved_oauth_path = ""
  oauth_base = ""
  try:
    oauth_entry, oauth_base, resolved_oauth_path = load_onshape_oauth_token(
        base_url=bu if explicit_base_provided else "",
        oauth_path=oauth_path,
        match_exact_host=explicit_base_provided,
    )
  except (ValueError, RuntimeError, OSError) as err:
    if not validation_error:
      validation_error = str(err)

  now = time.time()
  oauth_access_token = ""
  oauth_refresh_token = ""
  oauth_expires_at = 0.0
  oauth_expires_in_s: int | None = None
  oauth_expired = False
  oauth_has_refresh_token = False
  oauth_configured = False
  oauth_token_url = ""

  if oauth_entry is not None:
    raw_access = str(oauth_entry.get("access_token") or "").strip()
    raw_refresh = str(oauth_entry.get("refresh_token") or "").strip()
    try:
      oauth_expires_at = float(oauth_entry.get("expires_at") or 0.0)
    except (TypeError, ValueError):
      oauth_expires_at = 0.0
    if oauth_expires_at > 0.0:
      oauth_expires_in_s = int(round(oauth_expires_at - now))
    oauth_expired = is_oauth_token_expired(oauth_entry, now=now, skew_s=0.0)
    oauth_has_refresh_token = bool(raw_refresh)
    if raw_access and (not oauth_expired or oauth_has_refresh_token):
      oauth_access_token = raw_access
      oauth_refresh_token = raw_refresh
      oauth_configured = True
      oauth_token_url = str(oauth_entry.get("token_url") or "").strip()
    elif raw_access and oauth_expired and not oauth_has_refresh_token:
      if not configured:
        validation_error = (
            "Stored Onshape OAuth2 access token is expired and has no "
            "refresh_token; re-authenticate via OAuth2."
        )

  # Waterfall step 2: OAuth2 Bearer credentials when API keys are absent.
  if not configured and oauth_configured:
    configured = True
    auth_mode = "oauth2"
    source = "oauth2"
    if oauth_base:
      resolved_base = oauth_base.rstrip("/")
    validation_error = ""

  _, default_token_url = _resolve_oauth_endpoints(resolved_base, app_cfg)
  eff_token_url = oauth_token_url or default_token_url
  eff_client_id = (
      str((oauth_entry or {}).get("client_id") or "").strip()
      or app_cfg["client_id"]
  )

  result: dict[str, Any] = {
      "status": "ok" if configured else "needs_credentials",
      "configured": configured,
      "auth_mode": auth_mode,
      "access_key": ak if auth_mode == "hmac" else "",
      "secret_key": sk if auth_mode == "hmac" else "",
      "base_url": resolved_base,
      "source": source or "unconfigured",
      "oauth_configured": oauth_configured,
      "oauth_app_configured": oauth_app_configured,
      "oauth_access_token": oauth_access_token if auth_mode == "oauth2" else "",
      "oauth_refresh_token": (
          oauth_refresh_token if auth_mode == "oauth2" else ""
      ),
      "oauth_expires_at": oauth_expires_at if oauth_entry is not None else 0.0,
      "oauth_expires_in_s": oauth_expires_in_s,
      "oauth_expired": oauth_expired,
      "oauth_has_refresh_token": oauth_has_refresh_token,
      "oauth_path": resolved_oauth_path,
      "oauth_token_url": eff_token_url,
      "oauth_client_id": eff_client_id,
      "oauth_client_secret": app_cfg["client_secret"],
      "oauth_redirect_uri": app_cfg["redirect_uri"],
      "oauth_mcp_configured": oauth_mcp_configured,
      "error": validation_error,
  }
  if not configured:
    result["error_code"] = ONSHAPE_CREDENTIALS_MISSING_ERROR_CODE
    result["remediation"] = get_credentials_remediation()
    result.update(
        build_onshape_oauth2_guidance(
            base_url=resolved_base,
            oauth_path=oauth_path,
            app_config_path=app_config_path,
        )
    )
    if oauth_mcp_configured:
      result.update(build_onshape_keyless_guidance(True))
  return result


def _post_oauth_token_form(
    token_url: str,
    form_fields: Mapping[str, str],
    *,
    timeout: float = 30.0,
    allow_public_onshape: bool = False,
    allow_loopback: bool = False,
    resolve_host_fn: Callable[[str, int], list[str]] | None = None,
    opener: Any = None,
) -> dict[str, Any]:
  """Posts a form-encoded OAuth2 token request over an IP-pinned connection."""
  _check_onshape_host_policy(
      token_url,
      allow_public_onshape=allow_public_onshape,
      allow_loopback=allow_loopback,
  )
  form_secrets = tuple(
      val
      for key in ("code", "code_verifier", "client_secret", "refresh_token")
      if (val := str(form_fields.get(key) or "").strip())
  )
  encoded = urllib.parse.urlencode(
      {k: v for k, v in form_fields.items() if v}
  ).encode("utf-8")
  status, _, body_bytes = _open_pinned_http(
      "POST",
      token_url,
      headers={
          "Content-Type": "application/x-www-form-urlencoded",
          "Accept": "application/json",
          "User-Agent": "GemCAD-OnshapeAdapter/1.0",
      },
      data=encoded,
      timeout=timeout,
      opener=(opener if opener is not None else _build_pinned_onshape_opener()),
      allow_loopback=allow_loopback,
      resolve_host_fn=resolve_host_fn,
      secrets_to_redact=form_secrets,
      error_context="Onshape OAuth2 token endpoint",
      needs_setup_on_error=True,
  )

  raw_text = body_bytes.decode("utf-8", errors="replace").strip()
  parsed: dict[str, Any] = {}
  if raw_text.startswith("{"):
    try:
      loaded = json.loads(raw_text)
      if isinstance(loaded, Mapping):
        parsed = dict(loaded)
    except ValueError:
      pass

  error_secrets = form_secrets + tuple(
      val
      for key in ("access_token", "refresh_token", "client_secret")
      if (val := str(parsed.get(key) or "").strip())
  )
  if status < 200 or status >= 300:
    redacted_raw = _scrub_error_text(raw_text, error_secrets)
    try:
      redacted_loaded = json.loads(redacted_raw) if redacted_raw else {}
    except ValueError:
      redacted_loaded = parsed
    redacted_parsed = (
        _redact_payload(redacted_loaded, error_secrets)
        if isinstance(redacted_loaded, Mapping)
        else {}
    )
    err_code = str(redacted_parsed.get("error") or "").strip()
    err_desc = str(
        redacted_parsed.get("error_description")
        or redacted_parsed.get("message")
        or ""
    ).strip()
    detail = (
        f"{err_code}: {err_desc}".strip(": ")
        if (err_code or err_desc)
        else redacted_raw[:800]
    )
    raise OnshapeApiError(
        f"Onshape OAuth2 token endpoint error ({status}) at"
        f" {_strip_url_query(token_url)}: {detail}",
        status_code=status,
        body=redacted_raw[:1200],
        error_code=err_code or "onshape_oauth_token_error",
        needs_setup=True,
        remediation=get_credentials_remediation(),
        api_error_details=redacted_parsed or None,
    )

  if not parsed or not str(parsed.get("access_token") or "").strip():
    raise OnshapeApiError(
        "Onshape OAuth2 token endpoint returned no `access_token`.",
        status_code=status,
        body=_scrub_error_text(raw_text, error_secrets)[:1200],
        error_code="onshape_oauth_invalid_response",
        needs_setup=True,
    )
  return parsed


def exchange_onshape_oauth_code(
    *,
    code: str,
    state: str = "",
    code_verifier: str = "",
    base_url: str = "",
    redirect_uri: str = "",
    client_id: str = "",
    client_secret: str = "",
    token_url: str = "",
    oauth_path: str = "",
    app_config_path: str = "",
    allow_public_onshape: bool = False,
) -> dict[str, Any]:
  """Exchanges an OAuth2 authorization code (+ PKCE verifier) for tokens.

  Validates `state` against pending PKCE entries saved by
  `build_onshape_oauth_authorize_url()`, exchanges the code at the token
  endpoint, and atomically persists the resulting tokens per host (`0600`).

  Args:
    code: Authorization code returned by the Onshape OAuth2 callback.
    state: CSRF state returned by the OAuth2 callback (matched against pending
      PKCE state).
    code_verifier: Optional explicit PKCE verifier (required only if `state` is
      omitted).
    base_url: Optional target Onshape Enterprise base URL.
    redirect_uri: Optional OAuth2 redirect URI override.
    client_id: Optional OAuth2 client ID override.
    client_secret: Optional OAuth2 client secret override.
    token_url: Optional OAuth2 token endpoint URL override.
    oauth_path: Optional explicit `onshape_oauth.json` path.
    app_config_path: Optional explicit `onshape_oauth_app.json` path.
    allow_public_onshape: Must stay False for Google business data.

  Returns:
    Sanitized OAuth2 auth summary (never returns raw access/refresh tokens).

  Raises:
    ValueError: If `code` is missing, `state` is invalid/expired, `base_url`
      does not match the origin bound to `state`, or `client_id` is missing.
    RuntimeError: If `secret_store` is unavailable to verify origin bindings.
    OnshapeApiError: If host policy is violated or token exchange fails.
  """
  clean_code = (code or "").strip()
  if not clean_code:
    raise ValueError("Missing OAuth2 authorization `code`.")

  clean_state = (state or "").strip()
  clean_verifier = (code_verifier or "").strip()
  store_path = resolve_onshape_oauth_path(oauth_path, for_read=True)
  pending_record: dict[str, Any] | None = None

  if clean_state:
    with _ONSHAPE_OAUTH_LOCK:
      store = _read_oauth_store(store_path)
      matched_state_key = ""
      raw_pending: Any = None
      for candidate_state, candidate_rec in store["pending_pkce"].items():
        if hmac.compare_digest(str(candidate_state), clean_state):
          matched_state_key = str(candidate_state)
          raw_pending = candidate_rec
          break
      if not matched_state_key or not isinstance(raw_pending, Mapping):
        raise ValueError(
            "Invalid or expired OAuth2 `state` parameter. Start a fresh PKCE "
            "login via onshape_entitlement_audit(action='oauth_start')."
        )
      pending_record = dict(raw_pending)
      pending_base = (
          str(pending_record.get("base_url") or "").strip().rstrip("/")
      )
      if not pending_base:
        raise ValueError(
            "Pending OAuth2 `state` record is missing a bound `base_url`."
        )
      caller_base = (base_url or "").strip().rstrip("/")
      if caller_base:
        if secret_store is None:
          raise RuntimeError(
              "GemCAD SecretStore is unavailable; cannot verify OAuth2 origin."
          )
        if secret_store.origin_from_url(
            caller_base
        ) != secret_store.origin_from_url(pending_base):
          raise ValueError(
              "OAuth2 `base_url` does not match the origin bound to `state`."
          )
      # Consume pending PKCE state atomically BEFORE the HTTP token POST to
      # prevent concurrent replay races.
      store["pending_pkce"].pop(matched_state_key, None)
      store["pending_pkce"] = _prune_pending_pkce(store["pending_pkce"])
      if store_path.is_file():
        _write_oauth_store_atomic(store_path, store)
    clean_state = matched_state_key
    if not clean_verifier:
      clean_verifier = str(pending_record.get("code_verifier") or "").strip()
  elif not clean_verifier:
    raise ValueError(
        "OAuth2 code exchange requires `state` (from oauth_start) or an "
        "explicit PKCE `code_verifier`."
    )

  if not clean_verifier:
    raise ValueError("Missing PKCE `code_verifier` for OAuth2 code exchange.")

  if pending_record is not None:
    eff_base = str(pending_record.get("base_url") or "").strip().rstrip("/")
  else:
    eff_base = ((base_url or "").strip() or get_default_base_url()).rstrip("/")
  _check_onshape_host_policy(
      eff_base,
      allow_public_onshape=allow_public_onshape,
      require_base_only=True,
  )

  app_cfg = load_onshape_oauth_app_config(
      client_id=client_id or str((pending_record or {}).get("client_id") or ""),
      client_secret=client_secret,
      redirect_uri=redirect_uri
      or str((pending_record or {}).get("redirect_uri") or ""),
      token_url=token_url or str((pending_record or {}).get("token_url") or ""),
      app_config_path=app_config_path,
  )
  eff_client_id = app_cfg["client_id"]
  if not eff_client_id:
    raise ValueError(
        "Missing Onshape OAuth2 client_id. Set GEMCAD_ONSHAPE_OAUTH_CLIENT_ID "
        "or configure ~/.config/gemcad/onshape_oauth_app.json."
    )
  _, eff_token_url = _resolve_oauth_endpoints(eff_base, app_cfg)

  form: dict[str, str] = {
      "grant_type": "authorization_code",
      "code": clean_code,
      "client_id": eff_client_id,
      "redirect_uri": app_cfg["redirect_uri"],
      "code_verifier": clean_verifier,
  }
  if app_cfg["client_secret"]:
    form["client_secret"] = app_cfg["client_secret"]

  token_resp = _call_post_oauth_token_form(
      eff_token_url,
      form,
      allow_public_onshape=allow_public_onshape,
  )
  raw_expires = token_resp.get("expires_in")
  expires_in: float | None = None
  if raw_expires is not None:
    try:
      expires_in = float(raw_expires)
    except (TypeError, ValueError):
      expires_in = 3600.0
  else:
    expires_in = 3600.0

  saved = save_onshape_oauth_token(
      base_url=eff_base,
      access_token=str(token_resp["access_token"]),
      refresh_token=str(token_resp.get("refresh_token") or ""),
      expires_in=expires_in,
      token_type=str(token_resp.get("token_type") or "Bearer"),
      scope=str(token_resp.get("scope") or app_cfg["scope"]),
      token_url=eff_token_url,
      client_id=eff_client_id,
      oauth_path=oauth_path,
      consume_state="",
  )
  expires_in_s = (
      int(round(float(saved["expires_at"]) - time.time()))
      if float(saved.get("expires_at") or 0.0) > 0.0
      else None
  )
  return {
      "status": "ok",
      "configured": True,
      "credentials_configured": True,
      "ready_for_api_calls": True,
      "needs_setup": False,
      "credential_source": "oauth2",
      "auth_mode": "oauth2",
      "oauth_configured": True,
      "oauth_expires_in_s": expires_in_s,
      "has_refresh_token": bool(saved.get("refresh_token")),
      "base_url": saved["base_url"],
      "host_key": saved["host_key"],
      "scope": saved.get("scope", ""),
      "oauth_path": saved["oauth_path"],
  }


def refresh_onshape_oauth_token(
    *,
    base_url: str = "",
    refresh_token: str = "",
    client_id: str = "",
    client_secret: str = "",
    token_url: str = "",
    oauth_path: str = "",
    app_config_path: str = "",
    allow_public_onshape: bool = False,
    _allow_loopback_for_testing: bool = False,
    _resolve_host_fn: Callable[[str, int], list[str]] | None = None,
) -> dict[str, Any]:
  """Refreshes an Onshape OAuth2 token and atomically persists rotated tokens.

  Args:
    base_url: Target Onshape Enterprise base URL.
    refresh_token: Optional explicit refresh token (loads from store if empty).
    client_id: Optional OAuth2 client ID override.
    client_secret: Optional OAuth2 client secret override.
    token_url: Optional OAuth2 token endpoint URL override.
    oauth_path: Optional explicit `onshape_oauth.json` path.
    app_config_path: Optional explicit `onshape_oauth_app.json` path.
    allow_public_onshape: Must stay False for Google business data.
    _allow_loopback_for_testing: Internal test-only loopback opt-in.
    _resolve_host_fn: Optional internal DNS resolver override for tests.

  Returns:
    Updated token dict including `access_token`, `refresh_token`, `expires_at`,
    `expires_in_s`, `base_url`, `host_key`, `oauth_path`, and `rotated`.

  Raises:
    ValueError: If no refresh token is available.
    OnshapeApiError: If host policy is violated or refresh request fails.
  """
  stored_entry, stored_base, _ = load_onshape_oauth_token(
      base_url=base_url,
      oauth_path=oauth_path,
      match_exact_host=bool((base_url or "").strip()),
  )
  eff_refresh = (refresh_token or "").strip() or str(
      (stored_entry or {}).get("refresh_token") or ""
  ).strip()
  if not eff_refresh:
    raise ValueError(
        "No Onshape OAuth2 refresh_token available; re-authenticate via "
        "onshape_entitlement_audit(action='oauth_start')."
    )
  eff_base = (
      (base_url or "").strip() or stored_base or get_default_base_url()
  ).rstrip("/")
  _check_onshape_host_policy(
      eff_base,
      allow_public_onshape=allow_public_onshape,
      allow_loopback=_allow_loopback_for_testing,
      require_base_only=True,
  )

  app_cfg = load_onshape_oauth_app_config(
      client_id=client_id or str((stored_entry or {}).get("client_id") or ""),
      client_secret=client_secret,
      token_url=token_url or str((stored_entry or {}).get("token_url") or ""),
      app_config_path=app_config_path,
  )
  _, eff_token_url = _resolve_oauth_endpoints(
      eff_base, app_cfg, allow_loopback=_allow_loopback_for_testing
  )

  form: dict[str, str] = {
      "grant_type": "refresh_token",
      "refresh_token": eff_refresh,
  }
  if app_cfg["client_id"]:
    form["client_id"] = app_cfg["client_id"]
  if app_cfg["client_secret"]:
    form["client_secret"] = app_cfg["client_secret"]

  token_resp = _call_post_oauth_token_form(
      eff_token_url,
      form,
      allow_public_onshape=allow_public_onshape,
      allow_loopback=_allow_loopback_for_testing,
      resolve_host_fn=_resolve_host_fn,
  )
  new_refresh = (
      str(token_resp.get("refresh_token") or "").strip() or eff_refresh
  )
  raw_expires = token_resp.get("expires_in")
  try:
    expires_in = float(raw_expires) if raw_expires is not None else 3600.0
  except (TypeError, ValueError):
    expires_in = 3600.0

  saved = save_onshape_oauth_token(
      base_url=eff_base,
      access_token=str(token_resp["access_token"]),
      refresh_token=new_refresh,
      expires_in=expires_in,
      token_type=str(token_resp.get("token_type") or "Bearer"),
      scope=str(
          token_resp.get("scope")
          or (stored_entry or {}).get("scope")
          or app_cfg["scope"]
      ),
      token_url=eff_token_url,
      client_id=app_cfg["client_id"],
      oauth_path=oauth_path,
  )
  expires_in_s = (
      int(round(float(saved["expires_at"]) - time.time()))
      if float(saved.get("expires_at") or 0.0) > 0.0
      else None
  )
  return {
      **saved,
      "expires_in_s": expires_in_s,
      "rotated": new_refresh != eff_refresh,
  }


_orig_post_oauth_token_form = _post_oauth_token_form


def _call_post_oauth_token_form(*args: Any, **kwargs: Any) -> dict[str, Any]:
  fn = _resolve_facade_override(
      "_post_oauth_token_form",
      _post_oauth_token_form,
      _orig_post_oauth_token_form,
  )
  return fn(*args, **kwargs)
