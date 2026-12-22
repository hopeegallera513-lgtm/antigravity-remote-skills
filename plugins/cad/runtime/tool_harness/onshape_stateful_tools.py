"""Stateful PTC Onshape Enterprise 14-tool REST v6/v9/v10 suite for GemCAD.

Provides a zero-external-dependency (pure Python stdlib) HMAC-SHA256 REST client
and stateful session (`OnshapeStatefulSession`) following Google's FluentCAD
reference implementation (`fluentcad_to_onshape` / `onshape_to_fluentcad`):
  1. Multi-source Enterprise credential loading (`~/.onshape_client_config.yaml`,
     `~/.onshape_credentials.json`, `~/.onshape_env`, or `ONSHAPE_*` env vars)
     with Google Enterprise hostname policy guards (rejects public
     `cad.onshape.com` by default) and per-session API call budget tracking
     (Enterprise Full seats include 10k API calls/year; $0.06/call overage).
  2. Native human-readable parametric CAD authoring: Variable Studios,
     `WELL_DEFINED` constrained sketches (`BTMSketch-151`), `importDerived`
     Master Sketches, offset `cPlane`, `extrude`, `revolve`, `fillet`,
     `chamfer`, `shell`, `mateConnector`, and FeatureScript evaluation /
     Feature Studio CRUD.
  3. Full 3D B-Rep, material, RGB appearance, mass-property, and kinematic
     assembly inspection & editing (occurrences, rigid 4x4 SVD/orthogonalized
     transforms, `FASTENED`/`REVOLUTE`/`SLIDER`/`CYLINDRICAL`/`PLANAR` mates,
     and BOMs).
  4. Multi-view shaded PNG rendering (`/shadedviews`) and bi-directional
     ISO-10303 STEP / Parasolid / STL / GLB exchange directly into GemCAD's
     neutral handoff pipeline (`calculix_gmsh_run_fea` for 3D FEA since native
     Onshape cloud FEA solve is UI-only, `blender_studio_render`, SOLIDWORKS,
     Siemens NX, PTC Creo, and KiCad/Allegro).
"""

from __future__ import annotations

import base64
from collections.abc import Callable, Mapping, Sequence
import concurrent.futures
import dataclasses
import importlib.util
import json
import os
import pathlib
import re
import sys
import tempfile
import time
from typing import Any
import urllib.parse

try:
  from absl import logging  # type: ignore[import-not-found]
except ImportError:
  import logging as std_logging  # pylint: disable=g-import-not-at-top

  logging = std_logging.getLogger("gemcad.onshape")  # type: ignore[assignment]

try:
  from _unused_pkg.third_party.host_sdk.sdk.py import types  # type: ignore[import-not-found]
except ImportError:
  types = None  # type: ignore[assignment]


def _load_onshape_sibling(module_name: str, *, reg_name: str = "") -> Any:
  """Loads a sibling module from this file's directory via spec_from_file_location."""
  sib_path = pathlib.Path(__file__).resolve().parent / f"{module_name}.py"
  if not sib_path.is_file():
    raise ImportError(f"Missing sibling module: {sib_path}")
  target_name = reg_name or module_name
  spec = importlib.util.spec_from_file_location(target_name, str(sib_path))
  if spec is None or spec.loader is None:
    raise ImportError(f"Could not create spec for {sib_path}")
  mod = importlib.util.module_from_spec(spec)
  prev_mod = sys.modules.get(target_name)
  sys.modules[target_name] = mod
  try:
    spec.loader.exec_module(mod)
  except BaseException:
    if prev_mod is None:
      sys.modules.pop(target_name, None)
    else:
      sys.modules[target_name] = prev_mod
    raise
  return mod


# pylint: disable=g-import-not-at-top
if __name__ == "_gemcad_dynamic_onshape_stateful_tools":
  _policy: Any = _load_onshape_sibling(
      "onshape_policy", reg_name="_gemcad_dynamic_onshape_policy"
  )
  _io: Any = _load_onshape_sibling(
      "onshape_io", reg_name="_gemcad_dynamic_onshape_io"
  )
  _oauth_store: Any = _load_onshape_sibling(
      "onshape_oauth_store", reg_name="_gemcad_dynamic_onshape_oauth_store"
  )
  _oauth: Any = _load_onshape_sibling(
      "onshape_oauth", reg_name="_gemcad_dynamic_onshape_oauth"
  )
  _rest_client: Any = _load_onshape_sibling(
      "onshape_rest_client", reg_name="_gemcad_dynamic_onshape_rest_client"
  )
  _feature_builders: Any = _load_onshape_sibling(
      "onshape_feature_builders",
      reg_name="_gemcad_dynamic_onshape_feature_builders",
  )
else:
  try:
    from tool_harness import onshape_feature_builders as _feature_builders
    from tool_harness import onshape_io as _io
    from tool_harness import onshape_oauth as _oauth
    from tool_harness import onshape_oauth_store as _oauth_store
    from tool_harness import onshape_policy as _policy
    from tool_harness import onshape_rest_client as _rest_client
  except ImportError:
    try:
      from tool_harness import onshape_feature_builders as _feature_builders  # type: ignore[no-redef]
      from tool_harness import onshape_io as _io  # type: ignore[no-redef]
      from tool_harness import onshape_oauth as _oauth  # type: ignore[no-redef]
      from tool_harness import onshape_oauth_store as _oauth_store  # type: ignore[no-redef]
      from tool_harness import onshape_policy as _policy  # type: ignore[no-redef]
      from tool_harness import onshape_rest_client as _rest_client  # type: ignore[no-redef]
    except ImportError:
      try:
        import onshape_feature_builders as _feature_builders  # type: ignore[no-redef]
        import onshape_io as _io  # type: ignore[no-redef]
        import onshape_oauth as _oauth  # type: ignore[no-redef]
        import onshape_oauth_store as _oauth_store  # type: ignore[no-redef]
        import onshape_policy as _policy  # type: ignore[no-redef]
        import onshape_rest_client as _rest_client  # type: ignore[no-redef]
      except ImportError:
        _policy = _load_onshape_sibling("onshape_policy")
        _io = _load_onshape_sibling("onshape_io")
        _oauth_store = _load_onshape_sibling("onshape_oauth_store")
        _oauth = _load_onshape_sibling("onshape_oauth")
        _rest_client = _load_onshape_sibling("onshape_rest_client")
        _feature_builders = _load_onshape_sibling("onshape_feature_builders")
# pylint: enable=g-import-not-at-top

# Re-export optional dependency modules and policy/auth/client/IO/builder
# symbols for backward compatibility with callers and test patches.
# pylint: disable=protected-access
corp_overlay = _policy.corp_overlay
secret_store = _policy.secret_store
connector_engine = _policy.connector_engine

PUBLIC_DEFAULT_BASE_URL = _policy.PUBLIC_DEFAULT_BASE_URL
_VALID_WVM_TYPES = _policy._VALID_WVM_TYPES
_normalize_wvm = _policy._normalize_wvm
PUBLIC_CREDENTIALS_REMEDIATION = _policy.PUBLIC_CREDENTIALS_REMEDIATION
_onshape_vault_next_action = _policy._onshape_vault_next_action
_resolve_plugin_data_dir = _policy._resolve_plugin_data_dir
_get_secret_store_value = _policy._get_secret_store_value
_delete_secret_store_value = _policy._delete_secret_store_value
_is_external_mode = _policy._is_external_mode
_load_corp_onshape = _policy._load_corp_onshape
get_default_base_url = _policy.get_default_base_url
get_credentials_remediation = _policy.get_credentials_remediation
_CORP_ONSHAPE_BOOT = _policy._CORP_ONSHAPE_BOOT
DEFAULT_BASE_URL = _policy.DEFAULT_BASE_URL
GDM_SCRAPYARD_FOLDER_ID = _policy.GDM_SCRAPYARD_FOLDER_ID
ENTERPRISE_ANNUAL_API_QUOTA_PER_SEAT = (
    _policy.ENTERPRISE_ANNUAL_API_QUOTA_PER_SEAT
)
ONSHAPE_LABS_MCP_URL = _policy.ONSHAPE_LABS_MCP_URL
ONSHAPE_OAUTH_AUTHORIZE_URL = _policy.ONSHAPE_OAUTH_AUTHORIZE_URL
ONSHAPE_OAUTH_TOKEN_URL = _policy.ONSHAPE_OAUTH_TOKEN_URL
ONSHAPE_OAUTH_DEFAULT_REDIRECT_URI = _policy.ONSHAPE_OAUTH_DEFAULT_REDIRECT_URI
ONSHAPE_OAUTH_DEFAULT_SCOPE = _policy.ONSHAPE_OAUTH_DEFAULT_SCOPE
ONSHAPE_OAUTH_PRE_EXPIRY_SKEW_S = _policy.ONSHAPE_OAUTH_PRE_EXPIRY_SKEW_S
ONSHAPE_OAUTH_STORAGE_VERSION = _policy.ONSHAPE_OAUTH_STORAGE_VERSION
_OAUTH_SECRET_HOST_RE = _policy._OAUTH_SECRET_HOST_RE
_ONSHAPE_OAUTH_PKCE_TTL_S = _policy._ONSHAPE_OAUTH_PKCE_TTL_S
_ONSHAPE_OAUTH_MAX_PENDING_STATES = _policy._ONSHAPE_OAUTH_MAX_PENDING_STATES
_ONSHAPE_OAUTH_LOCK = _policy._ONSHAPE_OAUTH_LOCK
_CITC_PREFIXES = _policy._CITC_PREFIXES
ONSHAPE_CREDENTIALS_MISSING_ERROR_CODE = (
    _policy.ONSHAPE_CREDENTIALS_MISSING_ERROR_CODE
)
ONSHAPE_OAUTH_APP_MISSING_ERROR_CODE = (
    _policy.ONSHAPE_OAUTH_APP_MISSING_ERROR_CODE
)
ONSHAPE_CREDENTIALS_REMEDIATION = _policy.ONSHAPE_CREDENTIALS_REMEDIATION
build_onshape_keyless_guidance = _policy.build_onshape_keyless_guidance
_CA_BUNDLE = _policy._CA_BUNDLE
GOOGLE_ENTERPRISE_HOSTS = _policy.GOOGLE_ENTERPRISE_HOSTS
_INVALID_TOKEN_PLACEHOLDERS = _policy._INVALID_TOKEN_PLACEHOLDERS
_URL_PATTERN = _policy._URL_PATTERN
_ALLOW_LOOPBACK_FOR_TESTING = _policy._ALLOW_LOOPBACK_FOR_TESTING
_LOOPBACK_ALLOWLIST = _policy._LOOPBACK_ALLOWLIST
_DNS_LABEL_RE = _policy._DNS_LABEL_RE
_ALLOWED_DOWNLOAD_REDIRECT_SUFFIXES = (
    _policy._ALLOWED_DOWNLOAD_REDIRECT_SUFFIXES
)
_BINARY_DOWNLOAD_PATH_RE = _policy._BINARY_DOWNLOAD_PATH_RE
_PERCENT_TRAVERSAL_RE = _policy._PERCENT_TRAVERSAL_RE
_URL_QUERY_RE = _policy._URL_QUERY_RE
_NoRedirectHandler = _policy._NoRedirectHandler
_is_loopback_host = _policy._is_loopback_host
_is_valid_dns_hostname = _policy._is_valid_dns_hostname
_is_allowed_onshape_hostname = _policy._is_allowed_onshape_hostname
_has_control_chars = _policy._has_control_chars
_is_safe_binary_download_path = _policy._is_safe_binary_download_path
_strip_url_query = _policy._strip_url_query
_redact_payload = _policy._redact_payload
_redact_bytes = _policy._redact_bytes
_scrub_error_text = _policy._scrub_error_text
_parse_and_validate_url_authority = _policy._parse_and_validate_url_authority
is_google_enterprise_host = _policy.is_google_enterprise_host
parse_onshape_url = _policy.parse_onshape_url
validate_api_tokens = _policy.validate_api_tokens
_load_yaml_config = _policy._load_yaml_config
_load_env_file = _policy._load_env_file
_load_json_creds = _policy._load_json_creds
_validate_non_citc_path = _policy._validate_non_citc_path
_normalize_oauth_host_key = _policy._normalize_oauth_host_key
_require_connector_engine = _policy._require_connector_engine
_check_onshape_host_policy = _policy._check_onshape_host_policy
_validate_and_pin_url = _policy._validate_and_pin_url
save_onshape_yaml_config = _policy.save_onshape_yaml_config
_extract_error_violation = _policy._extract_error_violation
parse_onshape_api_error_body = _policy.parse_onshape_api_error_body
_format_onshape_api_error = _policy._format_onshape_api_error
_attach_api_error_fields = _policy._attach_api_error_fields
OnshapeApiError = _policy.OnshapeApiError
_build_pinned_onshape_opener = _policy._build_pinned_onshape_opener
_open_pinned_http = _policy._open_pinned_http

resolve_onshape_oauth_path = _oauth_store.resolve_onshape_oauth_path
resolve_onshape_oauth_app_path = _oauth_store.resolve_onshape_oauth_app_path
load_onshape_oauth_app_config = _oauth_store.load_onshape_oauth_app_config
_resolve_oauth_endpoints = _oauth_store._resolve_oauth_endpoints
_prune_pending_pkce = _oauth_store._prune_pending_pkce
_oauth_secret_key = _oauth_store._oauth_secret_key
_resolve_oauth_secret_store = _oauth_store._resolve_oauth_secret_store
_load_oauth_token_from_secret_store = (
    _oauth_store._load_oauth_token_from_secret_store
)
_read_oauth_store = _oauth_store._read_oauth_store
_needs_oauth_store_v2_migration = _oauth_store._needs_oauth_store_v2_migration
_migrate_v1_oauth_store_locked = _oauth_store._migrate_v1_oauth_store_locked
_read_oauth_store_for_write = _oauth_store._read_oauth_store_for_write
_write_oauth_store_atomic = _oauth_store._write_oauth_store_atomic
_validate_oauth_bearer_token = _oauth_store._validate_oauth_bearer_token
is_oauth_token_expired = _oauth_store.is_oauth_token_expired
save_onshape_oauth_token = _oauth_store.save_onshape_oauth_token
load_onshape_oauth_token = _oauth_store.load_onshape_oauth_token
generate_pkce_pair = _oauth_store.generate_pkce_pair

build_onshape_oauth_authorize_url = _oauth.build_onshape_oauth_authorize_url
build_onshape_oauth2_guidance = _oauth.build_onshape_oauth2_guidance
discover_onshape_credentials = _oauth.discover_onshape_credentials
_post_oauth_token_form = _oauth._post_oauth_token_form
exchange_onshape_oauth_code = _oauth.exchange_onshape_oauth_code
refresh_onshape_oauth_token = _oauth.refresh_onshape_oauth_token

_ONSHAPE_DOCS_MAX_LIMIT = _rest_client._ONSHAPE_DOCS_MAX_LIMIT
_ONSHAPE_RAW_API_LIMIT_20_PATH_RE = (
    _rest_client._ONSHAPE_RAW_API_LIMIT_20_PATH_RE
)
_clamp_raw_api_limit_if_needed = _rest_client._clamp_raw_api_limit_if_needed
_TRANSLATION_POLL_BACKOFF_S = _rest_client._TRANSLATION_POLL_BACKOFF_S
_delete_element_403_remediation = _rest_client._delete_element_403_remediation
OnshapeRestClient = _rest_client.OnshapeRestClient
_poll_translation_with_backoff = _rest_client._poll_translation_with_backoff
_attach_oauth_status_fields = _rest_client._attach_oauth_status_fields

_ONSHAPE_IMPORT_ALLOWED_EXTENSIONS = _io._ONSHAPE_IMPORT_ALLOWED_EXTENSIONS
_ONSHAPE_IMPORT_MAX_BYTES = _io._ONSHAPE_IMPORT_MAX_BYTES
_ONSHAPE_VIEW_PREFIX_RE = _io._ONSHAPE_VIEW_PREFIX_RE
_ONSHAPE_EXPORT_ALLOWED_EXTENSIONS = _io._ONSHAPE_EXPORT_ALLOWED_EXTENSIONS
_ONSHAPE_DRAWING_PDF_EXTENSIONS = _io._ONSHAPE_DRAWING_PDF_EXTENSIONS
_SENSITIVE_HOME_RELDIRS = _io._SENSITIVE_HOME_RELDIRS
_PLUGIN_DATA_SECRET_SUBDIRS = _io._PLUGIN_DATA_SECRET_SUBDIRS
_SENSITIVE_SYSTEM_WRITE_DIRS = _io._SENSITIVE_SYSTEM_WRITE_DIRS
_norm_compare_path = _io._norm_compare_path
_is_path_within = _io._is_path_within
_blocked_sensitive_dirs = _io._blocked_sensitive_dirs
_check_not_in_sensitive_dir = _io._check_not_in_sensitive_dir
_validate_onshape_import_path = _io._validate_onshape_import_path
_preflight_onshape_import_file = _io._preflight_onshape_import_file
_read_file_bytes_nofollow = _io._read_file_bytes_nofollow
_validate_onshape_view_prefix = _io._validate_onshape_view_prefix
_validate_onshape_output_dir = _io._validate_onshape_output_dir
_reject_existing_non_regular_dest = _io._reject_existing_non_regular_dest
_validate_onshape_view_output_path = _io._validate_onshape_view_output_path
_validate_onshape_export_path = _io._validate_onshape_export_path
_safe_default_export_dest = _io._safe_default_export_dest
_write_file_bytes_nofollow = _io._write_file_bytes_nofollow

_VAR_REF_RE = _feature_builders._VAR_REF_RE
_QUOTED_STR_RE = _feature_builders._QUOTED_STR_RE
DEFAULT_PLANES = _feature_builders.DEFAULT_PLANES
_NEGATIVE_VAR_RE = _feature_builders._NEGATIVE_VAR_RE
_BARE_NUMBER_RE = _feature_builders._BARE_NUMBER_RE
_HEX_RGB_RE = _feature_builders._HEX_RGB_RE
_NON_BLIND_EXTRUDE_BOUNDS = _feature_builders._NON_BLIND_EXTRUDE_BOUNDS
_parse_rgb_color = _feature_builders._parse_rgb_color
_first_present = _feature_builders._first_present
_normalize_length_expr = _feature_builders._normalize_length_expr
_parse_strict_bool = _feature_builders._parse_strict_bool
_parse_strict_int = _feature_builders._parse_strict_int
_build_insert_instance_body = _feature_builders._build_insert_instance_body
_standard_view_matrices = _feature_builders._standard_view_matrices
create_transform_matrix = _feature_builders.create_transform_matrix
_orthogonalize_rot3x3 = _feature_builders._orthogonalize_rot3x3
invert_rigid_transform = _feature_builders.invert_rigid_transform
matmul_4x4 = _feature_builders.matmul_4x4
decompose_transform_m_to_mm = _feature_builders.decompose_transform_m_to_mm
classify_part_role = _feature_builders.classify_part_role
parse_material_dict = _feature_builders.parse_material_dict
_q_default_plane = _feature_builders._q_default_plane
_q_created_by = _feature_builders._q_created_by
_build_sketch_entity = _feature_builders._build_sketch_entity
_auto_rect_constraints = _feature_builders._auto_rect_constraints
_build_sketch_constraint = _feature_builders._build_sketch_constraint
_extract_variable_references = _feature_builders._extract_variable_references
_find_dependency_cycle = _feature_builders._find_dependency_cycle
_order_and_validate_variable_studio_payload = (
    _feature_builders._order_and_validate_variable_studio_payload
)
# pylint: enable=protected-access


def _resolve_function_call_timeout_seconds(default: int = 3600) -> int:
  """Resolves Antigravity function_call_timeout_seconds from env or default."""
  raw = os.environ.get("GEMCAD_FUNCTION_CALL_TIMEOUT_SECONDS", "").strip()
  if raw:
    try:
      val = int(float(raw))
      if val > 0:
        return val
    except ValueError:
      pass
  return default


@dataclasses.dataclass
class _FallbackCustomizationSpec:
  provider_name: str = ""
  tools: Sequence[Callable[..., Any]] = ()
  strict_argument_validation: bool = False
  function_call_timeout_seconds: int = _resolve_function_call_timeout_seconds()


class OnshapeStatefulSession:
  """Stateful per-conversation PTC Onshape Enterprise CAD session."""

  def __init__(
      self,
      *,
      scratch_dir: str = "",
      base_url: str = "",
      creds_path: str = "",
      access_key: str = "",
      secret_key: str = "",
      oauth_path: str = "",
      allow_public_onshape: bool = False,
  ) -> None:
    self.scratch_dir = os.path.abspath(
        scratch_dir or tempfile.mkdtemp(prefix="gemcad_onshape_")
    )
    os.makedirs(self.scratch_dir, exist_ok=True)
    self._explicit_base_url = base_url.strip()
    self._explicit_creds_path = creds_path.strip()
    self._explicit_access_key = access_key.strip()
    self._explicit_secret_key = secret_key.strip()
    self._explicit_oauth_path = oauth_path.strip()
    self.allow_public_onshape = bool(allow_public_onshape)

    self._client: OnshapeRestClient | None = None
    self._cred_info: dict[str, Any] = {}
    self.active_base_url: str = (
        self._explicit_base_url or get_default_base_url()
    )
    self.active_did: str = ""
    self.active_wvm: str = "w"
    self.active_wvmid: str = ""
    self.active_eid: str = ""
    self.active_element_type: str = ""
    self._last_partstudio_by_doc: dict[tuple[str, str], str] = {}
    self._closed = False

  def close(self) -> None:
    self._closed = True
    self._client = None

  def _ensure_client(
      self, *, allow_public_override: bool | None = None
  ) -> OnshapeRestClient:
    allow_pub = (
        self.allow_public_onshape
        if allow_public_override is None
        else bool(allow_public_override)
    )
    if self._client is not None and (
        allow_public_override is None
        or self._client.allow_public_onshape == allow_pub
    ):
      return self._client
    info = discover_onshape_credentials(
        creds_path=self._explicit_creds_path,
        access_key=self._explicit_access_key,
        secret_key=self._explicit_secret_key,
        base_url=self._explicit_base_url,
        oauth_path=self._explicit_oauth_path,
    )
    self._cred_info = info
    if not info["configured"]:
      detail = f" {info['error']}" if info.get("error") else ""
      remediation = get_credentials_remediation()
      raise OnshapeApiError(
          f"Onshape API credentials are not configured.{detail} {remediation}",
          error_code=ONSHAPE_CREDENTIALS_MISSING_ERROR_CODE,
          needs_setup=True,
          remediation=remediation,
      )
    if info.get("auth_mode") == "oauth2":
      self._client = OnshapeRestClient(
          auth_mode="oauth2",
          base_url=info["base_url"],
          allow_public_onshape=allow_pub,
          oauth_access_token=str(info.get("oauth_access_token") or ""),
          oauth_refresh_token=str(info.get("oauth_refresh_token") or ""),
          oauth_expires_at=float(info.get("oauth_expires_at") or 0.0),
          oauth_client_id=str(info.get("oauth_client_id") or ""),
          oauth_client_secret=str(info.get("oauth_client_secret") or ""),
          oauth_token_url=str(info.get("oauth_token_url") or ""),
          oauth_path=self._explicit_oauth_path,
      )
    else:
      self._client = OnshapeRestClient(
          access_key=info["access_key"],
          secret_key=info["secret_key"],
          base_url=info["base_url"],
          allow_public_onshape=allow_pub,
      )
    self.active_base_url = info["base_url"]
    return self._client

  def _resolve_target(
      self,
      *,
      url: str = "",
      did: str = "",
      wvm: str = "",
      wvmid: str = "",
      eid: str = "",
      require_eid: bool = True,
      require_workspace: bool = False,
  ) -> tuple[str, str, str, str, str]:
    """Resolves `(base_url, did, wvm, wvmid, eid)` from args or active state."""
    norm_wvm = _normalize_wvm(wvm)
    clean_did = did.strip()
    clean_wvmid = wvmid.strip()
    clean_eid = eid.strip()
    clean_url = url.strip()

    base = self.active_base_url
    parsed_url: dict[str, str] | None = None
    if clean_url:
      parsed_url = parse_onshape_url(clean_url)
      base = parsed_url["base_url"]
      _check_onshape_host_policy(
          base,
          allow_public_onshape=(
              self.allow_public_onshape
              or bool(getattr(self._client, "allow_public_onshape", False))
          ),
          require_base_only=True,
      )
      r_did = parsed_url["did"]
    else:
      r_did = clean_did or self.active_did

    switching_doc = bool(self.active_did and r_did and r_did != self.active_did)
    if parsed_url is not None and parsed_url["wvmid"]:
      r_wvm = parsed_url["wvm"]
      r_wvmid = parsed_url["wvmid"]
    else:
      active_wvm = "" if switching_doc else _normalize_wvm(self.active_wvm)
      active_wvmid = "" if switching_doc else self.active_wvmid
      same_wvmid = not clean_wvmid or clean_wvmid == active_wvmid
      same_wvm = not norm_wvm or norm_wvm == active_wvm
      r_wvm = norm_wvm or (active_wvm if same_wvmid else "") or "w"
      r_wvmid = clean_wvmid or (active_wvmid if same_wvm else "")

    fallback_eid = "" if switching_doc else self.active_eid
    r_eid = (
        (parsed_url["eid"] if parsed_url is not None else "")
        or clean_eid
        or fallback_eid
    )

    if not r_did or not r_wvmid:
      raise ValueError(
          "Missing Onshape document context (`url` or `did` + `wvmid`). Call "
          "onshape_create_or_open_document() or pass a full Onshape URL."
      )
    if require_eid and not r_eid:
      raise ValueError(
          "Missing Onshape element/tab ID (`eid`). "
          "Pass a full tab URL or `eid`."
      )
    if require_workspace and r_wvm != "w":
      raise ValueError(
          f"Write operations require a Workspace ('w'), got {r_wvm!r}. "
          "Open a writable workspace URL or branch a DEV workspace first."
      )
    if parsed_url is not None:
      prev_active_eid = self.active_eid
      self.active_base_url = base
      self.active_did = r_did
      self.active_wvm = r_wvm
      if r_wvmid:
        self.active_wvmid = r_wvmid
      if r_eid:
        self.active_eid = r_eid
      elif switching_doc:
        self.active_eid = ""
      if switching_doc or self.active_eid != prev_active_eid:
        self.active_element_type = ""
    return base, r_did, r_wvm, r_wvmid, r_eid

  def _quota_meta(self) -> dict[str, Any]:
    calls = self._client.api_call_count if self._client is not None else 0
    return {
        "api_calls_this_session": calls,
        "enterprise_annual_quota_per_seat": ENTERPRISE_ANNUAL_API_QUOTA_PER_SEAT,
        "quota_warning": (
            calls >= 200
            and "High API call volume this session; prefer STEP-first local "
            "iteration to preserve the 10k/yr/seat Enterprise quota."
        )
        or "",
    }

  # -------------------------------------------------------------------------
  # 14 Stateful MCP Tools
  # -------------------------------------------------------------------------

  def onshape_session_info(self) -> dict[str, Any]:
    """Returns active Onshape Enterprise session context, creds & API call count."""
    info = discover_onshape_credentials(
        creds_path=self._explicit_creds_path,
        access_key=self._explicit_access_key,
        secret_key=self._explicit_secret_key,
        base_url=self._explicit_base_url,
        oauth_path=self._explicit_oauth_path,
    )
    self._cred_info = info
    active_url = ""
    if self.active_did and self.active_wvmid:
      active_url = (
          f"{self.active_base_url}/documents/{self.active_did}/"
          f"{self.active_wvm}/{self.active_wvmid}"
      )
      if self.active_eid:
        active_url += f"/e/{self.active_eid}"
    configured = bool(info["configured"])
    out: dict[str, Any] = {
        "status": "ok" if configured else "needs_credentials",
        "configured": configured,
        "credentials_configured": configured,
        "ready_for_api_calls": configured,
        "needs_setup": not configured,
        "credential_source": info["source"],
        "oauth_featurescript_mcp_configured": info["oauth_mcp_configured"],
        "base_url": self.active_base_url or info["base_url"],
        "active_document": {
            "did": self.active_did,
            "wvm": self.active_wvm,
            "wvmid": self.active_wvmid,
            "eid": self.active_eid,
            "element_type": self.active_element_type,
            "ui_url": active_url,
        },
        "scratch_dir": self.scratch_dir,
        **self._quota_meta(),
    }
    if not _is_external_mode():
      out["is_google_enterprise"] = is_google_enterprise_host(
          urllib.parse.urlparse(
              self.active_base_url or info["base_url"]
          ).hostname
          or ""
      )
    _attach_oauth_status_fields(out, info, client=self._client)
    if not configured:
      out["error_code"] = ONSHAPE_CREDENTIALS_MISSING_ERROR_CODE
      out["error"] = (
          info.get("error") or "Onshape API credentials are not configured."
      )
      out["remediation"] = get_credentials_remediation()
      out.update(
          build_onshape_keyless_guidance(bool(info["oauth_mcp_configured"]))
      )
    return out

  def onshape_entitlement_audit(
      self,
      probe_live: bool = True,
      allow_public_onshape: bool = False,
      action: str = "audit",
      base_url: str = "",
      state: str = "",
      scope: str = "",
  ) -> dict[str, Any]:
    """Audits Onshape Enterprise auth/seat tier OR runs OAuth2 PKCE actions.

    Args:
      probe_live: If True (in `action='audit'`), queries
        `/api/v6/users/sessioninfo` to verify live HMAC or OAuth2 Bearer
        authentication and check whether the seat is Full or Light.
      allow_public_onshape: Must stay False for Google business data.
      action: One of `'audit'` (default), `'oauth_start'` (generate PKCE S256
        authorize URL + server-generated CSRF state), `'oauth_exchange_code'`
        (exchange the out-of-band OAuth code stored via `gemcad_manage_secrets`
        key `'onshape.oauth_code'` or `GEMCAD_ONSHAPE_OAUTH_CODE` using the
        locally persisted PKCE verifier for `state`), `'oauth_refresh'` (refresh
        & persist rotated OAuth2 tokens), or `'oauth_status'` (inspect OAuth2
        status).
      base_url: Optional target Onshape Enterprise base URL override.
      state: Server-generated OAuth2 CSRF state returned by
        `action='oauth_start'` (required for `action='oauth_exchange_code'`;
        rejected on `action='oauth_start'`).
      scope: Optional space-delimited OAuth2 scopes (for
        `action='oauth_start'`).

    Returns:
      Structured entitlement/compliance report or OAuth2 action result.
    """
    act = (action or "audit").strip().lower()
    eff_base = (base_url or self._explicit_base_url).strip()

    if act == "oauth_start":
      if str(state or "").strip():
        raise ValueError(
            "Caller-supplied OAuth2 `state` override is not permitted for"
            " `action='oauth_start'`; CSRF state is generated strictly on the"
            " server."
        )
      target_base = (
          eff_base or self.active_base_url or get_default_base_url()
      ).rstrip("/")
      try:
        auth_info = build_onshape_oauth_authorize_url(
            base_url=target_base,
            scope=scope,
            oauth_path=self._explicit_oauth_path,
            allow_public_onshape=allow_public_onshape,
            persist_state=True,
        )
      except ValueError as err:
        missing_payload: dict[str, Any] = {
            "status": "needs_credentials",
            "action": "oauth_start",
            "configured": False,
            "credentials_configured": False,
            "ready_for_api_calls": False,
            "needs_setup": True,
            "base_url": target_base,
            "error_code": ONSHAPE_OAUTH_APP_MISSING_ERROR_CODE,
            "error": str(err),
            "remediation": get_credentials_remediation(),
        }
        missing_payload.update(
            build_onshape_oauth2_guidance(
                base_url=target_base,
                oauth_path=self._explicit_oauth_path,
                allow_public_onshape=allow_public_onshape,
            )
        )
        return missing_payload
      return {
          "status": "ok",
          "action": "oauth_start",
          **auth_info,
          "next_step": (
              "Open `oauth_authorize_url` in your browser and authorize"
              " Onshape. Then call `gemcad_manage_secrets` for key"
              " `'onshape.oauth_code'` so the user enters the callback code"
              " locally (or set `GEMCAD_ONSHAPE_OAUTH_CODE` in CLI"
              " environments) without pasting it in chat, and call"
              " onshape_entitlement_audit(action='oauth_exchange_code',"
              " state='<state>')."
          ),
          "next_action": {
              "tool": "gemcad_manage_secrets",
              "arguments": {
                  "title": "Onshape OAuth Authorization Code",
                  "keys": [{
                      "key": "onshape.oauth_code",
                      "label": "Onshape OAuth Authorization Code",
                      "hint": (
                          "Single-use callback code from the Onshape redirect"
                          " URL; automatically purged after exchange."
                      ),
                  }],
              },
          },
          **self._quota_meta(),
      }

    if act == "oauth_exchange_code":
      env_oauth_code = os.environ.get("GEMCAD_ONSHAPE_OAUTH_CODE", "").strip()
      stored_oauth_code = (
          ""
          if env_oauth_code
          else _get_secret_store_value("onshape.oauth_code")
      )
      resolved_code = env_oauth_code or stored_oauth_code
      if not resolved_code:
        return {
            "ok": False,
            "status": "error",
            "action": "oauth_exchange_code",
            "error_code": "missing_oauth_code",
            "error": (
                "No Onshape OAuth2 authorization code found in local secret"
                " storage (`onshape.oauth_code`) or"
                " `GEMCAD_ONSHAPE_OAUTH_CODE`. Open the inline vault card via"
                " `gemcad_manage_secrets` so the user enters the callback code"
                " locally (never paste OAuth codes in chat), then retry"
                " `onshape_entitlement_audit(action='oauth_exchange_code',"
                " state=...)`."
            ),
            "next_action": {
                "tool": "gemcad_manage_secrets",
                "arguments": {
                    "title": "Onshape OAuth Authorization Code",
                    "keys": [{
                        "key": "onshape.oauth_code",
                        "label": "Onshape OAuth Authorization Code",
                        "hint": (
                            "Single-use callback code from the Onshape"
                            " redirect URL; purged immediately after exchange."
                        ),
                    }],
                },
            },
            **self._quota_meta(),
        }
      try:
        exchanged = exchange_onshape_oauth_code(
            code=resolved_code,
            state=state,
            base_url=eff_base,
            oauth_path=self._explicit_oauth_path,
            allow_public_onshape=allow_public_onshape,
        )
      finally:
        if stored_oauth_code:
          _delete_secret_store_value("onshape.oauth_code")
      self._client = None
      self.active_base_url = exchanged["base_url"]
      return {
          **exchanged,
          "action": "oauth_exchange_code",
          **self._quota_meta(),
      }

    if act == "oauth_refresh":
      target_base = (
          eff_base or self.active_base_url or get_default_base_url()
      ).rstrip("/")
      refreshed = refresh_onshape_oauth_token(
          base_url=target_base,
          oauth_path=self._explicit_oauth_path,
          allow_public_onshape=allow_public_onshape,
      )
      self._client = None
      self.active_base_url = refreshed["base_url"]
      return {
          "status": "ok",
          "action": "oauth_refresh",
          "configured": True,
          "credentials_configured": True,
          "ready_for_api_calls": True,
          "needs_setup": False,
          "credential_source": "oauth2",
          "auth_mode": "oauth2",
          "oauth_configured": True,
          "oauth_expires_in_s": refreshed["expires_in_s"],
          "has_refresh_token": bool(refreshed.get("refresh_token")),
          "rotated": bool(refreshed.get("rotated")),
          "base_url": refreshed["base_url"],
          "host_key": refreshed["host_key"],
          "scope": refreshed.get("scope", ""),
          "oauth_path": refreshed["oauth_path"],
          **self._quota_meta(),
      }

    if act not in ("audit", "oauth_status"):
      raise ValueError(
          f"Unknown onshape_entitlement_audit action {action!r}. Choose: "
          "audit, oauth_start, oauth_exchange_code, oauth_refresh, "
          "oauth_status."
      )
    if base_url.strip():
      _check_onshape_host_policy(
          base_url.strip(),
          allow_public_onshape=allow_public_onshape,
          require_base_only=True,
      )

    info = discover_onshape_credentials(
        creds_path=self._explicit_creds_path,
        access_key=self._explicit_access_key,
        secret_key=self._explicit_secret_key,
        base_url=eff_base,
        oauth_path=self._explicit_oauth_path,
    )
    configured = bool(info["configured"])
    host = urllib.parse.urlparse(info["base_url"]).hostname or ""
    external_mode = _is_external_mode()
    report: dict[str, Any] = {
        "status": "ok" if configured else "needs_credentials",
        "configured": configured,
        "credentials_configured": configured,
        "ready_for_api_calls": configured,
        "needs_setup": not configured,
        "credential_source": info["source"],
        "base_url": info["base_url"],
        "oauth_featurescript_mcp_url": ONSHAPE_LABS_MCP_URL,
        "oauth_featurescript_mcp_configured": info["oauth_mcp_configured"],
        "caveats": [
            (
                "Enterprise Full seats include 10,000 API calls/year"
                " ($0.06/call overage); prefer consolidated reads and"
                " STEP-first iteration."
            ),
            (
                "Onshape cloud FEA solve is UI-only (no REST endpoint); export "
                "STEP via onshape_export_cad_and_handoff and solve in "
                "calculix_gmsh_run_fea."
            ),
        ],
    }
    if not external_mode:
      corp_mod = _load_corp_onshape()
      report["is_google_enterprise_host"] = is_google_enterprise_host(host)
      report["vsa_bug"] = str(getattr(corp_mod, "VSA_BUG", "b/542630733"))
      report["internal_hub"] = str(
          getattr(corp_mod, "INTERNAL_HUB_URL", "docs.local")
      )
      report["license_request"] = str(
          getattr(corp_mod, "LICENSE_REQUEST_URL", "docs.local")
      )
      report["known_google_enterprises"] = sorted(
          getattr(corp_mod, "GOOGLE_ENTERPRISE_HOSTS", GOOGLE_ENTERPRISE_HOSTS)
      )
    if act == "oauth_status":
      report["action"] = "oauth_status"
    _attach_oauth_status_fields(report, info, client=self._client)
    if not configured:
      report["error_code"] = ONSHAPE_CREDENTIALS_MISSING_ERROR_CODE
      report["error"] = (
          info.get("error") or "Onshape API credentials are not configured."
      )
      report["remediation"] = get_credentials_remediation()
      report["next_action"] = _onshape_vault_next_action()
      report.update(
          build_onshape_keyless_guidance(bool(info["oauth_mcp_configured"]))
      )
      report.update(self._quota_meta())
      return report

    if act == "oauth_status":
      report.update(self._quota_meta())
      return report

    if probe_live:
      try:
        client = self._ensure_client(allow_public_override=allow_public_onshape)
        session_info = client.request("GET", "/api/v6/users/sessioninfo")
        is_light = bool(session_info.get("isLight", False))
        report["live_auth_ok"] = True
        report["ready_for_api_calls"] = True
        report["needs_setup"] = False
        if (
            client.auth_mode == "oauth2"
            and client.oauth_expires_in_s is not None
        ):
          report["oauth_expires_in_s"] = client.oauth_expires_in_s
        report["user"] = {
            "id": session_info.get("id", ""),
            "name": session_info.get("name", ""),
            "email": session_info.get("email", ""),
            "company_id": session_info.get("companyId", ""),
            "is_light_user": is_light,
            "seat_tier": "Light (read-only)" if is_light else "Full (edit)",
        }
        if is_light:
          report["warning"] = (
              "Account has a Light (read-only) Onshape license ($350/yr): "
              "inspection and STEP export work, but creating/editing CAD "
              "requires a Full Enterprise seat ($3,500/yr)."
          )
      except OnshapeApiError as err:
        report["status"] = "error"
        report["live_auth_ok"] = False
        report["ready_for_api_calls"] = False
        report["error"] = str(err)
        _attach_api_error_fields(report, err)
        if err.needs_setup or err.status_code in (401, 403):
          report["needs_setup"] = True
          report["remediation"] = (
              err.remediation or get_credentials_remediation()
          )
    report.update(self._quota_meta())
    return report

  def onshape_list_documents_and_elements(
      self,
      url: str = "",
      did: str = "",
      wvm: str = "w",
      wvmid: str = "",
      query: str = "",
      folder_id: str = "",
      limit: int = 20,
      offset: int = 0,
  ) -> dict[str, Any]:
    """Lists tabs/workspaces in a document OR searches documents/folders.

    Args:
      url: Optional Onshape document URL to list elements and workspaces for.
      did: Optional 24-char document ID (alternative to `url`).
      wvm: Workspace ('w'), Version ('v'), or Microversion ('m').
      wvmid: Workspace/version/microversion ID (auto-resolved if omitted).
      query: Optional document search string when listing documents.
      folder_id: Optional folder node ID (e.g. GDM Scrapyard
        `'03d08dd35f8667fd3e5e61fe'`) to list documents inside a folder.
      limit: Maximum number of documents returned in list mode, clamped to 1..20
        (max 20 Onshape API limit).
      offset: Zero-based pagination offset for list mode (pass `next_offset`
        from a previous response to fetch the next page).

    Returns:
      Dictionary of document elements/workspaces or folder/search listings.
    """
    client = self._ensure_client()
    if url.strip() or did.strip():
      base = self.active_base_url
      r_did = did.strip()
      r_wvm = (wvm or "w").lower()
      r_wvmid = wvmid.strip()
      if url.strip():
        parsed = parse_onshape_url(url)
        base, r_did, r_wvm, r_wvmid = (
            parsed["base_url"],
            parsed["did"],
            parsed["wvm"],
            parsed["wvmid"],
        )
        _check_onshape_host_policy(
            base,
            allow_public_onshape=(
                self.allow_public_onshape
                or bool(getattr(self._client, "allow_public_onshape", False))
            ),
            require_base_only=True,
        )
      workspaces = client.request(
          "GET",
          f"/api/v6/documents/d/{r_did}/workspaces",
          base_url_override=base,
      )
      if not r_wvmid and isinstance(workspaces, list) and workspaces:
        r_wvmid = str(workspaces[0].get("id") or "")
      elements = client.request(
          "GET",
          f"/api/v6/documents/d/{r_did}/{r_wvm}/{r_wvmid}/elements",
          base_url_override=base,
      )
      elem_summaries = [
          {
              "id": e.get("id", ""),
              "name": e.get("name", ""),
              "element_type": e.get("elementType", e.get("type", "")),
              "data_type": e.get("dataType", ""),
              "ui_url": f"{base}/documents/{r_did}/{r_wvm}/{r_wvmid}/e/{e.get('id', '')}",
          }
          for e in (elements if isinstance(elements, list) else [])
      ]
      return {
          "status": "ok",
          "mode": "document_elements",
          "base_url": base,
          "did": r_did,
          "wvm": r_wvm,
          "wvmid": r_wvmid,
          "workspaces": [
              {"id": w.get("id", ""), "name": w.get("name", "")}
              for w in (workspaces if isinstance(workspaces, list) else [])
          ],
          "elements": elem_summaries,
          **self._quota_meta(),
      }

    raw_limit = int(limit)
    clamped_limit = max(1, min(raw_limit, _ONSHAPE_DOCS_MAX_LIMIT))
    eff_offset = max(0, int(offset))
    clean_folder_id = folder_id.strip()
    clean_query = query.strip()

    if clean_folder_id:
      endpoint = f"/api/v6/globaltreenodes/folder/{clean_folder_id}"
      params: dict[str, Any] = {"limit": clamped_limit}
    else:
      endpoint = "/api/v6/documents"
      params = {
          "limit": clamped_limit,
          "sortColumn": "modifiedAt",
          "sortOrder": "desc",
      }
      if clean_query:
        params["q"] = clean_query
    if eff_offset > 0:
      params["offset"] = eff_offset

    res = client.request("GET", endpoint, query_params=params)
    items = res.get("items", []) if isinstance(res, dict) else []

    docs = []
    for item in items:
      if not isinstance(item, Mapping):
        continue
      doc_id = str(item.get("id") or "")
      def_ws = (item.get("defaultWorkspace") or {}).get("id", "")
      docs.append({
          "did": doc_id,
          "name": item.get("name", ""),
          "default_workspace_id": def_ws,
          "resource_type": item.get("resourceType", "document"),
          "trash": bool(item.get("trash", False)),
          "ui_url": (
              f"{client.base_url}/documents/{doc_id}/w/{def_ws}"
              if doc_id and def_ws
              else ""
          ),
      })

    next_offset: int | None = None
    if isinstance(res, dict) and res.get("next"):
      next_qs = urllib.parse.parse_qs(
          urllib.parse.urlsplit(str(res["next"])).query
      )
      next_off_vals = next_qs.get("offset")
      if next_off_vals and next_off_vals[0].isdigit():
        next_offset = int(next_off_vals[0])
      else:
        next_offset = eff_offset + len(items)
    elif (
        isinstance(res, dict)
        and "next" not in res
        and len(items) >= clamped_limit
    ):
      next_offset = eff_offset + len(items)

    out: dict[str, Any] = {
        "status": "ok",
        "mode": "folder_listing" if clean_folder_id else "document_search",
        "count": len(docs),
        "limit": clamped_limit,
        "offset": eff_offset,
        "next_offset": next_offset,
        "documents": docs,
        **self._quota_meta(),
    }
    if raw_limit != clamped_limit:
      out["clamped_from"] = raw_limit
    return out

  def onshape_create_or_open_document(
      self,
      action: str = "open",
      url: str = "",
      name: str = "",
      folder_id: str = "",
      element_type: str = "",
      branch_name: str = "DEV",
      did: str = "",
      wvmid: str = "",
      element_name: str = "",
      wvm: str = "",
  ) -> dict[str, Any]:
    """Opens an Onshape URL, creates a document/tab, or branches a DEV workspace.

    Args:
      action: One of `'open'`, `'create_document'`, `'create_element'`, or
        `'branch_workspace'`.
      url: Full Onshape URL when `action='open'` (or target document context).
      name: Name for the new document or tab (`element_type`).
      folder_id: Optional destination folder ID for `create_document` (defaults
        to GDM Scrapyard when on `cad.onshape.com` and omitted).
      element_type: Tab kind for `create_element`: `'partstudio'`, `'assembly'`,
        `'variablestudio'`, or `'featurestudio'`.
      branch_name: Workspace name for `branch_workspace` (default `'DEV'`).
      did: Optional document ID override.
      wvmid: Optional workspace, version, or microversion ID override.
      element_name: Optional alias for `name` when creating a tab or document
        (used when `name` is omitted).
      wvm: Optional version context: `'w'` (Workspace), `'v'` (Version), or
        `'m'` (Microversion). Defaults to `'w'` or active session context when
        omitted.

    Returns:
      Active document/workspace/element identifiers and clickable `ui_url`.
    """
    act = (action or "open").strip().lower()
    norm_wvm = _normalize_wvm(wvm)
    if act in ("create_element", "branch_workspace") and norm_wvm in ("v", "m"):
      raise ValueError(
          f"Write operations require a Workspace ('w'), got {norm_wvm!r}. "
          "Open a writable workspace URL or branch a DEV workspace first."
      )
    eff_name = (name or "").strip() or (element_name or "").strip()
    client = self._ensure_client()

    if act == "open":
      prev_did = self.active_did
      prev_wvm = self.active_wvm
      prev_wvmid = self.active_wvmid
      base, r_did, r_wvm, r_wvmid, r_eid = self._resolve_target(
          url=url, did=did, wvm=norm_wvm, wvmid=wvmid, require_eid=False
      )
      url_has_eid = bool(
          (url or "").strip() and parse_onshape_url(url).get("eid")
      )
      elements = client.request(
          "GET",
          f"/api/v6/documents/d/{r_did}/{r_wvm}/{r_wvmid}/elements",
          base_url_override=base,
      )
      elem_list = elements if isinstance(elements, list) else []
      self.active_base_url = base
      self.active_did = r_did
      self.active_wvm = r_wvm
      self.active_wvmid = r_wvmid
      elem_ids = {str(el.get("id") or "") for el in elem_list}
      context_changed = (
          r_did != prev_did or r_wvm != prev_wvm or r_wvmid != prev_wvmid
      )
      if not url_has_eid and (
          not r_eid or context_changed or r_eid not in elem_ids
      ):
        r_eid = str(elem_list[0].get("id") or "") if elem_list else ""
        self.active_eid = r_eid
      matched_type = ""
      for el in elem_list:
        if str(el.get("id") or "") == r_eid:
          matched_type = str(el.get("elementType") or el.get("type") or "")
          break
      self.active_element_type = matched_type
      return {
          "status": "ok",
          "action": "open",
          "base_url": base,
          "did": r_did,
          "wvm": r_wvm,
          "wvmid": r_wvmid,
          "eid": r_eid,
          "element_type": matched_type,
          "elements_count": len(elem_list),
          "ui_url": f"{base}/documents/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}",
          **self._quota_meta(),
      }

    if act == "create_document":
      doc_name = eff_name or f"GemCAD_Design_{int(time.time())}"
      body: dict[str, Any] = {"name": doc_name}
      eff_folder = folder_id.strip()
      if (
          not eff_folder
          and not _is_external_mode()
          and GDM_SCRAPYARD_FOLDER_ID
          and "cad.onshape.com" in client.base_url.lower()
      ):
        eff_folder = GDM_SCRAPYARD_FOLDER_ID
      if eff_folder:
        body["parentId"] = eff_folder
      created = client.request("POST", "/api/v6/documents", body=body)
      r_did = str(created.get("id") or "")
      r_wid = str((created.get("defaultWorkspace") or {}).get("id") or "")
      elements = client.request(
          "GET", f"/api/v6/documents/d/{r_did}/w/{r_wid}/elements"
      )
      r_eid = ""
      if isinstance(elements, list) and elements:
        r_eid = str(elements[0].get("id") or "")
      self.active_base_url = client.base_url
      self.active_did = r_did
      self.active_wvm = "w"
      self.active_wvmid = r_wid
      self.active_eid = r_eid
      self.active_element_type = "PARTSTUDIO"
      return {
          "status": "ok",
          "action": "create_document",
          "base_url": client.base_url,
          "did": r_did,
          "wvm": "w",
          "wvmid": r_wid,
          "eid": r_eid,
          "folder_id": eff_folder,
          "ui_url": f"{client.base_url}/documents/{r_did}/w/{r_wid}/e/{r_eid}",
          **self._quota_meta(),
      }

    if act == "create_element":
      base, r_did, _, r_wid, _ = self._resolve_target(
          url=url,
          did=did,
          wvm=norm_wvm,
          wvmid=wvmid,
          require_eid=False,
          require_workspace=True,
      )
      raw_kind = (element_type or "partstudio").strip().lower()
      kind = raw_kind.replace("_", "").replace("-", "").replace(" ", "")
      tab_name = eff_name or f"GemCAD_{kind}"
      endpoint_map = {
          "partstudio": f"/api/v6/partstudios/d/{r_did}/w/{r_wid}",
          "assembly": f"/api/v6/assemblies/d/{r_did}/w/{r_wid}",
          "variablestudio": f"/api/v6/variables/d/{r_did}/w/{r_wid}/variablestudio",
          "featurestudio": f"/api/v6/featurestudios/d/{r_did}/w/{r_wid}",
      }
      if kind not in endpoint_map:
        raise ValueError(
            f"Unsupported element_type {element_type!r}. Choose one of: "
            f"{sorted(endpoint_map.keys())}"
        )
      created_el = client.request(
          "POST",
          endpoint_map[kind],
          body={"name": tab_name},
          base_url_override=base,
      )
      new_eid = str(created_el.get("id") or "")
      self.active_base_url = base
      self.active_did = r_did
      self.active_wvm = "w"
      self.active_wvmid = r_wid
      self.active_eid = new_eid
      self.active_element_type = kind.upper()
      return {
          "status": "ok",
          "action": "create_element",
          "element_type": kind,
          "name": tab_name,
          "did": r_did,
          "wvm": "w",
          "wvmid": r_wid,
          "eid": new_eid,
          "ui_url": f"{base}/documents/{r_did}/w/{r_wid}/e/{new_eid}",
          **self._quota_meta(),
      }

    if act == "branch_workspace":
      prev_did = self.active_did
      prev_eid = self.active_eid
      base, r_did, _, r_wid, _ = self._resolve_target(
          url=url,
          did=did,
          wvm=norm_wvm,
          wvmid=wvmid,
          require_eid=False,
          require_workspace=True,
      )
      url_has_eid = bool(
          (url or "").strip() and parse_onshape_url(url).get("eid")
      )
      ws = client.request(
          "POST",
          f"/api/v6/documents/d/{r_did}/workspaces",
          body={"name": branch_name.strip() or "DEV", "workspaceId": r_wid},
          base_url_override=base,
      )
      new_wid = str(ws.get("id") or "")
      self.active_base_url = base
      self.active_did = r_did
      self.active_wvm = "w"
      self.active_wvmid = new_wid
      if r_did != prev_did and not url_has_eid:
        self.active_eid = ""
      if r_did != prev_did or self.active_eid != prev_eid:
        self.active_element_type = ""
      return {
          "status": "ok",
          "action": "branch_workspace",
          "did": r_did,
          "wvm": "w",
          "wvmid": new_wid,
          "branch_name": ws.get("name", branch_name),
          "ui_url": f"{base}/documents/{r_did}/w/{new_wid}",
          **self._quota_meta(),
      }

    raise ValueError(
        f"Unknown action {act!r}. Choose: open, create_document, "
        "create_element, branch_workspace."
    )

  def onshape_manage_variables(
      self,
      action: str = "get",
      variables_json: str = "[]",
      url: str = "",
      did: str = "",
      wvm: str = "",
      wvmid: str = "",
      eid: str = "",
      merge: bool = True,
      auto_insert: bool = False,
      target_eid: str = "",
      variable_studio_eid: str = "",
  ) -> dict[str, Any]:
    """Reads, merges/sets, or links Variable Studio variables in Onshape.

    `action='get'` works on both Variable Studios and Part Studios.
    `action='set'` calls Onshape's `POST /api/v6/variables/.../variables`
    endpoint, which ONLY supports Variable Studio elements
    (`elementType == 'VARIABLESTUDIO'`, not Part Studio tabs). When `merge=True`
    (default), existing variables in the Variable Studio are fetched first and
    preserved so adding or editing one variable never wipes the rest of the
    table. Pass `merge=False` to explicitly replace all variables.
    `action='link_studio'` either links a Variable Studio into a specific target
    Part Studio / Assembly (`target_eid`) via `/variablestudioreferences` or
    enables document-wide automatic insertion via `/variablestudioscope`.

    Args:
      action: `'get'`, `'set'`, or `'link_studio'`.
      variables_json: JSON array of variable specs when `action='set'`, e.g.
        `[{"name": "wall_t", "type": "LENGTH", "expression": "3 mm",
        "description": "Housing wall thickness"}]`.
      url: Optional Onshape tab URL.
      did: Optional document ID.
      wvm: Optional `'w'`|`'v'`|`'m'`.
      wvmid: Optional workspace/version ID.
      eid: Optional Variable Studio element ID (for `'set'`, `'get'`, and
        `'link_studio'`) or Part Studio element ID (for `'get'`).
      merge: When True (default), merges incoming variables/references with
        existing entries instead of overwriting them.
      auto_insert: When True, sets `isAutomaticallyInserted=True` on the
        Variable Studio scope so every Part Studio & Assembly in the document
        can reference its `#variables` automatically.
      target_eid: Optional target Part Studio or Assembly element ID when
        `action='link_studio'` links a Variable Studio to one specific tab.
      variable_studio_eid: Optional explicit Variable Studio element ID for
        `action='link_studio'` (defaults to resolved `eid`).

    Returns:
      Variable table entries, update summary, or studio linking confirmation.
    """
    client = self._ensure_client()
    act = (action or "get").strip().lower()
    vs_eid_arg = variable_studio_eid.strip()
    tgt_eid_arg = target_eid.strip()
    need_eid = act != "link_studio" or not vs_eid_arg
    base, r_did, r_wvm, r_wvmid, r_eid = self._resolve_target(
        url=url,
        did=did,
        wvm=wvm,
        wvmid=wvmid,
        eid=eid,
        require_eid=need_eid,
        require_workspace=(act in ("set", "link_studio")),
    )
    if act == "get":
      res = client.request(
          "GET",
          f"/api/v6/variables/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/variables",
          query_params={"includeValuesAndDescription": "true"},
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": "get",
          "did": r_did,
          "wvmid": r_wvmid,
          "eid": r_eid,
          "variable_tables": res,
          **self._quota_meta(),
      }
    if act == "set":
      raw_vars = json.loads(variables_json) if variables_json.strip() else []
      if not isinstance(raw_vars, list) or not raw_vars:
        raise ValueError("variables_json must be a non-empty JSON list.")
      normalized: list[dict[str, Any]] = []
      for var in raw_vars:
        item = dict(var)
        if "expression" not in item and "value" in item:
          item["expression"] = item.pop("value")
        item.setdefault("type", "LENGTH")
        normalized.append(item)

      existing_by_name: dict[str, dict[str, Any]] = {}
      existing_order: list[str] = []
      referenced_studio_var_names: set[str] = set()
      existing_get_failed = False
      if merge:
        try:
          existing_tables = client.request(
              "GET",
              f"/api/v6/variables/d/{r_did}/w/{r_wvmid}/e/{r_eid}/variables",
              query_params={"includeValuesAndDescription": "true"},
              base_url_override=base,
          )
          if isinstance(existing_tables, list):
            for tbl in existing_tables:
              if not isinstance(tbl, Mapping):
                continue
              if tbl.get("variableStudioReference"):
                for ref_var in tbl.get("variables") or ():
                  if isinstance(ref_var, Mapping) and ref_var.get("name"):
                    referenced_studio_var_names.add(str(ref_var["name"]))
                continue
              for ev in tbl.get("variables") or ():
                if not isinstance(ev, Mapping) or not ev.get("name"):
                  continue
                ename = str(ev["name"])
                entry: dict[str, Any] = {
                    "name": ename,
                    "type": str(ev.get("type") or "LENGTH"),
                    "expression": str(ev.get("expression") or ""),
                }
                if ev.get("description"):
                  entry["description"] = str(ev["description"])
                if ename not in existing_by_name:
                  existing_order.append(ename)
                existing_by_name[ename] = entry
        except OnshapeApiError:
          # Fall through to POST so Onshape's canonical 404 Variable Studio
          # remediation message is raised if `r_eid` is a Part Studio.
          existing_by_name = {}
          existing_order = []
          referenced_studio_var_names = set()
          existing_get_failed = True

      updated_names: list[str] = []
      added_names: list[str] = []
      if merge and existing_by_name:
        merged_map = dict(existing_by_name)
        merged_order = list(existing_order)
        incoming_names: set[str] = set()
        for item in normalized:
          vname = str(item.get("name") or "")
          if vname in merged_map:
            prev = merged_map[vname]
            merged_entry = dict(item)
            if "description" not in merged_entry and prev.get("description"):
              merged_entry["description"] = prev["description"]
            merged_map[vname] = merged_entry
            if vname not in updated_names:
              updated_names.append(vname)
          else:
            merged_map[vname] = item
            merged_order.append(vname)
            added_names.append(vname)
          incoming_names.add(vname)
        payload_vars = [merged_map[n] for n in merged_order]
        preserved_count = sum(
            1 for n in existing_order if n not in incoming_names
        )
      else:
        payload_vars = normalized
        added_names = [str(item.get("name") or "") for item in normalized]
        preserved_count = 0

      (
          ordered_payload_vars,
          was_reordered,
          missing_refs_by_var,
          cycle_path,
      ) = _order_and_validate_variable_studio_payload(
          payload_vars,
          external_var_names=frozenset(referenced_studio_var_names),
      )

      if cycle_path:
        return {
            "status": "error",
            "action": "set",
            "error_code": "variable_dependency_cycle",
            "error": (
                "Cannot update Variable Studio: cyclic `#variable` dependency"
                f" detected ({' -> '.join(cycle_path)})."
            ),
            "dependency_cycle": cycle_path,
            "missing_variable_references": missing_refs_by_var,
            "remediation": [
                (
                    "Break the circular `#variable` reference by replacing at"
                    " least one expression in the cycle with a constant or"
                    " independent base variable."
                ),
            ],
            **self._quota_meta(),
        }

      if missing_refs_by_var and not existing_get_failed:
        all_missing_set: set[str] = set()
        for missing_list in missing_refs_by_var.values():
          all_missing_set.update(missing_list)
        all_missing = sorted(all_missing_set)
        defined_vars = sorted(
            {
                str(item.get("name") or "").strip()
                for item in ordered_payload_vars
                if str(item.get("name") or "").strip()
            }
            | referenced_studio_var_names
        )
        detail_parts = [
            f"{vname} -> {', '.join('#' + r for r in refs)}"
            for vname, refs in missing_refs_by_var.items()
        ]
        return {
            "status": "error",
            "action": "set",
            "error_code": "missing_variable_references",
            "error": (
                "Cannot update Variable Studio: variable expression(s)"
                " reference undefined `#variable` name(s): "
                f"{'; '.join(detail_parts)}."
            ),
            "missing_variable_references": missing_refs_by_var,
            "undefined_variables": all_missing,
            "defined_variables": defined_vars,
            "remediation": [
                (
                    "Define every referenced `#variable` in the same"
                    " `variables_json` batch (variables are auto-sorted"
                    " topologically before POST) or ensure it already exists in"
                    " the Variable Studio with `merge=True`."
                ),
                (
                    "Verify exact case-sensitive spelling of each `#variable`"
                    " name."
                ),
            ],
            **self._quota_meta(),
        }

      try:
        res = client.request(
            "POST",
            f"/api/v6/variables/d/{r_did}/w/{r_wvmid}/e/{r_eid}/variables",
            body=ordered_payload_vars,
            base_url_override=base,
        )
      except OnshapeApiError as err:
        if err.status_code == 404:
          raise OnshapeApiError(
              f"Onshape API Error (404) on POST /api/v6/variables/.../e/{r_eid}"
              "/variables: Onshape's POST /variables endpoint ONLY supports"
              " Variable Studio elements (elementType == 'VARIABLESTUDIO'),"
              f" not Part Studio elements (eid={r_eid!r}). Choose one of two"
              " valid options: (1) create or open a Variable Studio via"
              " `onshape_create_or_open_document(action='create_element',"
              " element_type='variable_studio')` and pass its Variable Studio"
              " `eid` to `onshape_manage_variables(action='set', ...)`; OR"
              " (2) define inline Part Studio variables via"
              f" `onshape_create_native_features`. Original error: {err}",
              status_code=err.status_code,
              body=err.body,
          ) from err
        if err.status_code == 400:
          return {
              "status": "error",
              "action": "set",
              "error_code": "bad_variable_expression",
              "error": (
                  "Onshape rejected Variable Studio update (HTTP 400). Verify"
                  " units (e.g. `10 mm`, `45 deg`), expression syntax, and"
                  f" `#variable` references. Original error: {err}"
              ),
              "missing_variable_references": missing_refs_by_var,
              "dependency_cycle": cycle_path,
              "submitted_order": [
                  str(v.get("name") or "") for v in ordered_payload_vars
              ],
              "remediation": [
                  (
                      "Ensure LENGTH/ANGLE variables evaluate to matching units"
                      " (e.g., `(#a + #b) / 2` where `#a` and `#b` are LENGTH)."
                  ),
                  (
                      "Verify every `#variable` referenced in an expression is"
                      " defined in this Variable Studio or a linked Variable"
                      " Studio."
                  ),
              ],
              **self._quota_meta(),
          }
        raise

      scope_res: Any = None
      if auto_insert:
        scope_res = client.request(
            "POST",
            f"/api/v6/variables/d/{r_did}/w/{r_wvmid}/e/{r_eid}/"
            "variablestudioscope",
            body={"isAutomaticallyInserted": True},
            base_url_override=base,
        )

      out: dict[str, Any] = {
          "status": "ok",
          "action": "set",
          "merged": bool(merge),
          "variables_written": len(ordered_payload_vars),
          "existing_preserved": preserved_count,
          "updated_names": updated_names,
          "added_names": added_names,
          "reordered_for_dependencies": was_reordered,
          "written_order": [
              str(v.get("name") or "") for v in ordered_payload_vars
          ],
          "response": res,
          **self._quota_meta(),
      }
      if auto_insert:
        out["auto_insert"] = True
        out["scope_response"] = scope_res
      return out

    if act == "link_studio":
      vs_eid = vs_eid_arg or r_eid
      tgt_eid = tgt_eid_arg
      if not vs_eid:
        raise ValueError(
            "Missing Variable Studio element ID (`eid` or"
            " `variable_studio_eid`) for action='link_studio'."
        )

      def _sanitize_vs_ref(raw_ref: Mapping[str, Any]) -> dict[str, Any]:
        # Onshape POST /variablestudioreferences rejects entries that include
        # both entireVariableStudio and variableNames even though GET returns
        # both keys, and rejects empty referenceId strings with HTTP 500.
        cleaned: dict[str, Any] = {
            "variableStudioElementId": str(
                raw_ref.get("variableStudioElementId")
                or raw_ref.get("elementId")
                or ""
            ),
        }
        ref_id = str(raw_ref.get("referenceId") or "").strip()
        if ref_id:
          cleaned["referenceId"] = ref_id
        ver_id = raw_ref.get("variableStudioReferenceVersionId") or raw_ref.get(
            "versionId"
        )
        if ver_id:
          cleaned["variableStudioReferenceVersionId"] = str(ver_id)
        var_names = [
            str(v) for v in raw_ref.get("variableNames") or [] if str(v).strip()
        ]
        if var_names and not raw_ref.get("entireVariableStudio"):
          cleaned["variableNames"] = var_names
        else:
          cleaned["entireVariableStudio"] = True
        return cleaned

      link_out: dict[str, Any] = {
          "status": "ok",
          "action": "link_studio",
          "did": r_did,
          "wvmid": r_wvmid,
          "variable_studio_eid": vs_eid,
      }
      if tgt_eid:
        refs: list[dict[str, Any]] = []
        if merge:
          try:
            cur_refs = client.request(
                "GET",
                f"/api/v6/variables/d/{r_did}/w/{r_wvmid}/e/{tgt_eid}/"
                "variablestudioreferences",
                base_url_override=base,
            )
            if isinstance(cur_refs, Mapping) and isinstance(
                cur_refs.get("references"), list
            ):
              refs = [
                  _sanitize_vs_ref(r)
                  for r in cur_refs["references"]
                  if isinstance(r, Mapping)
              ]
          except OnshapeApiError:
            refs = []
        already = any(
            str(r.get("variableStudioElementId") or r.get("elementId") or "")
            == vs_eid
            for r in refs
        )
        if not already:
          refs.append({
              "variableStudioElementId": vs_eid,
              "entireVariableStudio": True,
          })
        try:
          ref_res = client.request(
              "POST",
              f"/api/v6/variables/d/{r_did}/w/{r_wvmid}/e/{tgt_eid}/"
              "variablestudioreferences",
              body={"references": refs},
              base_url_override=base,
          )
        except OnshapeApiError as err:
          if err.status_code in (400, 500) and not err.remediation:
            raise OnshapeApiError(
                f"{err} (POST variablestudioreferences"
                f" target_eid={tgt_eid!r}, variable_studio_eid={vs_eid!r})",
                status_code=err.status_code,
                body=err.body,
                error_code=err.error_code or "onshape_link_studio_failed",
                needs_setup=err.needs_setup,
                remediation=(
                    "Onshape rejected linking the Variable Studio into"
                    f" target_eid={tgt_eid!r}. Verify target_eid is a valid"
                    " Part Studio or Assembly element ID in the same"
                    " document/workspace (not the Variable Studio itself), or"
                    " call onshape_manage_variables(action='link_studio', ...,"
                    " auto_insert=True) without target_eid to enable automatic"
                    " Variable Studio insertion across the document."
                ),
                api_error_details=err.api_error_details,
            ) from err
          raise
        link_out["target_eid"] = tgt_eid
        link_out["references_count"] = len(refs)
        link_out["references_response"] = ref_res
      if not tgt_eid or auto_insert:
        scope_res = client.request(
            "POST",
            f"/api/v6/variables/d/{r_did}/w/{r_wvmid}/e/{vs_eid}/"
            "variablestudioscope",
            body={"isAutomaticallyInserted": True},
            base_url_override=base,
        )
        link_out["auto_insert"] = True
        link_out["scope_response"] = scope_res
      link_out.update(self._quota_meta())
      return link_out

    raise ValueError(
        f"Unsupported action {act!r}; expected 'get', 'set', or 'link_studio'."
    )

  def onshape_create_native_features(
      self,
      features_json: str,
      url: str = "",
      did: str = "",
      wvmid: str = "",
      eid: str = "",
      verify_status: bool = True,
  ) -> dict[str, Any]:
    """Creates native human-editable Onshape features in a Part Studio.

    Supports sequential creation of `sketch` (`BTMSketch-151` with lines,
    circles, arcs, rectangles, Origin, and `WELL_DEFINED` constraints),
    `derived` (`importDerived`), `cplane`, `extrude`, `revolve`, `fillet`,
    `chamfer`, `shell`, `mate_connector`, `delete_feature`, and
    `suppress_feature`. Later items in the batch can reference earlier created
    feature IDs via `$<alias>` placeholders (e.g. `"sketch_fid": "$base_sk"`).

    Args:
      features_json: JSON list (or single object) of feature specs.
      url: Optional Part Studio URL.
      did: Optional document ID.
      wvmid: Optional workspace ID.
      eid: Optional Part Studio element ID.
      verify_status: If True, checks `/features` status after creation.

    Returns:
      Created feature IDs, alias map, and feature-tree regeneration status.
    """
    client = self._ensure_client()
    base, r_did, _, r_wid, r_eid = self._resolve_target(
        url=url, did=did, wvm="w", wvmid=wvmid, eid=eid, require_workspace=True
    )
    parsed_specs = json.loads(features_json)
    specs = parsed_specs if isinstance(parsed_specs, list) else [parsed_specs]
    alias_to_fid: dict[str, str] = {}
    created: list[dict[str, Any]] = []

    def _resolve_ref(val: str) -> str:
      s = str(val or "").strip()
      if s.startswith("$") and s[1:] in alias_to_fid:
        return alias_to_fid[s[1:]]
      return s

    for idx, raw_spec in enumerate(specs):
      spec = dict(raw_spec)
      ftype = str(spec.get("type") or "").strip().lower()
      fname = str(spec.get("name") or f"Feature_{idx + 1}")
      alias = str(spec.get("alias") or "")

      try:
        if ftype == "delete_feature":
          target_fid = _resolve_ref(str(spec.get("feature_id") or ""))
          if not target_fid:
            raise ValueError("delete_feature requires `feature_id`.")
          del_res = client.request(
              "DELETE",
              f"/api/v6/partstudios/d/{r_did}/w/{r_wid}/e/{r_eid}/features/"
              f"featureid/{target_fid}",
              base_url_override=base,
          )
          del_state = "OK"
          if isinstance(del_res, Mapping):
            raw_state = (del_res.get("featureState") or {}).get("featureStatus")
            del_state = str(raw_state or "OK")
          created.append({
              "type": ftype,
              "name": fname,
              "deleted_feature_id": target_fid,
              "feature_id": target_fid,
              "feature_status": del_state,
          })
          continue

        if ftype == "sketch":
          plane = spec.get("plane_fid") or spec.get("plane") or "Top"
          if isinstance(plane, str):
            p_ref = _resolve_ref(plane)
            plane_query = (
                _q_default_plane(p_ref)
                if p_ref in DEFAULT_PLANES
                else _q_created_by(p_ref, "FACE")
            )
          else:
            plane_query = plane
          entities: list[dict[str, Any]] = []
          constraints: list[dict[str, Any]] = []
          for ent_spec in spec.get("entities") or ():
            entities.extend(_build_sketch_entity(ent_spec))
            if str(ent_spec.get("type") or "").strip().lower() == "rectangle":
              constraints.extend(_auto_rect_constraints(ent_spec))
          for con_spec in spec.get("constraints") or ():
            constraints.append(_build_sketch_constraint(con_spec))
          payload: dict[str, Any] = {
              "btType": "BTFeatureDefinitionCall-1406",
              "feature": {
                  "btType": "BTMSketch-151",
                  "featureType": "newSketch",
                  "name": fname,
                  "parameters": [{
                      "btType": "BTMParameterQueryList-148",
                      "parameterId": "sketchPlane",
                      "queries": [plane_query],
                  }],
                  "entities": entities,
                  "constraints": constraints,
              },
          }
        elif ftype == "cplane":
          parent = _resolve_ref(str(spec.get("parent_plane") or "Top"))
          parent_q = (
              _q_default_plane(parent)
              if parent in DEFAULT_PLANES
              else _q_created_by(parent, "FACE")
          )
          offset_mm = float(spec.get("offset_mm", 10.0))
          payload = {
              "btType": "BTFeatureDefinitionCall-1406",
              "feature": {
                  "btType": "BTMFeature-134",
                  "featureType": "cPlane",
                  "name": fname,
                  "parameters": [
                      {
                          "btType": "BTMParameterQueryList-148",
                          "parameterId": "entities",
                          "queries": [parent_q],
                      },
                      {
                          "btType": "BTMParameterEnum-145",
                          "enumName": "CPlaneType",
                          "parameterId": "cplaneType",
                          "value": "OFFSET",
                      },
                      {
                          "btType": "BTMParameterQuantity-147",
                          "expression": _normalize_length_expr(
                              spec.get("offset_expr"),
                              default=f"{abs(offset_mm):.6f} mm",
                          ),
                          "parameterId": "offset",
                      },
                      {
                          "btType": "BTMParameterBoolean-144",
                          "parameterId": "oppositeDirection",
                          "value": bool(
                              spec.get("opposite_direction", offset_mm < 0)
                          ),
                      },
                  ],
              },
          }
        elif ftype == "derived":
          src_eid = str(spec["src_eid"])
          src_mv = str(spec["src_microversion"])
          src_fids = [str(f) for f in spec.get("src_feature_ids") or ()]
          queries = [
              {
                  "btType": "BTMIndividualQuery-138",
                  "deterministicIds": [],
                  "queryStatement": None,
                  "queryString": f'query = qCreatedBy(makeId("{fid}"));',
              }
              for fid in src_fids
          ]
          payload = {
              "btType": "BTFeatureDefinitionCall-1406",
              "feature": {
                  "btType": "BTMFeature-134",
                  "featureType": "importDerived",
                  "name": fname,
                  "parameters": [
                      {
                          "btType": "BTMParameterBoolean-144",
                          "parameterId": "newUI",
                          "value": True,
                      },
                      {
                          "btType": "BTMParameterReferencePartStudio-3302",
                          "parameterId": "partStudio",
                          "namespace": f"e{src_eid}::m{src_mv}",
                          "partIdentity": {
                              "btType": "BTPSOIdentity-2741",
                              "theId": "",
                          },
                          "configuration": [],
                          "partQuery": {
                              "btType": "BTMParameterQueryList-148",
                              "parameterId": "partQuery",
                              "queries": queries,
                          },
                      },
                      {
                          "btType": "BTMParameterEnum-145",
                          "enumName": "DerivedPlacementType",
                          "parameterId": "placement",
                          "value": "AT_ORIGIN",
                      },
                      {
                          "btType": "BTMParameterQueryList-148",
                          "parameterId": "parts",
                          "queries": queries,
                      },
                  ],
              },
          }
        elif ftype == "extrude":
          sk_fid = _resolve_ref(str(spec["sketch_fid"]))
          op_type = str(spec.get("operation_type") or "NEW").upper()
          end_bound = (
              str(spec.get("end_bound") or spec.get("endBound") or "BLIND")
              .strip()
              .upper()
          )
          raw_depth = _first_present(spec, ("depth_expr", "depth", "depth_mm"))
          params: list[dict[str, Any]] = [
              {
                  "btType": "BTMParameterEnum-145",
                  "enumName": "ExtendedToolBodyType",
                  "parameterId": "bodyType",
                  "value": "SOLID",
              },
              {
                  "btType": "BTMParameterEnum-145",
                  "enumName": "NewBodyOperationType",
                  "parameterId": "operationType",
                  "value": op_type,
              },
              {
                  "btType": "BTMParameterQueryList-148",
                  "parameterId": "entities",
                  "queries": [_q_created_by(sk_fid, "FACE")],
              },
              {
                  "btType": "BTMParameterEnum-145",
                  "enumName": "BoundingType",
                  "parameterId": "endBound",
                  "value": end_bound,
              },
          ]
          if end_bound not in _NON_BLIND_EXTRUDE_BOUNDS:
            params.append({
                "btType": "BTMParameterQuantity-147",
                "expression": _normalize_length_expr(
                    raw_depth, default="10 mm"
                ),
                "parameterId": "depth",
            })
          params.extend([
              {
                  "btType": "BTMParameterBoolean-144",
                  "parameterId": "symmetric",
                  "value": bool(spec.get("symmetric", False)),
              },
              {
                  "btType": "BTMParameterBoolean-144",
                  "parameterId": "oppositeDirection",
                  "value": bool(spec.get("opposite_direction", False)),
              },
          ])
          if op_type in ("ADD", "REMOVE"):
            scope_fids = [
                _resolve_ref(s) for s in spec.get("boolean_scope_fids") or ()
            ]
            if scope_fids:
              params.extend([
                  {
                      "btType": "BTMParameterBoolean-144",
                      "parameterId": "defaultScope",
                      "value": False,
                  },
                  {
                      "btType": "BTMParameterQueryList-148",
                      "parameterId": "booleanScope",
                      "queries": [_q_created_by(f, "BODY") for f in scope_fids],
                  },
              ])
            else:
              params.append({
                  "btType": "BTMParameterBoolean-144",
                  "parameterId": "defaultScope",
                  "value": True,
              })
          payload = {
              "btType": "BTFeatureDefinitionCall-1406",
              "feature": {
                  "btType": "BTMFeature-134",
                  "featureType": "extrude",
                  "name": fname,
                  "parameters": params,
              },
          }
        elif ftype == "revolve":
          sk_fid = _resolve_ref(str(spec["sketch_fid"]))
          op_type = str(spec.get("operation_type") or "NEW").upper()
          axis_q = spec.get("axis_query") or _q_created_by(
              _resolve_ref(str(spec.get("axis_fid") or sk_fid)), "EDGE"
          )
          full_rev = bool(spec.get("full_revolve", True))
          params = [
              {
                  "btType": "BTMParameterEnum-145",
                  "enumName": "ExtendedToolBodyType",
                  "parameterId": "bodyType",
                  "value": "SOLID",
              },
              {
                  "btType": "BTMParameterEnum-145",
                  "enumName": "NewBodyOperationType",
                  "parameterId": "operationType",
                  "value": op_type,
              },
              {
                  "btType": "BTMParameterQueryList-148",
                  "parameterId": "entities",
                  "queries": [_q_created_by(sk_fid, "FACE")],
              },
              {
                  "btType": "BTMParameterQueryList-148",
                  "parameterId": "axis",
                  "queries": [axis_q],
              },
              {
                  "btType": "BTMParameterBoolean-144",
                  "parameterId": "fullRevolve",
                  "value": full_rev,
              },
          ]
          if not full_rev:
            params.append({
                "btType": "BTMParameterQuantity-147",
                "expression": str(spec.get("angle_expr") or "180 deg"),
                "parameterId": "angle",
            })
          payload = {
              "btType": "BTFeatureDefinitionCall-1406",
              "feature": {
                  "btType": "BTMFeature-134",
                  "featureType": "revolve",
                  "name": fname,
                  "parameters": params,
              },
          }
        elif ftype in ("fillet", "chamfer"):
          target_ids = list(spec.get("deterministic_ids") or ())
          src_fid = _resolve_ref(str(spec.get("source_fid") or ""))
          if target_ids:
            ent_queries = [{
                "btType": "BTMIndividualQuery-138",
                "deterministicIds": target_ids,
            }]
          elif src_fid:
            ent_queries = [_q_created_by(src_fid, "EDGE")]
          else:
            raise ValueError(
                f"{ftype} requires `deterministic_ids` or `source_fid`."
            )
          qty_param = "radius" if ftype == "fillet" else "width"
          raw_qty = _first_present(
              spec,
              (
                  "radius_expr",
                  "radius",
                  "radius_mm",
                  "width_expr",
                  "width",
                  "width_mm",
                  "distance_expr",
                  "distance_mm",
              ),
          )
          qty_expr = _normalize_length_expr(raw_qty, default="2 mm")
          payload = {
              "btType": "BTFeatureDefinitionCall-1406",
              "feature": {
                  "btType": "BTMFeature-134",
                  "featureType": ftype,
                  "name": fname,
                  "parameters": [
                      {
                          "btType": "BTMParameterQueryList-148",
                          "parameterId": "entities",
                          "queries": ent_queries,
                      },
                      {
                          "btType": "BTMParameterQuantity-147",
                          "expression": qty_expr,
                          "parameterId": qty_param,
                      },
                  ],
              },
          }
        elif ftype == "shell":
          face_ids = list(spec.get("face_ids") or ())
          raw_th = _first_present(
              spec, ("thickness_expr", "thickness", "thickness_mm")
          )
          payload = {
              "btType": "BTFeatureDefinitionCall-1406",
              "feature": {
                  "btType": "BTMFeature-134",
                  "featureType": "shell",
                  "name": fname,
                  "parameters": [
                      {
                          "btType": "BTMParameterQueryList-148",
                          "parameterId": "entities",
                          "queries": [{
                              "btType": "BTMIndividualQuery-138",
                              "deterministicIds": face_ids,
                          }],
                      },
                      {
                          "btType": "BTMParameterQuantity-147",
                          "expression": _normalize_length_expr(
                              raw_th, default="2 mm"
                          ),
                          "parameterId": "thickness",
                      },
                      {
                          "btType": "BTMParameterBoolean-144",
                          "parameterId": "isHollow",
                          "value": not bool(face_ids),
                      },
                  ],
              },
          }
        elif ftype == "mate_connector":

          def _normalize_mc_queries(
              raw_val: Any, *, default_ids: Sequence[str] = ()
          ) -> list[dict[str, Any]]:
            if not raw_val:
              if default_ids:
                return [{
                    "btType": "BTMIndividualQuery-138",
                    "deterministicIds": list(default_ids),
                }]
              return []
            if isinstance(raw_val, Mapping):
              return [dict(raw_val)]
            if isinstance(raw_val, str):
              return [{
                  "btType": "BTMIndividualQuery-138",
                  "deterministicIds": [_resolve_ref(raw_val)],
              }]
            if isinstance(raw_val, (list, tuple)):
              out_qs: list[dict[str, Any]] = []
              str_ids: list[str] = []
              for item in raw_val:
                if isinstance(item, Mapping):
                  if str_ids:
                    out_qs.append({
                        "btType": "BTMIndividualQuery-138",
                        "deterministicIds": str_ids,
                    })
                    str_ids = []
                  out_qs.append(dict(item))
                elif isinstance(item, str) and item.strip():
                  str_ids.append(_resolve_ref(item))
              if str_ids:
                out_qs.append({
                    "btType": "BTMIndividualQuery-138",
                    "deterministicIds": str_ids,
                })
              if out_qs:
                return out_qs
            if default_ids:
              return [{
                  "btType": "BTMIndividualQuery-138",
                  "deterministicIds": list(default_ids),
              }]
            return []

          origin_qs = _normalize_mc_queries(
              spec.get("origin_query"), default_ids=("IB",)
          )
          origin_type = (
              str(spec.get("origin_type") or "ON_ENTITY").strip() or "ON_ENTITY"
          )
          tx = float(spec.get("tx_mm", 0.0))
          ty = float(spec.get("ty_mm", 0.0))
          tz = float(spec.get("tz_mm", 0.0))
          rz = float(spec.get("rot_z_deg", 0.0))
          mc_params: list[dict[str, Any]] = [
              {
                  "btType": "BTMParameterEnum-145",
                  "enumName": "OriginCreationType",
                  "namespace": "",
                  "parameterId": "originType",
                  "value": origin_type,
              },
              {
                  "btType": "BTMParameterQueryList-148",
                  "parameterId": "originQuery",
                  "queries": origin_qs,
              },
              {
                  "btType": "BTMParameterBoolean-144",
                  "parameterId": "flipPrimary",
                  "value": bool(spec.get("flip_primary", False)),
              },
          ]
          ent_inf = str(spec.get("entity_inference_type") or "").strip()
          if ent_inf:
            mc_params.append({
                "btType": "BTMParameterEnum-145",
                "enumName": "EntityInferenceType",
                "namespace": "",
                "parameterId": "entityInferenceType",
                "value": ent_inf,
            })
          primary_axis_qs = _normalize_mc_queries(
              spec.get("primary_axis_query")
          )
          secondary_axis_qs = _normalize_mc_queries(
              spec.get("secondary_axis_query")
          )
          if bool(spec.get("realign")) or primary_axis_qs or secondary_axis_qs:
            mc_params.append({
                "btType": "BTMParameterBoolean-144",
                "parameterId": "realign",
                "value": True,
            })
            if primary_axis_qs:
              mc_params.append({
                  "btType": "BTMParameterQueryList-148",
                  "parameterId": "primaryAxisQuery",
                  "queries": primary_axis_qs,
              })
            if secondary_axis_qs:
              mc_params.append({
                  "btType": "BTMParameterQueryList-148",
                  "parameterId": "secondaryAxisQuery",
                  "queries": secondary_axis_qs,
              })
          owner_raw = spec.get("owner_part_query")
          if owner_raw is None:
            owner_raw = spec.get("owner_part_ids")
          if owner_raw is None:
            owner_raw = spec.get("owner_part_id")
          owner_qs = _normalize_mc_queries(owner_raw)
          if owner_qs:
            mc_params.append({
                "btType": "BTMParameterQueryList-148",
                "parameterId": "ownerPart",
                "queries": owner_qs,
            })
          if any(abs(v) > 1e-9 for v in (tx, ty, tz, rz)):
            mc_params.extend([
                {
                    "btType": "BTMParameterBoolean-144",
                    "parameterId": "transform",
                    "value": True,
                },
                {
                    "btType": "BTMParameterQuantity-147",
                    "parameterId": "translationX",
                    "expression": f"{tx:.6f} mm",
                },
                {
                    "btType": "BTMParameterQuantity-147",
                    "parameterId": "translationY",
                    "expression": f"{ty:.6f} mm",
                },
                {
                    "btType": "BTMParameterQuantity-147",
                    "parameterId": "translationZ",
                    "expression": f"{tz:.6f} mm",
                },
                {
                    "btType": "BTMParameterQuantity-147",
                    "parameterId": "rotation",
                    "expression": f"{rz:.6f} deg",
                },
            ])
          payload = {
              "btType": "BTFeatureDefinitionCall-1406",
              "feature": {
                  "btType": "BTMFeature-134",
                  "featureType": "mateConnector",
                  "name": fname,
                  "parameters": mc_params,
              },
          }
        else:
          raise ValueError(
              f"Unsupported native feature type {ftype!r}. Supported: sketch, "
              "cplane, derived, extrude, revolve, fillet, chamfer, shell, "
              "mate_connector, delete_feature."
          )

        res = client.request(
            "POST",
            f"/api/v6/partstudios/d/{r_did}/w/{r_wid}/e/{r_eid}/features",
            body=payload,
            base_url_override=base,
        )
        fid = str((res.get("feature") or {}).get("featureId") or "")
        fstate = (res.get("featureState") or {}).get("featureStatus", "OK")
        if alias and fid:
          alias_to_fid[alias] = fid
        created.append({
            "type": ftype,
            "name": fname,
            "alias": alias,
            "feature_id": fid,
            "feature_status": fstate,
        })
      except Exception as err:  # pylint: disable=broad-exception-caught
        rollback_fids = [
            str(c["feature_id"])
            for c in created
            if c.get("type") != "delete_feature" and c.get("feature_id")
        ]
        rollback_specs = [
            {"type": "delete_feature", "feature_id": fid}
            for fid in reversed(rollback_fids)
        ]
        if rollback_fids:
          rollback_hint = (
              f"{len(rollback_fids)} earlier feature(s) were already created in"
              " Onshape before this failure. Reuse their IDs from `alias_map` /"
              " `partial_created` to resume from the failed step without"
              " duplicating them, or pass `rollback_delete_specs` to"
              " `onshape_create_native_features` to roll them back in reverse"
              " order."
          )
        else:
          rollback_hint = "No features were created before this failure."
        return _attach_api_error_fields(
            {
                "status": "error",
                "error": str(err),
                "did": r_did,
                "wvmid": r_wid,
                "eid": r_eid,
                "failed_index": idx,
                "failed_feature_name": fname,
                "failed_feature_type": ftype,
                "partial_created": created,
                "created": created,
                "alias_map": alias_to_fid,
                "rollback_hint": rollback_hint,
                "rollback_delete_specs": rollback_specs,
                "ui_url": f"{base}/documents/{r_did}/w/{r_wid}/e/{r_eid}",
                **self._quota_meta(),
            },
            err,
        )

    feature_errors: list[dict[str, Any]] = []
    if verify_status:
      flist = client.request(
          "GET",
          f"/api/v6/partstudios/d/{r_did}/w/{r_wid}/e/{r_eid}/features",
          base_url_override=base,
      )
      raw_states = flist.get("featureStates")
      state_items: list[tuple[str, Any]] = []
      if isinstance(raw_states, dict):
        state_items = list(raw_states.items())
      elif isinstance(raw_states, list):
        for st in raw_states:
          if isinstance(st, dict):
            state_items.append((str(st.get("key", "")), st.get("value")))
      for fid_key, st_val in state_items:
        if isinstance(st_val, dict):
          val = str(st_val.get("featureStatus", "OK"))
          msg = str(st_val.get("message", ""))
        else:
          val = str(st_val or "OK")
          msg = ""
        if val not in ("OK", "INFO"):
          feature_errors.append({
              "feature_id": fid_key,
              "status": val,
              "message": msg,
          })

    return {
        "status": "ok" if not feature_errors else "warning",
        "did": r_did,
        "wvmid": r_wid,
        "eid": r_eid,
        "created": created,
        "alias_map": alias_to_fid,
        "feature_errors": feature_errors,
        "ui_url": f"{base}/documents/{r_did}/w/{r_wid}/e/{r_eid}",
        **self._quota_meta(),
    }

  def onshape_eval_or_edit_featurescript(
      self,
      action: str = "eval",
      script: str = "",
      url: str = "",
      did: str = "",
      wvm: str = "",
      wvmid: str = "",
      eid: str = "",
      studio_name: str = "",
  ) -> dict[str, Any]:
    """Evaluates read-only FeatureScript OR manages Feature Studio tabs.

    Args:
      action: `'eval'` (read-only Part Studio FeatureScript query such as
        `evCollision` or face/edge queries), `'get_studio'`, `'create_studio'`,
        or `'put_studio'` (update Feature Studio source in place).
      script: FeatureScript source code for `'eval'` or `'put_studio'`.
      url: Optional Onshape tab URL.
      did: Optional document ID.
      wvm: Optional `'w'`|`'v'`|`'m'`.
      wvmid: Optional workspace/version ID.
      eid: Optional Part Studio or Feature Studio element ID.
      studio_name: Tab name when `action='create_studio'`.

    Returns:
      FeatureScript evaluation result, notices, or Feature Studio contents.
    """
    client = self._ensure_client()
    act = (action or "eval").strip().lower()
    base, r_did, r_wvm, r_wvmid, r_eid = self._resolve_target(
        url=url,
        did=did,
        wvm=wvm,
        wvmid=wvmid,
        eid=eid,
        require_eid=(act != "create_studio"),
        require_workspace=(act in ("create_studio", "put_studio")),
    )
    if act == "eval":
      if not script.strip():
        raise ValueError("FeatureScript `script` is required for action='eval'.")
      res = client.request(
          "POST",
          f"/api/v6/partstudios/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/"
          "featurescript",
          body={"script": script},
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": "eval",
          "result": res.get("result"),
          "console": res.get("console", ""),
          "notices": res.get("notices", []),
          **self._quota_meta(),
      }
    if act == "get_studio":
      res = client.request(
          "GET",
          f"/api/v6/featurestudios/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}",
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": "get_studio",
          "eid": r_eid,
          "serialization_version": res.get("serializationVersion", ""),
          "source_microversion": res.get("sourceMicroversion", ""),
          "contents": res.get("contents", ""),
          **self._quota_meta(),
      }
    if act == "create_studio":
      res = client.request(
          "POST",
          f"/api/v6/featurestudios/d/{r_did}/w/{r_wvmid}",
          body={"name": studio_name.strip() or "GemCAD_FeatureStudio"},
          base_url_override=base,
      )
      new_eid = str(res.get("id") or "")
      return {
          "status": "ok",
          "action": "create_studio",
          "eid": new_eid,
          "name": res.get("name", studio_name),
          "ui_url": f"{base}/documents/{r_did}/w/{r_wvmid}/e/{new_eid}",
          **self._quota_meta(),
      }
    if act == "put_studio":
      if not script.strip():
        raise ValueError("FeatureScript `script` is required for put_studio.")
      current = client.request(
          "GET",
          f"/api/v6/featurestudios/d/{r_did}/w/{r_wvmid}/e/{r_eid}",
          base_url_override=base,
      )
      res = client.request(
          "POST",
          f"/api/v6/featurestudios/d/{r_did}/w/{r_wvmid}/e/{r_eid}",
          body={
              "contents": script,
              "serializationVersion": current.get("serializationVersion", ""),
              "sourceMicroversion": current.get("sourceMicroversion", ""),
          },
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": "put_studio",
          "eid": r_eid,
          "source_microversion": res.get("sourceMicroversion", ""),
          "ui_url": f"{base}/documents/{r_did}/w/{r_wvmid}/e/{r_eid}",
          **self._quota_meta(),
      }
    raise ValueError(
        f"Unknown FeatureScript action {act!r}. Choose: eval, get_studio, "
        "create_studio, put_studio."
    )

  def onshape_inspect_brep_and_metadata(
      self,
      url: str = "",
      did: str = "",
      wvm: str = "",
      wvmid: str = "",
      eid: str = "",
      include_features: bool = True,
      include_mass_properties: bool = True,
  ) -> dict[str, Any]:
    """Consolidated 3D Part Studio inspection: parts, bbox, mass, material, tree.

    Args:
      url: Optional Part Studio URL.
      did: Optional document ID.
      wvm: Optional `'w'`|`'v'`|`'m'`.
      wvmid: Optional workspace/version ID.
      eid: Optional Part Studio element ID.
      include_features: If True, includes feature tree names and error states.
      include_mass_properties: If True, fetches `/massproperties` (mass/volume).

    Returns:
      Consolidated Part Studio engineering summary.
    """
    client = self._ensure_client()
    base, r_did, r_wvm, r_wvmid, r_eid = self._resolve_target(
        url=url, did=did, wvm=wvm, wvmid=wvmid, eid=eid
    )
    implicit_eid = not eid.strip() and not (
        url.strip() and parse_onshape_url(url).get("eid")
    )
    resolved_from_non_ps = ""
    try:
      parts_raw = client.request(
          "GET",
          f"/api/v6/parts/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}",
          base_url_override=base,
      )
    except OnshapeApiError as err:
      if (
          implicit_eid
          and err.status_code == 400
          and "not a part studio" in str(err).lower()
      ):
        fallback_eid = self._resolve_fallback_partstudio_eid(
            client=client,
            base=base,
            did=r_did,
            wvm=r_wvm,
            wvmid=r_wvmid,
            bad_eid=r_eid,
        )
        if fallback_eid:
          resolved_from_non_ps = r_eid
          r_eid = fallback_eid
          parts_raw = client.request(
              "GET",
              f"/api/v6/parts/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}",
              base_url_override=base,
          )
        else:
          raise
      else:
        raise
    self._last_partstudio_by_doc[(r_did, r_wvmid)] = r_eid
    bbox = client.request(
        "GET",
        f"/api/v6/partstudios/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/"
        "boundingboxes",
        query_params={"includeHidden": "true"},
        base_url_override=base,
    )
    mass_bodies: dict[str, Any] = {}
    if include_mass_properties:
      mass_resp = client.request(
          "GET",
          f"/api/v6/partstudios/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/"
          "massproperties",
          query_params={"massAsGroup": "false"},
          base_url_override=base,
      )
      mass_bodies = (
          mass_resp.get("bodies", {}) if isinstance(mass_resp, dict) else {}
      )

    parts_summary = []
    for part in parts_raw if isinstance(parts_raw, list) else []:
      pid = str(part.get("partId") or "")
      mat = parse_material_dict(part.get("material"))
      app = part.get("appearance") or {}
      col = app.get("color") or {}
      body_mp = mass_bodies.get(pid) or {}
      mass_kg = (body_mp.get("mass") or [None])[0]
      vol_m3 = (body_mp.get("volume") or [None])[0]
      parts_summary.append({
          "part_id": pid,
          "name": part.get("name", ""),
          "body_type": part.get("bodyType", ""),
          "part_number": part.get("partNumber", ""),
          "description": part.get("description", ""),
          "material": mat,
          "role": classify_part_role(
              str(part.get("name") or ""),
              bool(part.get("isStandardContent", False)),
              mat["display_name"],
          ),
          "rgb": [
              col.get("red", 180),
              col.get("green", 180),
              col.get("blue", 180),
          ],
          "mass_g": round(float(mass_kg) * 1000.0, 4) if mass_kg else None,
          "volume_cm3": round(float(vol_m3) * 1e6, 4) if vol_m3 else None,
      })

    bbox_mm: dict[str, float] = {}
    if isinstance(bbox, dict) and "lowX" in bbox:
      bbox_mm = {
          "size_x_mm": round((bbox["highX"] - bbox["lowX"]) * 1000.0, 4),
          "size_y_mm": round((bbox["highY"] - bbox["lowY"]) * 1000.0, 4),
          "size_z_mm": round((bbox["highZ"] - bbox["lowZ"]) * 1000.0, 4),
      }

    features_summary: list[dict[str, Any]] = []
    feature_error_count = 0
    if include_features:
      fresp = client.request(
          "GET",
          f"/api/v6/partstudios/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/features",
          base_url_override=base,
      )
      raw_states = fresp.get("featureStates")
      state_map: dict[str, str] = {}
      if isinstance(raw_states, dict):
        for fid_key, st_val in raw_states.items():
          state_map[str(fid_key)] = (
              str(st_val.get("featureStatus", "OK"))
              if isinstance(st_val, dict)
              else str(st_val or "OK")
          )
      elif isinstance(raw_states, list):
        for st in raw_states:
          if isinstance(st, dict):
            val = st.get("value")
            state_map[str(st.get("key", ""))] = (
                str(val.get("featureStatus", "OK"))
                if isinstance(val, dict)
                else str(val or "OK")
            )
      for feat in fresp.get("features") or []:
        fid = str(feat.get("featureId") or "")
        fst = state_map.get(fid, "OK")
        if fst not in ("OK", "INFO"):
          feature_error_count += 1
        features_summary.append({
            "feature_id": fid,
            "name": feat.get("name", ""),
            "feature_type": feat.get("featureType", ""),
            "suppressed": bool(feat.get("suppressed", False)),
            "status": fst,
        })

    out = {
        "status": "ok",
        "did": r_did,
        "wvm": r_wvm,
        "wvmid": r_wvmid,
        "eid": r_eid,
        "part_count": len(parts_summary),
        "parts": parts_summary,
        "bounding_box_mm": bbox_mm,
        "feature_count": len(features_summary),
        "feature_error_count": feature_error_count,
        "features": features_summary,
        "ui_url": f"{base}/documents/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}",
        **self._quota_meta(),
    }
    if resolved_from_non_ps:
      out["resolved_from_non_partstudio_eid"] = resolved_from_non_ps
    return out

  def _resolve_fallback_partstudio_eid(
      self,
      *,
      client: OnshapeRestClient,
      base: str,
      did: str,
      wvm: str,
      wvmid: str,
      bad_eid: str,
  ) -> str:
    """Finds a Part Studio element ID when the active tab is non-geometry."""
    cached = self._last_partstudio_by_doc.get((did, wvmid), "")
    if cached and cached != bad_eid:
      return cached
    try:
      elements = client.request(
          "GET",
          f"/api/v6/documents/d/{did}/{wvm}/{wvmid}/elements",
          base_url_override=base,
      )
    except Exception:  # pylint: disable=broad-exception-caught
      return ""
    if not isinstance(elements, list):
      return ""
    for el in elements:
      if not isinstance(el, Mapping):
        continue
      el_id = str(el.get("id") or "").strip()
      el_type = str(el.get("elementType") or el.get("type") or "").upper()
      if el_id and el_id != bad_eid and el_type == "PARTSTUDIO":
        self._last_partstudio_by_doc[(did, wvmid)] = el_id
        return el_id
    return ""

  def _fetch_available_parts(
      self,
      client: OnshapeRestClient,
      base: str,
      did: str,
      wid: str,
      eid: str,
  ) -> list[dict[str, str]]:
    """Fetches current `(partId, name)` entries for an element on 404 recovery."""
    try:
      parts_raw = client.request(
          "GET",
          f"/api/v6/parts/d/{did}/w/{wid}/e/{eid}",
          base_url_override=base,
      )
    except Exception:  # pylint: disable=broad-exception-caught
      return []
    if not isinstance(parts_raw, list):
      return []
    available: list[dict[str, str]] = []
    for part in parts_raw:
      if not isinstance(part, Mapping):
        continue
      pid = str(part.get("partId") or "")
      if pid:
        available.append({
            "partId": pid,
            "part_id": pid,
            "name": str(part.get("name") or ""),
        })
    return available

  @staticmethod
  def _build_part_metadata_payload(
      *,
      name: str = "",
      rgb_raw: Any = "",
      opacity: int = 255,
      part_number: str = "",
      description: str = "",
      material_display_name: str = "",
      density_kg_m3: float = 0.0,
  ) -> dict[str, Any]:
    """Builds an Onshape part `/metadata` POST payload with validated RGB."""
    payload: dict[str, Any] = {}
    if name and str(name).strip():
      payload["name"] = str(name).strip()
    if part_number and str(part_number).strip():
      payload["partNumber"] = str(part_number).strip()
    if description and str(description).strip():
      payload["description"] = str(description).strip()
    if rgb_raw is not None and (
        not isinstance(rgb_raw, str) or rgb_raw.strip()
    ):
      red, green, blue = _parse_rgb_color(rgb_raw)
      payload["appearance"] = {
          "color": {
              "red": red,
              "green": green,
              "blue": blue,
          },
          "opacity": int(opacity),
      }
    if material_display_name and str(material_display_name).strip():
      props = []
      if float(density_kg_m3 or 0.0) > 0:
        props.append({
            "name": "DENS",
            "displayName": "Density",
            "value": float(density_kg_m3),
            "units": "kg/m^3",
        })
      payload["material"] = {
          "displayName": str(material_display_name).strip(),
          "properties": props,
      }
    if not payload:
      raise ValueError("Provide at least one metadata field to update.")
    return payload

  @staticmethod
  def _evaluate_part_metadata_update_response(
      requested_payload: Mapping[str, Any],
      response: Any,
  ) -> tuple[list[str], list[str], bool, str]:
    """Verifies whether requested metadata fields (notably `material`) persisted.

    Real Onshape `POST /api/v6/parts/.../metadata` returns a full part
    metadata snapshot (`defaultColorHash`, `propertySourceTypes`,
    `microversionId`, `appearance`, etc.) and silently drops custom
    `material` payloads that lack a valid Material Library reference while
    still returning HTTP 200.

    Returns:
      Tuple `(applied_fields, unapplied_fields, material_persisted, warning)`.
    """
    requested_fields = sorted(requested_payload.keys())
    if "material" not in requested_payload or not isinstance(response, Mapping):
      return requested_fields, [], True, ""

    is_full_meta_snapshot = not response.get("updated") and any(
        k in response
        for k in (
            "defaultColorHash",
            "propertySourceTypes",
            "microversionId",
            "metadataMicroversion",
            "appearance",
            "isMesh",
            "ordinal",
        )
    )
    resp_mat = response.get("material")
    if isinstance(resp_mat, Mapping):
      disp = str(resp_mat.get("displayName") or "").strip()
      material_persisted = bool(disp) and disp.upper() != "NONE"
    elif "material" in response or is_full_meta_snapshot:
      material_persisted = False
    else:
      material_persisted = True

    if material_persisted:
      return requested_fields, [], True, ""

    applied_fields = [f for f in requested_fields if f != "material"]
    warning = (
        "Onshape accepted the HTTP 200 metadata call but did not persist"
        " 'material' in the returned part metadata (custom material payloads"
        " without a valid Onshape Material Library reference are silently"
        " dropped). Mass properties will remain null until a valid material is"
        " confirmed via `onshape_inspect_brep_and_metadata`."
    )
    return applied_fields, ["material"], False, warning

  def onshape_set_material_and_metadata(
      self,
      part_id: str = "",
      name: str = "",
      rgb_json: str = "",
      opacity: int = 255,
      part_number: str = "",
      description: str = "",
      material_display_name: str = "",
      density_kg_m3: float = 0.0,
      parts_json: str = "",
      url: str = "",
      did: str = "",
      wvmid: str = "",
      eid: str = "",
  ) -> dict[str, Any]:
    """Updates part name, RGB appearance, part metadata, or material properties.

    Supports both single-part updates (`part_id` + field args) and multi-part
    batch updates in one tool call via `parts_json`. Accepts flexible RGB input
    formats (`[r, g, b]`, `(r, g, b)`, `"r,g,b"`, `"#RRGGBB"`,
    `{"red": r, "green": g, "blue": b}`, including nested double-encoded JSON).
    If a stale `part_id` returns HTTP 404, automatically fetches and returns
    `available_parts` for the element.

    Args:
      part_id: Part deterministic ID (e.g. `'JHD'` from inspect). Optional when
        `parts_json` is provided.
      name: Optional new part name.
      rgb_json: Optional RGB color e.g. `"[180, 195, 210]"`, `"180,195,210"`,
        `"#B4C3D2"`, or `'{"red": 180, "green": 195, "blue": 210}'`.
      opacity: Opacity 0..255 (default 255).
      part_number: Optional part number string.
      description: Optional description string.
      material_display_name: Optional material name (e.g. `'6061 Aluminum'`).
      density_kg_m3: Optional density in kg/m^3 when assigning material.
      parts_json: Optional JSON list of per-part update dicts to update multiple
        parts in one call, e.g. `[{"part_id": "JHD", "name": "Housing", "rgb":
        [180, 195, 210], "material_display_name": "6061 Aluminum",
        "density_kg_m3": 2700}]`.
      url: Optional Part Studio URL.
      did: Optional document ID.
      wvmid: Optional workspace ID.
      eid: Optional Part Studio element ID.

    Returns:
      Updated part metadata response (single or batch summary).
    """
    client = self._ensure_client()
    base, r_did, _, r_wid, r_eid = self._resolve_target(
        url=url, did=did, wvm="w", wvmid=wvmid, eid=eid, require_workspace=True
    )

    if parts_json and str(parts_json).strip():
      raw_parts: Any = parts_json
      for _ in range(3):
        if isinstance(raw_parts, str):
          raw_parts = json.loads(raw_parts)
        else:
          break
      if not isinstance(raw_parts, list) or not raw_parts:
        raise ValueError("parts_json must be a non-empty JSON list of dicts.")

      batch_results: list[dict[str, Any]] = []
      available_parts_cache: list[dict[str, str]] | None = None
      succeeded_count = 0
      warning_count = 0
      failed_count = 0

      for idx, raw_item in enumerate(raw_parts):
        if not isinstance(raw_item, Mapping):
          failed_count += 1
          batch_results.append({
              "index": idx,
              "status": "error",
              "error": "Each item in parts_json must be a JSON object.",
          })
          continue
        item_pid = str(
            raw_item.get("part_id") or raw_item.get("partId") or ""
        ).strip()
        if not item_pid:
          failed_count += 1
          batch_results.append({
              "index": idx,
              "status": "error",
              "error": (
                  "Each item in parts_json requires `part_id` (or `partId`)."
              ),
          })
          continue
        item_rgb = raw_item.get("rgb")
        if item_rgb is None:
          item_rgb = raw_item.get("rgb_json")
        if item_rgb is None:
          item_rgb = raw_item.get("color")
        try:
          item_payload = self._build_part_metadata_payload(
              name=str(raw_item.get("name") or ""),
              rgb_raw=item_rgb if item_rgb is not None else "",
              opacity=int(raw_item.get("opacity", opacity)),
              part_number=str(
                  raw_item.get("part_number")
                  or raw_item.get("partNumber")
                  or ""
              ),
              description=str(raw_item.get("description") or ""),
              material_display_name=str(
                  raw_item.get("material_display_name")
                  or raw_item.get("material")
                  or ""
              ),
              density_kg_m3=float(
                  raw_item.get("density_kg_m3")
                  or raw_item.get("density")
                  or 0.0
              ),
          )
          enc_pid = urllib.parse.quote(item_pid, safe="")
          res = client.request(
              "POST",
              f"/api/v6/parts/d/{r_did}/w/{r_wid}/e/{r_eid}/partid/{enc_pid}/"
              "metadata",
              body=item_payload,
              base_url_override=base,
          )
          applied_fields, unapplied_fields, mat_persisted, warn_msg = (
              self._evaluate_part_metadata_update_response(item_payload, res)
          )
          if unapplied_fields:
            warning_count += 1
          else:
            succeeded_count += 1
          item_entry: dict[str, Any] = {
              "index": idx,
              "status": "warning" if unapplied_fields else "ok",
              "part_id": item_pid,
              "updated_fields": applied_fields,
              "response": res,
          }
          if unapplied_fields:
            item_entry["unapplied_fields"] = unapplied_fields
            item_entry["material_persisted"] = mat_persisted
            item_entry["warning"] = warn_msg
          batch_results.append(item_entry)
        except OnshapeApiError as err:
          failed_count += 1
          err_entry: dict[str, Any] = {
              "index": idx,
              "status": "error",
              "part_id": item_pid,
              "error": str(err),
          }
          if err.status_code == 404:
            if available_parts_cache is None:
              available_parts_cache = self._fetch_available_parts(
                  client, base, r_did, r_wid, r_eid
              )
            err_entry["error_code"] = "stale_part_id"
            err_entry["available_parts"] = available_parts_cache
          batch_results.append(err_entry)
        except ValueError as err:
          failed_count += 1
          batch_results.append({
              "index": idx,
              "status": "error",
              "part_id": item_pid,
              "error": str(err),
          })

      if failed_count == 0 and warning_count == 0:
        batch_status = "ok"
      elif succeeded_count == 0 and warning_count == 0:
        batch_status = "error"
      else:
        batch_status = "warning"
      out: dict[str, Any] = {
          "status": batch_status,
          "batch_count": len(raw_parts),
          "updated_count": succeeded_count + warning_count,
          "failed_count": failed_count,
          "results": batch_results,
          **self._quota_meta(),
      }
      if warning_count > 0:
        out["warning_count"] = warning_count
        out["warning"] = (
            f"{warning_count} batch item(s) had unpersisted 'material'"
            " updates; inspect `results` and verify with"
            " `onshape_inspect_brep_and_metadata`."
        )
      if available_parts_cache is not None:
        out["available_parts"] = available_parts_cache
      return out

    clean_pid = part_id.strip()
    if not clean_pid:
      raise ValueError(
          "Provide `part_id` for a single part or `parts_json` for batch "
          "metadata updates."
      )
    payload = self._build_part_metadata_payload(
        name=name,
        rgb_raw=rgb_json,
        opacity=opacity,
        part_number=part_number,
        description=description,
        material_display_name=material_display_name,
        density_kg_m3=density_kg_m3,
    )
    enc_pid = urllib.parse.quote(clean_pid, safe="")
    try:
      res = client.request(
          "POST",
          f"/api/v6/parts/d/{r_did}/w/{r_wid}/e/{r_eid}/partid/{enc_pid}/"
          "metadata",
          body=payload,
          base_url_override=base,
      )
    except OnshapeApiError as err:
      if err.status_code == 404:
        available = self._fetch_available_parts(
            client, base, r_did, r_wid, r_eid
        )
        return {
            "status": "error",
            "error_code": "stale_part_id",
            "part_id": clean_pid,
            "error": (
                f"Part ID {clean_pid!r} not found in element {r_eid!r} "
                "(HTTP 404). Part IDs can change after feature edits; select "
                "a valid `partId` from `available_parts` and retry."
            ),
            "available_parts": available,
            "did": r_did,
            "wvmid": r_wid,
            "eid": r_eid,
            **self._quota_meta(),
        }
      raise
    applied_fields, unapplied_fields, mat_persisted, warn_msg = (
        self._evaluate_part_metadata_update_response(payload, res)
    )
    out_single: dict[str, Any] = {
        "status": "warning" if unapplied_fields else "ok",
        "part_id": clean_pid,
        "updated_fields": applied_fields,
        "response": res,
        **self._quota_meta(),
    }
    if unapplied_fields:
      out_single["unapplied_fields"] = unapplied_fields
      out_single["material_persisted"] = mat_persisted
      out_single["warning"] = warn_msg
    return out_single

  def onshape_assembly_inspect_and_edit(
      self,
      action: str = "inspect",
      url: str = "",
      did: str = "",
      wvm: str = "",
      wvmid: str = "",
      eid: str = "",
      params_json: str = "{}",
  ) -> dict[str, Any]:
    """Inspects or edits an Onshape Assembly or Standard Content catalog/metadata.

    Args:
      action: One of `'inspect'`, `'insert_instance'`, `'insert_instances'`,
        `'transform_occurrences'`, `'add_mate'`, `'add_mate_group'`,
        `'delete_instances'`, `'list_standard_content'`,
        `'get_standard_content_parameters'`, `'get_standard_content_metadata'`,
        or `'set_standard_content_metadata'`.
      url: Optional Assembly URL.
      did: Optional document ID (assembly or standard content document ID).
      wvm: Optional `'w'`|`'v'`|`'m'`.
      wvmid: Optional workspace/version ID.
      eid: Optional Assembly element ID.
      params_json: Action-specific JSON object (or list for `insert_instances`):
        - `insert_instance`: `{"element_id": "...", "part_id": "",
        "is_assembly": false, "is_whole_part_studio": true}` (inserts Standard
        Content parts via `document_id`, `version_id`, `element_id`, `part_id`,
        and `configuration` matching `BTAssemblyInstanceDefinitionParams`;
        accepts snake_case and camelCase). - `insert_instances`: `{"instances":
        [{"element_id": "...", ...}, ...]}` (or a JSON list directly) to insert
        multiple instances in one call. - `transform_occurrences`:
        `{"occurrence_path": ["inst_id"], "tx_mm": 0, "ty_mm": 0, "tz_mm": 0,
        "rx_deg": 0, "ry_deg": 0, "rz_deg": 0, "is_relative": true}` -
        `add_mate`: `{"name": "Rev_1", "mate_type": "REVOLUTE", "mc1_fid":
        "...", "mc2_fid": "...", "occ_path1": [], "occ_path2": []}` -
        `add_mate_group`: `{"name": "RigidGroup_1", "occurrence_ids": ["inst_1",
        "inst_2"]}` (or `occurrence_paths` for nested paths). -
        `delete_instances`: `{"instance_ids": ["inst_1"]}` -
        `list_standard_content`: `{"query": "ISO 4762", "limit": 50, "offset":
        0}` (lists available Onshape Standard Content via `GET
        /api/v6/standardcontent/list`). - `get_standard_content_parameters`:
        `{"document_id": "<sc_did>"}` (queries `GET
        /api/v6/standardcontent/d/{did}/parametervalues`). -
        `get_standard_content_metadata`: `{"document_id": "<sc_did>",
        "version_id": "<sc_vid>", "element_id": "<sc_eid>", "part_id":
        "<sc_pid>", "configuration": "...", "company_id": "..."}` (passes
        `companyId`, `configuration`, `linkDocumentId`, `thumbnail` as query
        params on `GET
        /api/{v}/metadata/standardcontent/d/{did}/v/{vid}/e/{eid}/p/{pid}`). -
        `set_standard_content_metadata`: either batch metadata property override
        via `POST /api/{v}/metadata/standardcontent/d/{did}` (`document_id`,
        `version_id`, `element_id`, `part_id`, `properties`, optional
        `company_id`, `configuration`, `link_document_id`,
        `apply_to_all_configs=false`, or pre-built `items`) OR custom parameters
        via `POST /api/{v}/standardcontent/d/{did}/customparameters`
        (`document_id`, `specifiers=[{"parameters": [...], "customParameters":
        [...]}]`, optional `company_id`).

    Returns:
      Structured Assembly or Standard Content inspection/edit result.
    """
    client = self._ensure_client()
    act = (action or "inspect").strip().lower()
    parsed_params = json.loads(params_json) if params_json.strip() else {}
    params: dict[str, Any] = (
        parsed_params if isinstance(parsed_params, dict) else {}
    )
    if act in (
        "list_standard_content",
        "get_standard_content_parameters",
        "get_standard_content_metadata",
        "set_standard_content_metadata",
    ):
      sc_base = (
          (parse_onshape_url(url).get("base_url") if url.strip() else "")
          or self.active_base_url
          or client.base_url
      )
      try:
        return self._execute_standard_content_action(
            client=client,
            act=act,
            base=sc_base,
            fallback_did=did.strip() or self.active_did,
            params=params,
        )
      except OnshapeApiError as err:
        return _attach_api_error_fields(
            {
                "status": "error",
                "action": act,
                "error": str(err),
                **self._quota_meta(),
            },
            err,
        )

    base, r_did, r_wvm, r_wvmid, r_eid = self._resolve_target(
        url=url,
        did=did,
        wvm=wvm,
        wvmid=wvmid,
        eid=eid,
        require_workspace=(act != "inspect"),
    )
    try:
      return self._execute_assembly_action(
          client=client,
          act=act,
          base=base,
          r_did=r_did,
          r_wvm=r_wvm,
          r_wvmid=r_wvmid,
          r_eid=r_eid,
          parsed_params=parsed_params,
          params=params,
      )
    except OnshapeApiError as err:
      return _attach_api_error_fields(
          {
              "status": "error",
              "action": act,
              "error": str(err),
              "did": r_did,
              "wvmid": r_wvmid,
              "eid": r_eid,
              **self._quota_meta(),
          },
          err,
      )

  def _execute_standard_content_action(
      self,
      *,
      client: OnshapeRestClient,
      act: str,
      base: str,
      fallback_did: str,
      params: Mapping[str, Any],
  ) -> dict[str, Any]:
    """Dispatches Onshape Standard Content catalog, parameter, and metadata calls."""
    api_ver = str(
        params.get("api_version") or params.get("apiVersion") or "v6"
    ).strip()
    if not api_ver.startswith("v"):
      api_ver = f"v{api_ver}"
    if not re.fullmatch(r"v\d{1,3}", api_ver):
      raise ValueError(
          f"Invalid Onshape `api_version` {api_ver!r}; expected e.g. 'v6'."
      )

    def _validate_seg(val: str, label: str) -> str:
      cleaned = val.strip()
      if (
          not cleaned
          or cleaned in (".", "..")
          or ".." in cleaned
          or "%" in cleaned
          or "/" in cleaned
          or "\\" in cleaned
          or "?" in cleaned
          or "#" in cleaned
          or any(
              ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in cleaned
          )
      ):
        raise ValueError(f"Invalid Onshape `{label}` path segment: {val!r}.")
      return cleaned

    def _safe_seg(val: str, label: str) -> str:
      return urllib.parse.quote(_validate_seg(val, label), safe="")

    if act == "list_standard_content":
      q_params = (
          dict(params["query_params"])
          if isinstance(params.get("query_params"), Mapping)
          else None
      )
      res = client.request(
          "GET",
          f"/api/{api_ver}/standardcontent/list",
          query_params=q_params,
          base_url_override=base,
      )
      raw_items: list[Any]
      if isinstance(res, list):
        raw_items = res
      elif isinstance(res, Mapping):
        cand = res.get("items") or res.get("standardContent") or []
        raw_items = list(cand) if isinstance(cand, list) else [res]
      else:
        raw_items = []

      query_str = str(params.get("query") or "").strip().lower()
      if query_str:
        filtered = [
            item
            for item in raw_items
            if query_str in json.dumps(
                item, ensure_ascii=False, sort_keys=True
            ).lower()
        ]
      else:
        filtered = raw_items
      limit = max(
          1,
          min(200, _parse_strict_int(params.get("limit"), "limit", default=50)),
      )
      offset = max(
          0, _parse_strict_int(params.get("offset"), "offset", default=0)
      )
      page = filtered[offset : offset + limit]
      return {
          "status": "ok",
          "action": act,
          "query": query_str,
          "total_count": len(raw_items),
          "matched_count": len(filtered),
          "offset": offset,
          "limit": limit,
          "has_more": (offset + len(page)) < len(filtered),
          "items": page,
          **self._quota_meta(),
      }

    sc_did = str(
        params.get("document_id")
        or params.get("documentId")
        or params.get("did")
        or fallback_did
    ).strip()
    if not sc_did:
      raise ValueError(
          f"{act} requires `document_id` (or `did`) of the Standard Content"
          " document."
      )
    sc_did = _safe_seg(sc_did, "document_id")

    if act == "get_standard_content_parameters":
      q_params = (
          dict(params["query_params"])
          if isinstance(params.get("query_params"), Mapping)
          else None
      )
      res = client.request(
          "GET",
          f"/api/{api_ver}/standardcontent/d/{sc_did}/parametervalues",
          query_params=q_params,
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": act,
          "document_id": sc_did,
          "response": res,
          **self._quota_meta(),
      }

    sc_vid = str(
        params.get("version_id")
        or params.get("versionId")
        or params.get("vid")
        or ""
    ).strip()
    sc_eid = str(
        params.get("element_id")
        or params.get("elementId")
        or params.get("eid")
        or ""
    ).strip()
    sc_pid = str(
        params.get("part_id") or params.get("partId") or params.get("pid") or ""
    ).strip()
    company_id_raw = str(
        params.get("company_id") or params.get("companyId") or ""
    ).strip()
    owner_type_raw = str(
        params.get("owner_type")
        or params.get("otype")
        or ("c" if company_id_raw else "")
    ).strip()
    owner_id_raw = str(
        params.get("owner_id") or params.get("oid") or company_id_raw or ""
    ).strip()
    if sc_vid:
      sc_vid = _safe_seg(sc_vid, "version_id")
    if sc_eid:
      sc_eid = _safe_seg(sc_eid, "element_id")
    if sc_pid:
      sc_pid = _safe_seg(sc_pid, "part_id")
    if company_id_raw:
      company_id_raw = _validate_seg(company_id_raw, "company_id")
    if owner_type_raw:
      owner_type_raw = _validate_seg(owner_type_raw, "owner_type")
    if owner_id_raw:
      owner_id_raw = _validate_seg(owner_id_raw, "owner_id")
    owner_type = (
        urllib.parse.quote(owner_type_raw, safe="") if owner_type_raw else ""
    )
    owner_id = urllib.parse.quote(owner_id_raw, safe="") if owner_id_raw else ""
    eff_company_id = company_id_raw or (
        owner_id_raw if owner_type_raw == "c" else ""
    )
    cfg_str = str(params.get("configuration") or "").strip()
    link_did = str(
        params.get("link_document_id")
        or params.get("linkDocumentId")
        or self.active_did
        or ""
    ).strip()

    if act == "get_standard_content_metadata":
      if not (sc_vid and sc_eid and sc_pid):
        raise ValueError(
            "get_standard_content_metadata requires `document_id`,"
            " `version_id`, `element_id`, and `part_id`."
        )
      meta_path = (
          f"/api/{api_ver}/metadata/standardcontent/d/{sc_did}/v/{sc_vid}"
          f"/e/{sc_eid}/p/{sc_pid}"
      )
      q_meta: dict[str, Any] = {}
      if eff_company_id:
        q_meta["companyId"] = eff_company_id
      if cfg_str:
        q_meta["configuration"] = cfg_str
      if link_did:
        q_meta["linkDocumentId"] = link_did
      if "thumbnail" in params and params["thumbnail"] is not None:
        thumb_flag = _parse_strict_bool(params["thumbnail"], "thumbnail")
        q_meta["thumbnail"] = "true" if thumb_flag else "false"
      res = client.request(
          "GET",
          meta_path,
          query_params=q_meta or None,
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": act,
          "document_id": sc_did,
          "version_id": sc_vid,
          "element_id": sc_eid,
          "part_id": sc_pid,
          "response": res,
          **self._quota_meta(),
      }

    if act == "set_standard_content_metadata":
      raw_specifiers = params.get("specifiers")
      custom_params = (
          params.get("custom_parameters")
          if params.get("custom_parameters") is not None
          else params.get("customParameters")
      )
      if raw_specifiers is not None or custom_params is not None:
        cp_body: dict[str, Any]
        if raw_specifiers is not None:
          if (
              not isinstance(raw_specifiers, list)
              or not raw_specifiers
              or not all(isinstance(s, Mapping) for s in raw_specifiers)
          ):
            raise ValueError(
                "`specifiers` must be a non-empty list of"
                ' `{"parameters": [...], "customParameters": [...]}` objects.'
            )
          cp_body = {"specifiers": [dict(s) for s in raw_specifiers]}
        elif isinstance(custom_params, Mapping):
          specs_in_map = custom_params.get("specifiers")
          if (
              not isinstance(specs_in_map, list)
              or not specs_in_map
              or not all(isinstance(s, Mapping) for s in specs_in_map)
          ):
            raise ValueError(
                "`custom_parameters` object must contain a non-empty"
                ' `"specifiers"` list of `{"parameters": [...],'
                ' "customParameters": [...]}` objects.'
            )
          cp_body = dict(custom_params)
        elif isinstance(custom_params, list):
          base_params = params.get("parameters")
          if not isinstance(base_params, list) or not base_params:
            raise ValueError(
                "Passing `custom_parameters` as a list requires a non-empty"
                " `parameters` list to form an Onshape `specifiers` entry:"
                ' `{"specifiers": [{"parameters": [...], "customParameters":'
                " [...]}]}`."
            )
          cp_body = {
              "specifiers": [{
                  "parameters": list(base_params),
                  "customParameters": list(custom_params),
              }]
          }
        else:
          raise ValueError(
              "`specifiers` / `custom_parameters` must match Onshape"
              ' `setCustomParameters` (`{"specifiers": [{"parameters": [...],'
              ' "customParameters": [...]}]}`).'
          )
        q_cp: dict[str, Any] = {}
        if eff_company_id:
          q_cp["companyId"] = eff_company_id
        res = client.request(
            "POST",
            f"/api/{api_ver}/standardcontent/d/{sc_did}/customparameters",
            query_params=q_cp or None,
            body=cp_body,
            base_url_override=base,
        )
        return {
            "status": "ok",
            "action": act,
            "mode": "custom_parameters",
            "document_id": sc_did,
            "request_body": cp_body,
            "response": res,
            **self._quota_meta(),
        }

      raw_meta_items = params.get("items")
      apply_all = _parse_strict_bool(
          params["apply_to_all_configs"]
          if "apply_to_all_configs" in params
          else params.get("applyToAllConfigs", False),
          "apply_to_all_configs",
          default=False,
      )
      if raw_meta_items is not None:
        if (
            not isinstance(raw_meta_items, list)
            or not raw_meta_items
            or not all(isinstance(it, Mapping) for it in raw_meta_items)
        ):
          raise ValueError(
              "`items` must be a non-empty list of"
              ' `{"href": "...", "properties": [...]}` objects.'
          )
        body = {"items": [dict(it) for it in raw_meta_items]}
      else:
        if not (sc_vid and sc_eid and sc_pid):
          raise ValueError(
              "set_standard_content_metadata requires either `specifiers` /"
              " `custom_parameters`, `items`, OR (`document_id`, `version_id`,"
              " `element_id`, `part_id`, and `properties`)."
          )
        raw_props = params.get("properties")
        if not isinstance(raw_props, list) or not raw_props:
          raise ValueError(
              "set_standard_content_metadata requires a non-empty `properties`"
              " list of `{propertyId, value}` dicts."
          )
        if owner_type and owner_id:
          item_href_base = (
              f"{base.rstrip('/')}/api/{api_ver}/metadata/standardcontent"
              f"/d/{sc_did}/v/{sc_vid}/e/{sc_eid}/{owner_type}/{owner_id}"
              f"/p/{sc_pid}"
          )
        else:
          item_href_base = (
              f"{base.rstrip('/')}/api/{api_ver}/metadata/standardcontent"
              f"/d/{sc_did}/v/{sc_vid}/e/{sc_eid}/p/{sc_pid}"
          )
        href_q: list[str] = []
        if cfg_str:
          href_q.append(f"configuration={urllib.parse.quote(cfg_str, safe='')}")
        if link_did:
          href_q.append(
              f"linkDocumentId={urllib.parse.quote(link_did, safe='')}"
          )
        href_q.append(f"applyToAllConfigs={'true' if apply_all else 'false'}")
        item_href = f"{item_href_base}?{'&'.join(href_q)}"
        body = {"items": [{"href": item_href, "properties": list(raw_props)}]}

      post_path = f"/api/{api_ver}/metadata/standardcontent/d/{sc_did}"
      q_post: dict[str, Any] = {}
      if link_did:
        q_post["linkDocumentId"] = link_did
      if eff_company_id:
        q_post["companyId"] = eff_company_id
      res = client.request(
          "POST",
          post_path,
          query_params=q_post or None,
          body=body,
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": act,
          "mode": "metadata_override",
          "document_id": sc_did,
          "version_id": sc_vid,
          "element_id": sc_eid,
          "part_id": sc_pid,
          "apply_to_all_configs": apply_all,
          "request_body": body,
          "response": res,
          **self._quota_meta(),
      }

    raise ValueError(f"Unsupported Standard Content action {act!r}.")

  @staticmethod
  def _extract_assembly_feature_state_map(
      payload: Mapping[str, Any] | None,
  ) -> dict[str, dict[str, Any]]:
    """Extracts `{feature_id: state_dict}` from an Onshape `featureStates` map/list."""
    if not isinstance(payload, Mapping):
      return {}
    raw_states = payload.get("featureStates")
    if not raw_states and isinstance(payload.get("rootAssembly"), Mapping):
      raw_states = payload["rootAssembly"].get("featureStates")
    state_map: dict[str, dict[str, Any]] = {}
    if isinstance(raw_states, dict):
      for k_fid, v_st in raw_states.items():
        if isinstance(v_st, dict):
          state_map[str(k_fid)] = v_st
    elif isinstance(raw_states, list):
      for st_item in raw_states:
        if isinstance(st_item, dict) and st_item.get("key") is not None:
          v_st = st_item.get("value")
          if isinstance(v_st, dict):
            state_map[str(st_item["key"])] = v_st
    return state_map

  @staticmethod
  def _extract_feature_state_msg(state: Mapping[str, Any]) -> str:
    """Extracts human-readable message or notice text from `BTFeatureState`."""
    msg = str(state.get("message") or "").strip()
    if msg:
      return msg
    notices = state.get("notices")
    if isinstance(notices, Sequence) and not isinstance(notices, (str, bytes)):
      parts = [
          str(n.get("message") or "").strip()
          for n in notices
          if isinstance(n, Mapping) and str(n.get("message") or "").strip()
      ]
      if parts:
        return "; ".join(parts)
    return ""

  def _verify_assembly_feature_state(
      self,
      client: OnshapeRestClient,
      base: str,
      r_did: str,
      r_wvm: str,
      r_wvmid: str,
      r_eid: str,
      res: Mapping[str, Any],
      feature_id: str,
  ) -> tuple[str, str]:
    """Reads `featureStatus` from POST response or assembly `/features` lookup."""
    fstate = res.get("featureState")
    if isinstance(fstate, Mapping) and fstate.get("featureStatus"):
      return (
          str(fstate.get("featureStatus") or "").strip(),
          self._extract_feature_state_msg(fstate),
      )
    if feature_id:
      try:
        flist = client.request(
            "GET",
            f"/api/v6/assemblies/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/features",
            query_params={"featureId": feature_id},
            base_url_override=base,
        )
        state_map = self._extract_assembly_feature_state_map(flist)
        st_val = state_map.get(feature_id)
        if isinstance(st_val, Mapping):
          return (
              str(st_val.get("featureStatus") or "").strip(),
              self._extract_feature_state_msg(st_val),
          )
      except OnshapeApiError:
        pass
    return "", ""

  def _build_assembly_feature_result(
      self,
      *,
      client: OnshapeRestClient,
      base: str,
      r_did: str,
      r_wvm: str,
      r_wvmid: str,
      r_eid: str,
      res: Mapping[str, Any],
      base_result: dict[str, Any],
      remediation: str,
      label: str,
  ) -> dict[str, Any]:
    """Attaches Onshape assembly feature solve state and remediation if non-OK."""
    fid = str((res.get("feature") or {}).get("featureId") or "")
    f_status, f_msg = self._verify_assembly_feature_state(
        client, base, r_did, r_wvm, r_wvmid, r_eid, res, fid
    )
    out = {
        **base_result,
        "feature_id": fid,
        "feature_status": f_status or "OK",
        **self._quota_meta(),
    }
    if f_status and f_status not in ("OK", "INFO"):
      out["status"] = "error" if f_status == "ERROR" else "warning"
      out["error"] = (
          f"Onshape created {label} `{fid}` with featureStatus={f_status}"
          + (f": {f_msg}" if f_msg else ".")
      )
      out["feature_message"] = f_msg
      out["remediation"] = remediation
    return out

  def _execute_assembly_action(
      self,
      *,
      client: OnshapeRestClient,
      act: str,
      base: str,
      r_did: str,
      r_wvm: str,
      r_wvmid: str,
      r_eid: str,
      parsed_params: Any,
      params: dict[str, Any],
  ) -> dict[str, Any]:
    """Dispatches a single Onshape assembly inspection or edit action."""
    if act == "inspect":
      asm = client.request(
          "GET",
          f"/api/v6/assemblies/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}",
          query_params={"includeMateFeatures": "true"},
          base_url_override=base,
      )
      root = asm.get("rootAssembly") or {}
      instances = [
          {
              "id": inst.get("id", ""),
              "name": inst.get("name", ""),
              "type": inst.get("type", ""),
              "document_id": inst.get("documentId", ""),
              "document_version": inst.get("documentVersion", ""),
              "element_id": inst.get("elementId", ""),
              "part_id": inst.get("partId", ""),
              "configuration": inst.get("configuration", ""),
              "full_configuration": inst.get("fullConfiguration", ""),
              "is_standard_content": bool(inst.get("isStandardContent", False)),
              "suppressed": bool(inst.get("suppressed", False)),
          }
          for inst in root.get("instances") or []
      ]
      occurrences = [
          {
              "path": occ.get("path", []),
              "fixed": bool(occ.get("fixed", False)),
              "hidden": bool(occ.get("hidden", False)),
              **decompose_transform_m_to_mm(occ.get("transform") or ()),
          }
          for occ in (root.get("occurrences") or [])
      ]
      state_map = self._extract_assembly_feature_state_map(asm)
      mates = []
      for feat in root.get("features") or []:
        if feat.get("featureType") in ("mate", "mateRelation", "mateGroup"):
          m_fid = str(feat.get("id", feat.get("featureId", "")))
          m_entry: dict[str, Any] = {
              "feature_id": m_fid,
              "name": (feat.get("featureData") or {}).get("name", ""),
              "mate_type": (
                  (feat.get("featureData") or {}).get(
                      "mateType", feat.get("featureType", "")
                  )
              ),
              "suppressed": bool(feat.get("suppressed", False)),
          }
          if m_fid in state_map:
            m_entry["feature_status"] = str(
                state_map[m_fid].get("featureStatus", "")
            )
          mates.append(m_entry)
      return {
          "status": "ok",
          "action": "inspect",
          "did": r_did,
          "wvmid": r_wvmid,
          "eid": r_eid,
          "instance_count": len(instances),
          "standard_content_count": sum(
              1 for inst in instances if inst["is_standard_content"]
          ),
          "instances": instances,
          "occurrences": occurrences,
          "mates": mates,
          "ui_url": f"{base}/documents/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}",
          **self._quota_meta(),
      }

    if act == "insert_instance":
      body = _build_insert_instance_body(params, r_did)
      res = client.request(
          "POST",
          f"/api/v6/assemblies/d/{r_did}/w/{r_wvmid}/e/{r_eid}/instances",
          body=body,
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": act,
          "request_body": body,
          "response": res,
          **self._quota_meta(),
      }

    if act == "insert_instances":
      raw_insts = (
          parsed_params
          if isinstance(parsed_params, list)
          else params.get("instances")
      )
      if not isinstance(raw_insts, list) or not raw_insts:
        raise ValueError(
            "insert_instances requires a non-empty `instances` list in "
            "`params_json`."
        )
      bodies: list[dict[str, Any]] = []
      for idx, raw_inst in enumerate(raw_insts):
        if not isinstance(raw_inst, Mapping):
          raise ValueError(
              f"insert_instances item {idx} must be a JSON object."
          )
        bodies.append(_build_insert_instance_body(raw_inst, r_did))

      inserted: list[dict[str, Any]] = []
      for idx, body in enumerate(bodies):
        try:
          res = client.request(
              "POST",
              f"/api/v6/assemblies/d/{r_did}/w/{r_wvmid}/e/{r_eid}/instances",
              body=body,
              base_url_override=base,
          )
          inserted.append({
              "index": idx,
              "status": "ok",
              "request_body": body,
              "response": res,
          })
        except Exception as err:  # pylint: disable=broad-exception-caught
          return _attach_api_error_fields(
              {
                  "status": "error",
                  "action": act,
                  "error": str(err),
                  "failed_index": idx,
                  "inserted_count": len(inserted),
                  "results": inserted,
                  **self._quota_meta(),
              },
              err,
          )
      return {
          "status": "ok",
          "action": act,
          "inserted_count": len(inserted),
          "results": inserted,
          **self._quota_meta(),
      }

    if act == "transform_occurrences":
      occ_path = list(params["occurrence_path"])
      want_mat = create_transform_matrix(
          tx_mm=float(params.get("tx_mm", 0.0)),
          ty_mm=float(params.get("ty_mm", 0.0)),
          tz_mm=float(params.get("tz_mm", 0.0)),
          rx_deg=float(params.get("rx_deg", 0.0)),
          ry_deg=float(params.get("ry_deg", 0.0)),
          rz_deg=float(params.get("rz_deg", 0.0)),
      )
      is_relative = bool(params.get("is_relative", True))
      transform_to_send = want_mat
      # If absolute target pose requested on a subassembly, convert safely to
      # relative transform using exact rigid inverse (avoids HTTP 500 drift).
      if bool(params.get("compute_relative_from_current", False)):
        asm = client.request(
            "GET",
            f"/api/v6/assemblies/d/{r_did}/w/{r_wvmid}/e/{r_eid}",
            base_url_override=base,
        )
        for occ in (asm.get("rootAssembly") or {}).get("occurrences") or []:
          if occ.get("path") == occ_path and len(occ.get("transform") or ()) == 16:
            inv_cur = invert_rigid_transform(occ["transform"])
            transform_to_send = matmul_4x4(want_mat, inv_cur)
            is_relative = True
            break
      res = client.request(
          "POST",
          f"/api/v6/assemblies/d/{r_did}/w/{r_wvmid}/e/{r_eid}/"
          "occurrencetransforms",
          body={
              "isRelative": is_relative,
              "occurrences": [{"path": occ_path}],
              "transform": transform_to_send,
          },
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": act,
          "is_relative": is_relative,
          "occurrence_path": occ_path,
          "response": res,
          **self._quota_meta(),
      }

    if act == "add_mate":
      mate_type = str(params.get("mate_type") or "FASTENED").upper()
      payload = {
          "btType": "BTFeatureDefinitionCall-1406",
          "feature": {
              "btType": "BTMMate-64",
              "featureType": "mate",
              "name": str(params.get("name") or f"Mate_{mate_type}"),
              "suppressed": False,
              "parameters": [
                  {
                      "btType": "BTMParameterEnum-145",
                      "enumName": "Mate type",
                      "parameterId": "mateType",
                      "value": mate_type,
                  },
                  {
                      "btType": "BTMParameterQueryWithOccurrenceList-67",
                      "parameterId": "mateConnectorsQuery",
                      "queries": [
                          {
                              "btType": "BTMFeatureQueryWithOccurrence-157",
                              "featureId": str(params["mc1_fid"]),
                              "path": list(params.get("occ_path1") or ()),
                              "queryData": "",
                          },
                          {
                              "btType": "BTMFeatureQueryWithOccurrence-157",
                              "featureId": str(params["mc2_fid"]),
                              "path": list(params.get("occ_path2") or ()),
                              "queryData": "",
                          },
                      ],
                  },
                  {
                      "btType": "BTMParameterBoolean-144",
                      "parameterId": "limitsEnabled",
                      "value": False,
                  },
              ],
          },
      }
      res = client.request(
          "POST",
          f"/api/v6/assemblies/d/{r_did}/w/{r_wvmid}/e/{r_eid}/features",
          body=payload,
          base_url_override=base,
      )
      return self._build_assembly_feature_result(
          client=client,
          base=base,
          r_did=r_did,
          r_wvm=r_wvm,
          r_wvmid=r_wvmid,
          r_eid=r_eid,
          res=res,
          base_result={
              "status": "ok",
              "action": act,
              "mate_type": mate_type,
          },
          label="assembly mate",
          remediation=(
              "Verify that at least one occurrence is Fixed/grounded, that both"
              " mate connector `featureId`s (`mc1_fid`, `mc2_fid`) belong to"
              " their respective `occ_path` occurrences (check `Standard"
              " Content` / composite parts), or create assembly-level explicit"
              " mate connectors (`BTMMateConnector-66`) / `add_mate_group`."
          ),
      )

    if act == "add_mate_group":
      raw_occs = (
          params.get("occurrence_paths")
          or params.get("occurrence_ids")
          or params.get("occurrences")
          or params.get("instance_ids")
          or []
      )
      occ_paths: list[list[str]] = []
      if isinstance(raw_occs, Sequence) and not isinstance(raw_occs, str):
        for entry in raw_occs:
          if isinstance(entry, str) and entry.strip():
            occ_paths.append([entry.strip()])
          elif isinstance(entry, Mapping):
            p_val = entry.get("path") or entry.get("occurrence")
            if isinstance(p_val, Sequence) and not isinstance(p_val, str):
              clean_p = [str(s).strip() for s in p_val if str(s).strip()]
              if clean_p:
                occ_paths.append(clean_p)
          elif isinstance(entry, Sequence) and not isinstance(entry, str):
            clean_p = [str(s).strip() for s in entry if str(s).strip()]
            if clean_p:
              occ_paths.append(clean_p)
      if len(occ_paths) < 2:
        raise ValueError(
            "add_mate_group requires at least 2 occurrences in "
            "`occurrence_ids` (e.g. `['inst_1', 'inst_2']`) or "
            "`occurrence_paths`."
        )
      group_name = str(params.get("name") or "MateGroup_1")
      payload = {
          "btType": "BTFeatureDefinitionCall-1406",
          "feature": {
              "btType": "BTMMateGroup-65",
              "featureType": "mateGroup",
              "name": group_name,
              "suppressed": False,
              "parameters": [{
                  "btType": "BTMParameterQueryWithOccurrenceList-67",
                  "parameterId": "occurrencesQuery",
                  "queries": [
                      {
                          "btType": "BTMIndividualOccurrenceQuery-626",
                          "path": occ_path,
                      }
                      for occ_path in occ_paths
                  ],
              }],
          },
      }
      res = client.request(
          "POST",
          f"/api/v6/assemblies/d/{r_did}/w/{r_wvmid}/e/{r_eid}/features",
          body=payload,
          base_url_override=base,
      )
      return self._build_assembly_feature_result(
          client=client,
          base=base,
          r_did=r_did,
          r_wvm=r_wvm,
          r_wvmid=r_wvmid,
          r_eid=r_eid,
          res=res,
          base_result={
              "status": "ok",
              "action": act,
              "name": group_name,
              "occurrence_paths": occ_paths,
          },
          label="assembly mate group",
          remediation=(
              "Verify that all `occurrence_paths` exist, are unsuppressed, and"
              " are not over-constrained by conflicting mates."
          ),
      )

    if act == "delete_instances":
      inst_ids = [str(i) for i in (params.get("instance_ids") or ()) if i]
      if not inst_ids:
        raise ValueError("delete_instances requires non-empty `instance_ids`.")
      res = client.request(
          "POST",
          f"/api/v9/assemblies/d/{r_did}/w/{r_wvmid}/e/{r_eid}/modify",
          body={"deleteInstances": inst_ids},
          base_url_override=base,
      )
      return {
          "status": "ok",
          "action": act,
          "deleted_instance_ids": inst_ids,
          "response": res,
          **self._quota_meta(),
      }

    raise ValueError(
        f"Unsupported assembly action {act!r}. Choose: inspect, "
        "insert_instance, insert_instances, transform_occurrences, add_mate, "
        "add_mate_group, delete_instances, list_standard_content, "
        "get_standard_content_parameters, get_standard_content_metadata, "
        "set_standard_content_metadata."
    )

  def onshape_render_shaded_views(
      self,
      views_csv: str = "iso,front,right,top",
      element_kind: str = "partstudios",
      output_dir: str = "",
      prefix: str = "onshape_view",
      width: int = 1000,
      height: int = 800,
      url: str = "",
      did: str = "",
      wvm: str = "",
      wvmid: str = "",
      eid: str = "",
  ) -> dict[str, Any]:
    """Renders multi-angle shaded PNG views of a Part Studio or Assembly.

    Args:
      views_csv: Comma-separated view names (`iso,front,right,top,back,left,bottom`).
      element_kind: `'partstudios'` or `'assemblies'`.
      output_dir: Local folder for PNGs (defaults to session scratch dir).
      prefix: Output filename prefix.
      width: Image width in pixels.
      height: Image height in pixels.
      url: Optional Onshape tab URL.
      did: Optional document ID.
      wvm: Optional `'w'`|`'v'`|`'m'`.
      wvmid: Optional workspace/version ID.
      eid: Optional element ID.

    Returns:
      Mapping of view names to local PNG paths for `read_file` visual checks.
    """
    clean_prefix = _validate_onshape_view_prefix(prefix)
    out_dir = _validate_onshape_output_dir(
        output_dir.strip() or self.scratch_dir
    )
    matrices = _standard_view_matrices()
    requested = [v.strip().lower() for v in views_csv.split(",") if v.strip()]
    view_specs: list[tuple[str, str]] = []
    for vname in requested:
      vmat = matrices.get(vname)
      if not vmat:
        raise ValueError(
            f"Unknown view {vname!r}. Valid: {sorted(matrices.keys())}"
        )
      _validate_onshape_view_output_path(out_dir, clean_prefix, vname)
      view_specs.append((vname, vmat))

    client = self._ensure_client()
    base, r_did, r_wvm, r_wvmid, r_eid = self._resolve_target(
        url=url, did=did, wvm=wvm, wvmid=wvmid, eid=eid
    )
    kind = (
        "assemblies"
        if "assem" in (element_kind or "").strip().lower()
        else "partstudios"
    )
    implicit_eid = not eid.strip() and not (
        url.strip() and parse_onshape_url(url).get("eid")
    )
    if (
        kind == "partstudios"
        and implicit_eid
        and self.active_element_type.strip().upper()
        in ("VARIABLESTUDIO", "FEATURESTUDIO", "BOM", "APPLICATION")
    ):
      fallback_eid = self._resolve_fallback_partstudio_eid(
          client=client,
          base=base,
          did=r_did,
          wvm=r_wvm,
          wvmid=r_wvmid,
          bad_eid=r_eid,
      )
      if fallback_eid:
        r_eid = fallback_eid
    os.makedirs(out_dir, exist_ok=True)

    def _render_one(vspec: tuple[str, str]) -> tuple[str, str]:
      vname, vmat = vspec
      res = client.request(
          "GET",
          f"/api/v6/{kind}/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/shadedviews",
          query_params={
              "viewMatrix": vmat,
              "outputWidth": int(width),
              "outputHeight": int(height),
              "pixelSize": 0,
              "edges": "show",
              "useAntiAliasing": "true",
          },
          base_url_override=base,
      )
      images = res.get("images") or []
      if not images:
        raise OnshapeApiError(f"Onshape returned no image for view {vname!r}.")
      checked_path = _validate_onshape_view_output_path(
          out_dir, clean_prefix, vname
      )
      _write_file_bytes_nofollow(checked_path, base64.b64decode(images[0]))
      return (vname, checked_path)

    saved: dict[str, str] = {}
    if len(view_specs) <= 1:
      for spec_item in view_specs:
        vname, out_path = _render_one(spec_item)
        saved[vname] = out_path
    else:
      max_workers = min(4, len(view_specs))
      with concurrent.futures.ThreadPoolExecutor(
          max_workers=max_workers
      ) as pool:
        futures = [pool.submit(_render_one, spec) for spec in view_specs]
        for fut in futures:
          vname, out_path = fut.result()
          saved[vname] = out_path

    return {
        "status": "ok",
        "element_kind": kind,
        "saved_views": saved,
        "ui_url": f"{base}/documents/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}",
        **self._quota_meta(),
    }

  def onshape_export_cad_and_handoff(
      self,
      export_format: str = "STEP",
      element_kind: str = "partstudios",
      output_path: str = "",
      url: str = "",
      did: str = "",
      wvm: str = "",
      wvmid: str = "",
      eid: str = "",
      poll_timeout_s: float = 120.0,
      translation_id: str = "",
  ) -> dict[str, Any]:
    """Exports Part Studio or Assembly to STEP/STL/PARASOLID/GLTF for handoffs.

    Exports exact B-Rep geometry locally so it can immediately feed
    `calculix_gmsh_run_fea` (solving Onshape's UI-only FEA limitation),
    `blender_studio_render`, SOLIDWORKS, Siemens NX, PTC Creo, or KiCad.

    Args:
      export_format: `'STEP'`, `'STL'`, `'PARASOLID'`, or `'GLTF'`.
      element_kind: `'partstudios'` or `'assemblies'`.
      output_path: Local file destination (auto-named in scratch dir if empty).
      url: Optional Onshape tab URL.
      did: Optional document ID.
      wvm: Optional `'w'`|`'v'`|`'m'`.
      wvmid: Optional workspace/version ID.
      eid: Optional element ID.
      poll_timeout_s: Max seconds to wait for async Onshape translation.
      translation_id: Optional existing Onshape translation ID from a previous
        `status='in_progress'` response to resume polling and download without
        starting a duplicate export job.

    Returns:
      Exported local file path, byte size, and suggested GemCAD handoff tools,
      or `status='in_progress'` with `translation_id` if translation is still
      active when `poll_timeout_s` elapses.
    """
    fmt = (export_format or "STEP").strip().upper()
    ext_map = {
        "STEP": ".step",
        "STL": ".stl",
        "PARASOLID": ".x_t",
        "GLTF": ".glb",
    }
    if fmt not in ext_map:
      raise ValueError(
          f"Unsupported export_format {fmt!r}. Choose: {sorted(ext_map.keys())}"
      )
    allowed_exts = _ONSHAPE_EXPORT_ALLOWED_EXTENSIONS[fmt]
    explicit_dest = ""
    if output_path.strip():
      explicit_dest = _validate_onshape_export_path(
          output_path, allowed_extensions=allowed_exts, format_label=fmt
      )
    client = self._ensure_client()
    base, r_did, r_wvm, r_wvmid, r_eid = self._resolve_target(
        url=url, did=did, wvm=wvm, wvmid=wvmid, eid=eid
    )
    kind = (
        "assemblies"
        if "assem" in (element_kind or "").strip().lower()
        else "partstudios"
    )
    implicit_eid = not eid.strip() and not (
        url.strip() and parse_onshape_url(url).get("eid")
    )
    if (
        kind == "partstudios"
        and implicit_eid
        and self.active_element_type.strip().upper()
        in ("VARIABLESTUDIO", "FEATURESTUDIO", "BOM", "APPLICATION")
    ):
      fallback_eid = self._resolve_fallback_partstudio_eid(
          client=client,
          base=base,
          did=r_did,
          wvm=r_wvm,
          wvmid=r_wvmid,
          bad_eid=r_eid,
      )
      if fallback_eid:
        r_eid = fallback_eid
    dest = explicit_dest or _safe_default_export_dest(
        self.scratch_dir,
        "onshape",
        r_eid,
        ext_map[fmt],
        allowed_extensions=allowed_exts,
        format_label=fmt,
    )
    os.makedirs(os.path.dirname(dest), exist_ok=True)

    # Start or resume asynchronous translation (works uniformly for Part
    # Studios & Assemblies across STEP/STL/PARASOLID/GLTF).
    resume_tid = str(translation_id or "").strip()
    if resume_tid:
      trans_id = resume_tid
      trans = client.request(
          "GET",
          f"/api/v6/translations/{trans_id}",
          base_url_override=base,
      )
    else:
      trans_body: dict[str, Any] = {
          "formatName": fmt,
          "storeInDocument": False,
          "flattenAssemblies": False,
          "includeExportIds": True,
      }
      if fmt == "GLTF":
        # Onshape /translations rejects GLTF exports without a tessellation
        # detail preset ("Invalid GLTF detail parameters were specified.").
        trans_body["resolution"] = "medium"
      trans = client.request(
          "POST",
          f"/api/v6/{kind}/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/translations",
          body=trans_body,
          base_url_override=base,
      )
      trans_id = str(trans.get("id") or "")
    trans = _poll_translation_with_backoff(
        client,
        trans_id,
        trans,
        base_url_override=base,
        poll_timeout_s=float(poll_timeout_s),
    )
    state = str(trans.get("requestState") or "")

    if state == "FAILED":
      raise OnshapeApiError(
          f"Onshape translation {trans_id} failed: "
          f"{trans.get('failureReason', '')}"
      )
    if state != "DONE":
      return {
          "status": "in_progress",
          "ok": True,
          "busy": True,
          "busy_reason": "onshape_translation_active",
          "wait_for_user": False,
          "recommended_poll_after_s": 5,
          "export_format": fmt,
          "output_path": dest,
          "translation_id": trans_id,
          "translation_state": state or "ACTIVE",
          "poll_api_path": f"/api/v6/translations/{trans_id}",
          "next_action": (
              "Re-call onshape_export_cad_and_handoff("
              f"export_format={fmt!r}, translation_id={trans_id!r}, "
              f"output_path={dest!r}) to resume polling and download once DONE."
          ),
          **self._quota_meta(),
      }
    ext_ids = trans.get("resultExternalDataIds") or []
    if not ext_ids:
      raise OnshapeApiError(
          f"Onshape translation {trans_id} completed without external data IDs."
      )
    raw_bytes = client.request(
        "GET",
        f"/api/v6/documents/d/{r_did}/externaldata/{ext_ids[0]}",
        headers={"Accept": "application/octet-stream"},
        timeout=120.0,
        base_url_override=base,
        allow_download_redirect=True,
    )
    if not isinstance(raw_bytes, bytes):
      raw_bytes = str(raw_bytes).encode("utf-8")
    _write_file_bytes_nofollow(dest, raw_bytes)

    return {
        "status": "ok",
        "export_format": fmt,
        "output_path": dest,
        "bytes": len(raw_bytes),
        "translation_id": trans_id,
        "recommended_handoffs": [
            "calculix_gmsh_run_fea (3D structural/thermal/modal/buckling FEA)",
            "blender_studio_render (Cycles hero/cutaway/exploded render)",
            "gemcad_multidisciplinary_artifact_index",
        ],
        **self._quota_meta(),
    }

  def onshape_import_cad(
      self,
      file_path: str,
      translate: bool = True,
      flatten_assemblies: bool = True,
      create_composite: bool = False,
      y_axis_is_up: bool = True,
      poll_timeout_s: float = 0.0,
      url: str = "",
      did: str = "",
      wvmid: str = "",
  ) -> dict[str, Any]:
    """Uploads a local STEP/STL/Parasolid/SOLIDWORKS file into Onshape.

    Args:
      file_path: Local path to `.step`, `.stp`, `.stl`, `.x_t`, `.sldprt`, etc.
      translate: If True, translates upload into a native Onshape Part Studio.
      flatten_assemblies: If True, flattens sub-assemblies into one Part Studio.
      create_composite: If True, collapses multi-body COTS into a composite.
      y_axis_is_up: Set True for Y-up meshes/STEP files.
      poll_timeout_s: Optional seconds > 0 (e.g. 60.0–180.0) to poll async
        translation completion via `_poll_translation_with_backoff` instead of
        polling `/api/v6/translations` manually.
      url: Optional target Onshape document URL.
      did: Optional document ID.
      wvmid: Optional workspace ID.

    Returns:
      Uploaded element metadata and translated Part Studio reference.

    Raises:
      FileNotFoundError: When `file_path` does not exist locally.
      OnshapeApiError: When the upload fails or `poll_timeout_s > 0` observes
        `requestState == 'FAILED'`.
    """
    abs_file = _validate_onshape_import_path(file_path)
    _preflight_onshape_import_file(
        abs_file, max_bytes=_ONSHAPE_IMPORT_MAX_BYTES
    )
    client = self._ensure_client()
    base, r_did, _, r_wid, _ = self._resolve_target(
        url=url,
        did=did,
        wvm="w",
        wvmid=wvmid,
        require_eid=False,
        require_workspace=True,
    )
    res = client.upload_blob_element(
        r_did,
        r_wid,
        abs_file,
        translate=translate,
        flatten_assemblies=flatten_assemblies,
        create_composite=create_composite,
        y_axis_is_up=y_axis_is_up,
        base_url_override=base,
    )
    new_eid = str(res.get("id") or "")
    trans_id = str(res.get("translationId") or "")
    trans_state = str(res.get("translationStatus") or "")
    result_eids: list[str] = []

    if translate and float(poll_timeout_s) > 0.0:
      initial_trans: dict[str, Any] = {}
      if not trans_id:
        trans_list = client.request(
            "GET",
            f"/api/v6/translations/d/{r_did}",
            base_url_override=base,
        )
        items = (
            trans_list.get("items") if isinstance(trans_list, Mapping) else None
        ) or []
        upload_name = str(res.get("name") or os.path.basename(abs_file))
        for item in items:
          if not isinstance(item, Mapping):
            continue
          if (
              new_eid and str(item.get("requestElementId") or "") == new_eid
          ) or str(item.get("name") or "") == upload_name:
            trans_id = str(item.get("id") or "")
            initial_trans = dict(item)
            break
      if trans_id:
        trans = _poll_translation_with_backoff(
            client,
            trans_id,
            initial_trans or {"id": trans_id, "requestState": "ACTIVE"},
            base_url_override=base,
            poll_timeout_s=float(poll_timeout_s),
        )
        trans_state = str(trans.get("requestState") or "")
        if trans_state == "FAILED":
          raise OnshapeApiError(
              f"Onshape import translation {trans_id} failed: "
              f"{trans.get('failureReason', '')}"
          )
        raw_res_eids = trans.get("resultElementIds") or []
        if isinstance(raw_res_eids, list):
          result_eids = [str(e) for e in raw_res_eids if str(e)]

    out: dict[str, Any] = {
        "status": "ok",
        "uploaded_file": abs_file,
        "did": r_did,
        "wvmid": r_wid,
        "element_id": new_eid,
        "name": res.get("name", os.path.basename(abs_file)),
        "note": (
            "If copying an importForeign feature into another Part Studio, "
            "keep this translated backing tab alive so the blob reference "
            "stays healthy."
        ),
        "ui_url": (
            f"{base}/documents/{r_did}/w/{r_wid}/e/{new_eid}" if new_eid else ""
        ),
        **self._quota_meta(),
    }
    if trans_id:
      out["translation_id"] = trans_id
      out["poll_api_path"] = f"/api/v6/translations/{trans_id}"
    if trans_state:
      out["translation_state"] = trans_state
    if result_eids:
      out["result_element_ids"] = result_eids
      out["translated_ui_urls"] = [
          f"{base}/documents/{r_did}/w/{r_wid}/e/{eid_item}"
          for eid_item in result_eids
      ]
    return out

  def onshape_execute_api_or_drawing(
      self,
      mode: str = "raw_api",
      method: str = "GET",
      api_path: str = "",
      query_json: str = "{}",
      body_json: str = "",
      output_path: str = "",
      url: str = "",
      did: str = "",
      wvm: str = "",
      wvmid: str = "",
      eid: str = "",
      translation_id: str = "",
      poll_timeout_s: float = 30.0,
  ) -> dict[str, Any]:
    """Inspects/exports 2D Drawings OR executes any authenticated Onshape REST call.

    Args:
      mode: `'raw_api'`, `'drawing_inspect'`, or `'drawing_export_pdf'`.
      method: HTTP method for `raw_api` (`GET`, `POST`, `PUT`, `DELETE`).
      api_path: API path for `raw_api` (e.g. `'/api/v6/documents'`).
      query_json: Optional JSON dict of query parameters.
      body_json: Optional JSON body string for POST/PUT.
      output_path: Local PDF destination for `drawing_export_pdf`.
      url: Optional Onshape Drawing/Document URL.
      did: Optional document ID.
      wvm: Optional `'w'`|`'v'`|`'m'`.
      wvmid: Optional workspace/version ID.
      eid: Optional Drawing element ID.
      translation_id: Optional existing Onshape translation ID to resume polling
        in `mode='drawing_export_pdf'`.
      poll_timeout_s: Max seconds to wait for async drawing PDF translation
        before returning non-error `status='in_progress'` (default 30s).

    Returns:
      Parsed JSON response, drawing summary, or exported PDF path.
    """
    m_norm = (mode or "raw_api").strip().lower()
    explicit_pdf_dest = ""
    if m_norm == "drawing_export_pdf" and output_path.strip():
      explicit_pdf_dest = _validate_onshape_export_path(
          output_path,
          allowed_extensions=_ONSHAPE_DRAWING_PDF_EXTENSIONS,
          format_label="PDF",
      )
    client = self._ensure_client()

    if m_norm == "drawing_inspect":
      base, r_did, r_wvm, r_wvmid, r_eid = self._resolve_target(
          url=url, did=did, wvm=wvm, wvmid=wvmid, eid=eid
      )
      views = client.request(
          "GET",
          f"/api/v6/drawings/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/views",
          base_url_override=base,
      )
      return {
          "status": "ok",
          "mode": "drawing_inspect",
          "did": r_did,
          "wvmid": r_wvmid,
          "eid": r_eid,
          "views": views,
          "note": (
              "For full ASME Y14.5 / Y14.100 automated dimensioning and GD&T "
              "authoring, see repo/prototypes/gdm/users/gregoryxie/"
              "onshape_mcp."
          ),
          **self._quota_meta(),
      }

    if m_norm == "drawing_export_pdf":
      base, r_did, r_wvm, r_wvmid, r_eid = self._resolve_target(
          url=url, did=did, wvm=wvm, wvmid=wvmid, eid=eid
      )
      dest = explicit_pdf_dest or _safe_default_export_dest(
          self.scratch_dir,
          "onshape_drawing",
          r_eid,
          ".pdf",
          allowed_extensions=_ONSHAPE_DRAWING_PDF_EXTENSIONS,
          format_label="PDF",
      )
      resume_tid = str(translation_id or "").strip()
      if resume_tid:
        trans_id = resume_tid
        trans = client.request(
            "GET",
            f"/api/v6/translations/{trans_id}",
            base_url_override=base,
        )
      else:
        trans = client.request(
            "POST",
            f"/api/v6/drawings/d/{r_did}/{r_wvm}/{r_wvmid}/e/{r_eid}/translations",
            body={"formatName": "PDF", "storeInDocument": False},
            base_url_override=base,
        )
        trans_id = str(trans.get("id") or "")
      trans = _poll_translation_with_backoff(
          client,
          trans_id,
          trans,
          base_url_override=base,
          poll_timeout_s=float(poll_timeout_s),
      )
      state = str(trans.get("requestState") or "")
      if state == "FAILED":
        raise OnshapeApiError(
            f"Drawing PDF translation {trans_id} failed: "
            f"{trans.get('failureReason', '')}"
        )
      if state != "DONE":
        return {
            "status": "in_progress",
            "ok": True,
            "busy": True,
            "busy_reason": "onshape_translation_active",
            "wait_for_user": False,
            "recommended_poll_after_s": 5,
            "mode": "drawing_export_pdf",
            "output_path": dest,
            "translation_id": trans_id,
            "translation_state": state or "ACTIVE",
            "poll_api_path": f"/api/v6/translations/{trans_id}",
            "next_action": (
                "Re-call onshape_execute_api_or_drawing("
                f"mode='drawing_export_pdf', translation_id={trans_id!r}, "
                f"output_path={dest!r}) to resume polling and download once"
                " DONE."
            ),
            **self._quota_meta(),
        }
      ext_ids = trans.get("resultExternalDataIds") or []
      pdf_bytes = client.request(
          "GET",
          f"/api/v6/documents/d/{r_did}/externaldata/{ext_ids[0]}",
          headers={"Accept": "application/octet-stream"},
          base_url_override=base,
          allow_download_redirect=True,
      )
      os.makedirs(os.path.dirname(dest), exist_ok=True)
      pdf_payload = (
          pdf_bytes
          if isinstance(pdf_bytes, bytes)
          else str(pdf_bytes).encode("utf-8")
      )
      _write_file_bytes_nofollow(dest, pdf_payload)
      return {
          "status": "ok",
          "mode": "drawing_export_pdf",
          "output_path": dest,
          "bytes": len(pdf_payload),
          **self._quota_meta(),
      }

    if m_norm == "raw_api":
      if not api_path.strip():
        raise ValueError("`api_path` is required for mode='raw_api'.")
      q_params = json.loads(query_json) if query_json.strip() else None
      body_obj = json.loads(body_json) if body_json.strip() else None
      clean_method = method.upper()
      clean_path = api_path.strip()
      clean_path, q_params, limit_warning = _clamp_raw_api_limit_if_needed(
          clean_method, clean_path, q_params
      )
      try:
        allow_dl_redir = (
            clean_method in ("GET", "HEAD")
            and body_obj is None
            and _is_safe_binary_download_path(clean_path)
        )
        req_kwargs: dict[str, Any] = {
            "query_params": q_params,
            "body": body_obj,
        }
        if allow_dl_redir:
          req_kwargs["allow_download_redirect"] = True
        res = client.request(
            clean_method,
            clean_path,
            **req_kwargs,
        )
      except OnshapeApiError as err:
        if (
            err.status_code == 403
            and clean_method == "DELETE"
            and "/elements" in clean_path.lower()
        ):
          return {
              "status": "error",
              "mode": "raw_api",
              "error_code": "delete_element_forbidden",
              "http_status": 403,
              "api_path": clean_path,
              "error": str(err),
              "remediation": [
                  (
                      "Delete individual features inside the tab via "
                      "`onshape_create_native_features` with "
                      '`{"type": "delete_feature", "feature_id": "..."}`'
                      " instead of deleting the element tab."
                  ),
                  (
                      "Verify your Onshape API key includes the `OAuth2Delete` "
                      "scope (or regenerate an API key with Delete permission)."
                  ),
                  (
                      "Work in an isolated `DEV` branch via "
                      "`onshape_create_or_open_document(action="
                      '"branch_workspace", branch_name="DEV")`.'
                  ),
              ],
              **self._quota_meta(),
          }
        if err.status_code == 400 and not err.remediation:
          err_low = str(err).lower()
          if (
              "/featurescript" in clean_path.lower()
              and "linkedhashmap" in err_low
              and "start_array" in err_low
          ):
            err.remediation = (
                "POST /partstudios/.../featurescript expects `queries` to be a"
                " JSON object `{}` (mapping query names to lists of"
                " deterministic IDs), not an array `[]` — or use"
                " `onshape_eval_or_edit_featurescript`."
            )
          elif "origintype" in err_low and "mate connector" in err_low:
            err.remediation = (
                "Onshape `mateConnector` features require"
                " `enumName='OriginCreationType'` for `originType` (with"
                " `originQuery` / optional `ownerPart`), or use"
                " `onshape_create_native_features` with"
                " `type='mate_connector'`."
            )
        raise
      if isinstance(res, bytes):
        active_fn = getattr(client, "_active_secrets", None)
        active_tokens = tuple(active_fn()) if callable(active_fn) else ()
        max_tok_len = max(
            (len(s.encode("utf-8")) * 3 for s in active_tokens), default=0
        )
        preview_bytes = _redact_bytes(res[: 256 + max_tok_len], active_tokens)[
            :256
        ]
        out_bytes: dict[str, Any] = {
            "status": "ok",
            "mode": "raw_api",
            "bytes_len": len(res),
            "base64_preview": base64.b64encode(preview_bytes).decode("ascii"),
            **self._quota_meta(),
        }
        if limit_warning:
          out_bytes["warning"] = limit_warning
        return out_bytes
      out_raw: dict[str, Any] = {
          "status": "ok",
          "mode": "raw_api",
          "response": res,
          **self._quota_meta(),
      }
      if limit_warning:
        out_raw["warning"] = limit_warning
      if isinstance(res, Mapping):
        feature_state = res.get("featureState")
        if isinstance(feature_state, Mapping):
          feature_status = (
              str(feature_state.get("featureStatus") or "").strip().upper()
          )
          if feature_status in ("ERROR", "WARNING"):
            out_raw["feature_status"] = feature_status
            raw_msgs = (
                feature_state.get("featureMessages")
                or feature_state.get("messages")
                or feature_state.get("message")
            )
            feature_messages: list[str] = []
            if isinstance(raw_msgs, Sequence) and not isinstance(
                raw_msgs, (str, bytes)
            ):
              for msg_item in raw_msgs:
                if isinstance(msg_item, Mapping):
                  text = str(
                      msg_item.get("message")
                      or msg_item.get("statusCode")
                      or msg_item
                  ).strip()
                else:
                  text = str(msg_item).strip()
                if text:
                  feature_messages.append(text)
            elif isinstance(raw_msgs, str) and raw_msgs.strip():
              feature_messages.append(raw_msgs.strip())
            if feature_messages:
              out_raw["feature_messages"] = feature_messages
            msg_suffix = (
                f": {'; '.join(feature_messages[:3])}"
                if feature_messages
                else ""
            )
            feature_warning = (
                f"Onshape feature returned featureStatus={feature_status!r}"
                f"{msg_suffix}. Inspect `response.featureState` before assuming"
                " the feature regenerated cleanly."
            )
            existing_warning = str(out_raw.get("warning") or "").strip()
            out_raw["warning"] = (
                f"{existing_warning} {feature_warning}".strip()
                if existing_warning
                else feature_warning
            )
      return out_raw

    raise ValueError(
        f"Unknown mode {m_norm!r}. Choose: raw_api, drawing_inspect, "
        "drawing_export_pdf."
    )


def build_onshape_customization_spec(
    session: OnshapeStatefulSession,
) -> Any:
  """Builds the 14-tool Antigravity customization spec for `OnshapeStatefulSession`."""
  tools: tuple[Callable[..., Any], ...] = (
      session.onshape_session_info,
      session.onshape_entitlement_audit,
      session.onshape_list_documents_and_elements,
      session.onshape_create_or_open_document,
      session.onshape_manage_variables,
      session.onshape_create_native_features,
      session.onshape_eval_or_edit_featurescript,
      session.onshape_inspect_brep_and_metadata,
      session.onshape_set_material_and_metadata,
      session.onshape_assembly_inspect_and_edit,
      session.onshape_render_shaded_views,
      session.onshape_export_cad_and_handoff,
      session.onshape_import_cad,
      session.onshape_execute_api_or_drawing,
  )
  if types is not None and hasattr(types, "CustomizationSpec"):
    return types.CustomizationSpec(
        provider_name="gemcad_onshape",
        tools=list(tools),
        strict_argument_validation=False,
        function_call_timeout_seconds=_resolve_function_call_timeout_seconds(),
    )
  return _FallbackCustomizationSpec(
      provider_name="gemcad_onshape",
      tools=tools,
  )
