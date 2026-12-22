"""Pure-stdlib Onshape REST client with HMAC-SHA256 / OAuth2 Bearer auth."""

from __future__ import annotations

import base64
from collections.abc import Callable, Mapping, Sequence
import datetime
from email import utils as email_utils
import hashlib
import hmac
import json
import os
import re
import secrets
import string
import sys
import threading
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

# pylint: disable=g-import-not-at-top
if (
    __name__.startswith("_gemcad_dynamic_")
    and "_gemcad_dynamic_onshape_policy" in sys.modules
    and "_gemcad_dynamic_onshape_io" in sys.modules
    and "_gemcad_dynamic_onshape_oauth_store" in sys.modules
    and "_gemcad_dynamic_onshape_oauth" in sys.modules
):
  _policy: Any = sys.modules["_gemcad_dynamic_onshape_policy"]
  _io: Any = sys.modules["_gemcad_dynamic_onshape_io"]
  _oauth_store: Any = sys.modules["_gemcad_dynamic_onshape_oauth_store"]
  _oauth: Any = sys.modules["_gemcad_dynamic_onshape_oauth"]
else:
  try:
    from tool_harness import onshape_io as _io
    from tool_harness import onshape_oauth as _oauth
    from tool_harness import onshape_oauth_store as _oauth_store
    from tool_harness import onshape_policy as _policy
  except ImportError:
    try:
      from tool_harness import onshape_io as _io  # type: ignore[no-redef]
      from tool_harness import onshape_oauth as _oauth  # type: ignore[no-redef]
      from tool_harness import onshape_oauth_store as _oauth_store  # type: ignore[no-redef]
      from tool_harness import onshape_policy as _policy  # type: ignore[no-redef]
    except ImportError:
      import onshape_io as _io  # type: ignore[no-redef]
      import onshape_oauth as _oauth  # type: ignore[no-redef]
      import onshape_oauth_store as _oauth_store  # type: ignore[no-redef]
      import onshape_policy as _policy  # type: ignore[no-redef]
# pylint: enable=g-import-not-at-top

ONSHAPE_OAUTH_PRE_EXPIRY_SKEW_S = _policy.ONSHAPE_OAUTH_PRE_EXPIRY_SKEW_S
OnshapeApiError = _policy.OnshapeApiError
_build_pinned_onshape_opener = _policy._build_pinned_onshape_opener  # pylint: disable=protected-access
_check_onshape_host_policy = _policy._check_onshape_host_policy  # pylint: disable=protected-access
_format_onshape_api_error = _policy._format_onshape_api_error  # pylint: disable=protected-access
_has_control_chars = _policy._has_control_chars  # pylint: disable=protected-access
_open_pinned_http = _policy._open_pinned_http  # pylint: disable=protected-access
_redact_bytes = _policy._redact_bytes  # pylint: disable=protected-access
_redact_payload = _policy._redact_payload  # pylint: disable=protected-access
_scrub_error_text = _policy._scrub_error_text  # pylint: disable=protected-access
_strip_url_query = _policy._strip_url_query  # pylint: disable=protected-access
_validate_and_pin_url = _policy._validate_and_pin_url  # pylint: disable=protected-access
get_credentials_remediation = _policy.get_credentials_remediation
get_default_base_url = _policy.get_default_base_url
is_google_enterprise_host = _policy.is_google_enterprise_host
parse_onshape_api_error_body = _policy.parse_onshape_api_error_body
validate_api_tokens = _policy.validate_api_tokens

_validate_oauth_bearer_token = _oauth_store._validate_oauth_bearer_token  # pylint: disable=protected-access
refresh_onshape_oauth_token = _oauth.refresh_onshape_oauth_token

_get_onshape_import_max_bytes = _io._get_onshape_import_max_bytes  # pylint: disable=protected-access
_preflight_onshape_import_file = _io._preflight_onshape_import_file  # pylint: disable=protected-access
_read_file_bytes_nofollow = _io._read_file_bytes_nofollow  # pylint: disable=protected-access
_validate_onshape_import_path = _io._validate_onshape_import_path  # pylint: disable=protected-access


_ONSHAPE_DOCS_MAX_LIMIT = 20
_ONSHAPE_RAW_API_LIMIT_20_PATH_RE = re.compile(
    r"(?:^|/)(?:translations(?:/|$)|documents/?$)",
    re.IGNORECASE,
)


def _clamp_raw_api_limit_if_needed(
    method: str,
    api_path: str,
    query_params: Any,
) -> tuple[str, Any, str]:
  """Clamps `limit > 20` on Onshape GET endpoints capped at 20 items."""
  if method.strip().upper() != "GET":
    return api_path, query_params, ""
  try:
    split = urllib.parse.urlsplit(api_path)
  except ValueError:
    return api_path, query_params, ""
  if not _ONSHAPE_RAW_API_LIMIT_20_PATH_RE.search(split.path):
    return api_path, query_params, ""

  clamped_from: int | None = None
  out_params = query_params
  if isinstance(query_params, Mapping) and "limit" in query_params:
    raw_limit = query_params["limit"]
    if not isinstance(raw_limit, bool):
      try:
        parsed_limit = int(raw_limit)
      except (TypeError, ValueError):
        parsed_limit = None
      if parsed_limit is not None and parsed_limit > _ONSHAPE_DOCS_MAX_LIMIT:
        clamped_from = parsed_limit
        out_params = dict(query_params)
        out_params["limit"] = _ONSHAPE_DOCS_MAX_LIMIT

  out_path = api_path
  if split.query:
    pairs = urllib.parse.parse_qsl(split.query, keep_blank_values=True)
    updated_pairs: list[tuple[str, str]] = []
    query_changed = False
    for key, val in pairs:
      if key == "limit":
        try:
          parsed_inline = int(val)
        except ValueError:
          parsed_inline = None
        if (
            parsed_inline is not None
            and parsed_inline > _ONSHAPE_DOCS_MAX_LIMIT
        ):
          if clamped_from is None:
            clamped_from = parsed_inline
          val = str(_ONSHAPE_DOCS_MAX_LIMIT)
          query_changed = True
      updated_pairs.append((key, val))
    if query_changed:
      out_path = urllib.parse.urlunsplit((
          split.scheme,
          split.netloc,
          split.path,
          urllib.parse.urlencode(updated_pairs),
          split.fragment,
      ))

  if clamped_from is None:
    return out_path, out_params, ""
  warning = (
      f"Clamped query parameter `limit` from {clamped_from} to"
      f" {_ONSHAPE_DOCS_MAX_LIMIT} (Onshape API maximum for {split.path!r});"
      " paginate with `offset` if additional items exist."
  )
  return out_path, out_params, warning


_TRANSLATION_POLL_BACKOFF_S: tuple[float, ...] = (1.0, 1.5, 2.25, 3.5, 5.0)


def _safe_path_segment(val: str, label: str) -> str:
  """Validates and URL-encodes a strict Onshape REST path segment."""
  cleaned = str(val or "").strip()
  if (
      not cleaned
      or cleaned in (".", "..")
      or ".." in cleaned
      or "%" in cleaned
      or "/" in cleaned
      or "\\" in cleaned
      or "?" in cleaned
      or "#" in cleaned
      or any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in cleaned)
  ):
    raise ValueError(f"Invalid Onshape `{label}` path segment: {val!r}.")
  return urllib.parse.quote(cleaned, safe="")


def _delete_element_403_remediation(path: str = "") -> str:
  """Returns actionable remediation guidance for HTTP 403 on DELETE /elements."""
  del path
  return (
      "Remediation: (1) Remove individual features inside the tab via "
      "`onshape_create_native_features` with "
      '`{"type": "delete_feature", "feature_id": "..."}` instead of '
      "deleting the whole tab; (2) verify your Onshape API key includes the "
      "`OAuth2Delete` scope (regenerate at "
      "`https://<tenant>.onshape.com/user/developer/apiKeys` with Delete "
      "permission if needed); or (3) branch a `DEV` workspace via "
      '`onshape_create_or_open_document(action="branch_workspace", '
      'branch_name="DEV")`.'
  )


class OnshapeRestClient:
  """Pure-stdlib Onshape REST client with HMAC/OAuth2 Bearer & 307 re-sign."""

  def __init__(
      self,
      *,
      access_key: str = "",
      secret_key: str = "",
      base_url: str = "",
      allow_public_onshape: bool = False,
      auth_mode: str = "",
      oauth_access_token: str = "",
      oauth_refresh_token: str = "",
      oauth_expires_at: float = 0.0,
      oauth_client_id: str = "",
      oauth_client_secret: str = "",
      oauth_token_url: str = "",
      oauth_path: str = "",
      oauth_pre_expiry_skew_s: float = ONSHAPE_OAUTH_PRE_EXPIRY_SKEW_S,
      resolve_host_fn: Callable[[str, int], list[str]] | None = None,
      opener: Any = None,
      _allow_loopback_for_testing: bool = False,
  ) -> None:
    resolved_mode = (auth_mode or "").strip().lower()
    if not resolved_mode:
      if (access_key or "").strip() or (secret_key or "").strip():
        resolved_mode = "hmac"
      elif (oauth_access_token or "").strip() or (
          oauth_refresh_token or ""
      ).strip():
        resolved_mode = "oauth2"
      else:
        resolved_mode = "hmac"

    self.auth_mode = resolved_mode
    self.access_key = ""
    self.secret_key = ""
    self._oauth_access_token = ""
    self._oauth_refresh_token = ""
    self._oauth_expires_at = float(oauth_expires_at or 0.0)
    self._oauth_client_id = (oauth_client_id or "").strip()
    self._oauth_client_secret = (oauth_client_secret or "").strip()
    self._oauth_token_url = (oauth_token_url or "").strip()
    self._oauth_path = (oauth_path or "").strip()
    self._oauth_pre_expiry_skew_s = max(0.0, float(oauth_pre_expiry_skew_s))

    if self.auth_mode == "oauth2":
      if (oauth_access_token or "").strip():
        self._oauth_access_token = _validate_oauth_bearer_token(
            oauth_access_token, label="access_token"
        )
      if (oauth_refresh_token or "").strip():
        self._oauth_refresh_token = _validate_oauth_bearer_token(
            oauth_refresh_token, label="refresh_token"
        )
      if not self._oauth_access_token and not self._oauth_refresh_token:
        raise ValueError(
            "Missing Onshape OAuth2 credentials (`oauth_access_token` or "
            "`oauth_refresh_token`)."
        )
    elif self.auth_mode == "hmac":
      self.access_key, self.secret_key = validate_api_tokens(
          access_key, secret_key
      )
    else:
      raise ValueError(
          f"Unsupported Onshape auth_mode {auth_mode!r}. Expected 'hmac' or "
          "'oauth2'."
      )

    self.base_url = (base_url or get_default_base_url()).strip().rstrip("/")
    self.allow_public_onshape = bool(allow_public_onshape)
    self.api_call_count = 0
    self._lock = threading.Lock()
    self._refresh_lock = threading.Lock()
    self._resolve_host_fn = resolve_host_fn
    self._allow_loopback_for_testing = bool(_allow_loopback_for_testing)
    self._check_host_policy(self.base_url, require_base_only=True)
    self._opener = (
        opener if opener is not None else _build_pinned_onshape_opener()
    )

  def _active_secrets(
      self, extra_secrets: Sequence[str] = ()
  ) -> tuple[str, ...]:
    """Returns non-empty active credentials for output and error redaction."""
    return tuple(
        dict.fromkeys(
            tok
            for item in (
                self.access_key,
                self.secret_key,
                self._oauth_access_token,
                self._oauth_refresh_token,
                self._oauth_client_secret,
                *extra_secrets,
            )
            if (tok := str(item or "").strip())
        )
    )

  @property
  def oauth_expires_at(self) -> float:
    """Epoch timestamp when the active OAuth2 access token expires."""
    return self._oauth_expires_at

  @property
  def oauth_expires_in_s(self) -> int | None:
    """Seconds until OAuth2 token expiry, or None when unknown/HMAC."""
    if self.auth_mode != "oauth2" or self._oauth_expires_at <= 0.0:
      return None
    return int(round(self._oauth_expires_at - time.time()))

  def _check_host_policy(
      self, url_or_base: str, *, require_base_only: bool = False
  ) -> None:
    _check_onshape_host_policy(
        url_or_base,
        allow_public_onshape=self.allow_public_onshape,
        allow_loopback=self._allow_loopback_for_testing,
        require_base_only=require_base_only,
    )

  def _maybe_refresh_oauth_token(
      self, *, force: bool = False, failed_token: str = ""
  ) -> bool:
    """Refreshes the OAuth2 access token if expired/near-expiry or forced."""
    if self.auth_mode != "oauth2" or not self._oauth_refresh_token:
      return False
    with self._refresh_lock:
      if (
          force
          and failed_token
          and self._oauth_access_token
          and self._oauth_access_token != failed_token
      ):
        return True
      now = time.time()
      needs_refresh = (
          force
          or not self._oauth_access_token
          or (
              self._oauth_expires_at > 0.0
              and now >= (
                  self._oauth_expires_at - self._oauth_pre_expiry_skew_s
              )
          )
      )
      if not needs_refresh:
        return False
      refreshed = refresh_onshape_oauth_token(
          base_url=self.base_url,
          refresh_token=self._oauth_refresh_token,
          client_id=self._oauth_client_id,
          client_secret=self._oauth_client_secret,
          token_url=self._oauth_token_url,
          oauth_path=self._oauth_path,
          allow_public_onshape=self.allow_public_onshape,
          _allow_loopback_for_testing=self._allow_loopback_for_testing,
          _resolve_host_fn=self._resolve_host_fn,
      )
      self._oauth_access_token = str(refreshed["access_token"])
      if refreshed.get("refresh_token"):
        self._oauth_refresh_token = str(refreshed["refresh_token"])
      self._oauth_expires_at = float(refreshed.get("expires_at") or 0.0)
      return True

  @staticmethod
  def _make_nonce(length: int = 25) -> str:
    alphabet = string.ascii_lowercase + string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))

  def make_auth_headers(
      self,
      method: str,
      path: str,
      query_params: Mapping[str, Any] | str | None = None,
      content_type: str = "application/json",
      accept: str = "application/vnd.onshape.v2+json;charset=UTF-8;qs=0.2",
  ) -> dict[str, str]:
    """Builds Onshape HMAC-SHA256 or OAuth2 Bearer authentication headers."""
    if self.auth_mode == "oauth2":
      return {
          "Content-Type": content_type,
          "Authorization": f"Bearer {self._oauth_access_token}",
          "User-Agent": "GemCAD-OnshapeAdapter/1.0",
          "Accept": accept,
      }

    method_upper = method.upper()
    date_str = email_utils.format_datetime(
        datetime.datetime.now(datetime.timezone.utc), usegmt=True
    )
    nonce = self._make_nonce()

    if isinstance(query_params, str):
      query_str = query_params
    elif query_params:
      query_str = urllib.parse.urlencode(query_params)
    else:
      query_str = ""

    hmac_str = (
        f"{method_upper}\n{nonce}\n{date_str}\n{content_type}\n"
        f"{path}\n{query_str}\n"
    ).lower()
    signature = base64.b64encode(
        hmac.new(
            self.secret_key.encode("utf-8"),
            hmac_str.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).digest()
    ).decode("utf-8")

    return {
        "Content-Type": content_type,
        "Date": date_str,
        "On-Nonce": nonce,
        "Authorization": f"On {self.access_key}:HmacSHA256:{signature}",
        "User-Agent": "GemCAD-OnshapeAdapter/1.0",
        "Accept": accept,
    }

  def _send_once(
      self,
      method: str,
      url: str,
      headers: Mapping[str, str],
      data: bytes | None,
      timeout: float,
  ) -> tuple[int, dict[str, str], bytes]:
    """Executes one pinned HTTP request without following redirects."""
    secrets_to_redact = self._active_secrets([
        v
        for k, v in headers.items()
        if k.lower() in ("authorization", "cookie") and v
    ])

    def _bump_count() -> None:
      with self._lock:
        self.api_call_count += 1

    return _open_pinned_http(
        method,
        url,
        headers=headers,
        data=data,
        timeout=timeout,
        opener=self._opener,
        allow_loopback=self._allow_loopback_for_testing,
        resolve_host_fn=self._resolve_host_fn,
        secrets_to_redact=secrets_to_redact,
        on_before_open=_bump_count,
    )

  def _execute_with_redirects(
      self,
      *,
      method: str,
      url: str,
      content_type: str,
      accept: str,
      extra_headers: Mapping[str, str],
      data: bytes | None,
      timeout: float,
      allow_download_redirect: bool = False,
  ) -> tuple[int, dict[str, str], bytes]:
    """Sends one authenticated request and validates up to 3 redirect hops."""
    current_url, current_method, current_data = url, method.upper(), data
    current_content_type, current_extra = content_type, dict(extra_headers)
    try:
      split_initial = urllib.parse.urlsplit(current_url)
    except ValueError as exc:
      raise OnshapeApiError(
          f"Invalid Onshape request URL: {_strip_url_query(current_url)!r}",
          error_code="onshape_invalid_url",
      ) from exc
    req_headers = self.make_auth_headers(
        current_method,
        split_initial.path or "/",
        split_initial.query,
        content_type=current_content_type,
        accept=accept,
    )
    req_headers.update(current_extra)
    status, resp_headers, resp_bytes = self._send_once(
        current_method, current_url, req_headers, current_data, timeout
    )

    redirects = 0
    left_onshape_origin = False
    while status in (301, 302, 303, 307, 308) and redirects < 3:
      raw_location = resp_headers.get("location", "")
      if _has_control_chars(raw_location):
        raise OnshapeApiError(
            "Blocked Onshape redirect containing control characters.",
            error_code="onshape_redirect_blocked",
        )
      location = raw_location.strip()
      if not location:
        break
      try:
        next_url = urllib.parse.urljoin(current_url, location)
        split_next = urllib.parse.urlsplit(next_url)
      except ValueError as exc:
        raise OnshapeApiError(
            "Blocked malformed Onshape redirect URL.",
            error_code="onshape_redirect_blocked",
        ) from exc

      # RFC 9110: 303 -> GET (preserve HEAD); 301/302 POST -> GET; 307/308 keep.
      if status == 303:
        redir_method = "HEAD" if current_method == "HEAD" else "GET"
        redir_data = None
      elif status in (301, 302) and current_method == "POST":
        redir_method, redir_data = "GET", None
      else:
        redir_method, redir_data = current_method, current_data

      is_onshape_target = _check_onshape_host_policy(
          next_url,
          allow_public_onshape=self.allow_public_onshape,
          allow_loopback=self._allow_loopback_for_testing,
          allow_download_hosts=(
              allow_download_redirect and redir_method in ("GET", "HEAD")
          ),
      )
      if not is_onshape_target:
        left_onshape_origin = True
      if left_onshape_origin:
        redir_data = None
      if redir_data is None and current_data is not None:
        current_extra = {
            k: v
            for k, v in current_extra.items()
            if k.lower() != "content-length"
        }
        if current_content_type.lower().startswith("multipart/"):
          current_content_type = "application/json"

      if is_onshape_target and not left_onshape_origin:
        redir_headers = self.make_auth_headers(
            redir_method,
            split_next.path or "/",
            split_next.query,
            content_type=current_content_type,
            accept=accept,
        )
        redir_headers.update(current_extra)
      else:
        redir_headers = {"Accept": accept, "User-Agent": "GemCAD-Onshape/1.0"}
      status, resp_headers, resp_bytes = self._send_once(
          redir_method, next_url, redir_headers, redir_data, timeout
      )
      current_url, current_method, current_data = (
          next_url,
          redir_method,
          redir_data,
      )
      redirects += 1
    return status, resp_headers, resp_bytes

  def request(
      self,
      method: str,
      path: str,
      *,
      query_params: Mapping[str, Any] | None = None,
      body: Any = None,
      headers: Mapping[str, str] | None = None,
      timeout: float = 60.0,
      base_url_override: str = "",
      allow_download_redirect: bool = False,
  ) -> Any:
    """Executes an authenticated Onshape REST request with 307 & 401 refresh."""
    eff_base = (base_url_override or self.base_url).strip().rstrip("/")
    self._check_host_policy(eff_base, require_base_only=True)
    raw_path = str(path or "")
    clean_path = raw_path.strip()
    if (
        _has_control_chars(raw_path)
        or not clean_path
        or "://" in clean_path
        or clean_path.startswith("//")
        or "\\" in clean_path
        or "#" in clean_path
        or any(ch.isspace() for ch in clean_path)
    ):
      raise OnshapeApiError(
          "Invalid Onshape API path: must be a relative path without control"
          " chars, scheme, host override, fragment, whitespace, or backslash.",
          error_code="onshape_invalid_path",
      )
    if not clean_path.startswith("/"):
      clean_path = "/" + clean_path
    try:
      split_path = urllib.parse.urlsplit(clean_path)
    except ValueError as exc:
      raise OnshapeApiError(
          "Invalid Onshape API path syntax.", error_code="onshape_invalid_path"
      ) from exc
    path = split_path.path or "/"
    combined_query = split_path.query
    if query_params and (encoded_q := urllib.parse.urlencode(query_params)):
      combined_query = (
          f"{combined_query}&{encoded_q}" if combined_query else encoded_q
      )

    url = eff_base + path + (f"?{combined_query}" if combined_query else "")
    self._check_host_policy(url)

    content_type = "application/json"
    accept = "application/vnd.onshape.v2+json;charset=UTF-8;qs=0.2"
    extra_headers: dict[str, str] = {}
    extra_header_secrets: list[str] = []
    for key, val in (headers or {}).items():
      low_key = key.lower()
      if low_key == "content-type":
        content_type = val
      elif low_key == "accept":
        accept = val
      else:
        extra_headers[key] = val
        if low_key in ("authorization", "cookie") and val:
          extra_header_secrets.append(val)

    data: bytes | None = None
    if body is not None:
      if isinstance(body, (bytes, bytearray)):
        data = bytes(body)
      elif "json" in content_type.lower() and not isinstance(body, str):
        data = json.dumps(body).encode("utf-8")
      else:
        data = (body if isinstance(body, str) else str(body)).encode("utf-8")

    if self.auth_mode == "oauth2":
      self._maybe_refresh_oauth_token(force=False)

    token_before, refresh_before = (
        self._oauth_access_token,
        self._oauth_refresh_token,
    )
    status, resp_headers, resp_bytes = self._execute_with_redirects(
        method=method,
        url=url,
        content_type=content_type,
        accept=accept,
        extra_headers=extra_headers,
        data=data,
        timeout=timeout,
        allow_download_redirect=allow_download_redirect,
    )

    if (
        status == 401
        and self.auth_mode == "oauth2"
        and self._oauth_refresh_token
        and self._maybe_refresh_oauth_token(
            force=True, failed_token=token_before
        )
    ):
      status, resp_headers, resp_bytes = self._execute_with_redirects(
          method=method,
          url=url,
          content_type=content_type,
          accept=accept,
          extra_headers=extra_headers,
          data=data,
          timeout=timeout,
          allow_download_redirect=allow_download_redirect,
      )

    active_secrets = self._active_secrets(
        (*extra_header_secrets, token_before, refresh_before)
    )
    if status < 200 or status >= 300:
      full_err_text = _scrub_error_text(
          resp_bytes.decode("utf-8", errors="replace"), active_secrets
      )
      err_text = full_err_text[:1200]
      details = _redact_payload(
          parse_onshape_api_error_body(full_err_text, status_code=status),
          active_secrets,
      )
      hint = ""
      if (
          status == 403
          and method.upper() == "DELETE"
          and "/elements" in path.lower()
      ):
        hint = " " + _delete_element_403_remediation(path)
      err_msg = _scrub_error_text(
          _format_onshape_api_error(
              method, _strip_url_query(path), status, err_text, details, hint
          ),
          active_secrets,
      )
      raise OnshapeApiError(
          err_msg,
          status_code=status,
          body=err_text,
          needs_setup=(status == 401),
          remediation=(get_credentials_remediation() if status == 401 else ""),
          api_error_details=details,
      )

    ctype_low = resp_headers.get("content-type", "").lower()
    if "json" in ctype_low or "vnd.onshape" in ctype_low:
      text = resp_bytes.decode("utf-8", errors="replace").strip()
      return _redact_payload(json.loads(text) if text else {}, active_secrets)
    if not resp_bytes and (
        "application/json" in accept.lower() or "vnd.onshape" in accept.lower()
    ):
      return {}
    if (
        (
            ctype_low.startswith("text/")
            or "xml" in ctype_low
            or "javascript" in ctype_low
        )
        and resp_bytes
        and active_secrets
    ):
      return _redact_bytes(resp_bytes, active_secrets)
    return resp_bytes

  def upload_blob_element(
      self,
      did: str,
      wid: str,
      file_path: str,
      *,
      translate: bool = True,
      flatten_assemblies: bool = True,
      create_composite: bool = False,
      allow_faulty_parts: bool = True,
      y_axis_is_up: bool = True,
      base_url_override: str = "",
  ) -> Any:
    """Uploads a local CAD file via multipart HMAC `/api/v6/blobelements`."""
    abs_file = _validate_onshape_import_path(file_path)
    _preflight_onshape_import_file(
        abs_file, max_bytes=_get_onshape_import_max_bytes()
    )
    file_bytes = _read_file_bytes_nofollow(
        abs_file, max_bytes=_get_onshape_import_max_bytes()
    )
    safe_did = _safe_path_segment(did, "did")
    safe_wid = _safe_path_segment(wid, "wid")
    path = f"/api/v6/blobelements/d/{safe_did}/w/{safe_wid}"
    filename = (
        os.path.basename(abs_file)
        .replace('"', "_")
        .replace("\r", "")
        .replace("\n", "")
    )
    boundary = f"----GemCadOnshapeBoundary{self._make_nonce(18)}"
    content_type = f"multipart/form-data; boundary={boundary}"
    fields = {
        "translate": str(translate).lower(),
        "flattenAssemblies": str(flatten_assemblies).lower(),
        "createComposite": str(create_composite).lower(),
        "allowFaultyParts": str(allow_faulty_parts).lower(),
        "yAxisIsUp": str(y_axis_is_up).lower(),
        "encodedFilename": urllib.parse.quote(filename),
    }
    parts: list[bytes] = []
    for key, val in fields.items():
      parts.append(
          (
              f"--{boundary}\r\n"
              f'Content-Disposition: form-data; name="{key}"\r\n\r\n'
              f"{val}\r\n"
          ).encode("utf-8")
      )
    parts.append(
        (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file";'
            f' filename="{filename}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode("utf-8")
    )
    parts.append(file_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    payload = b"".join(parts)
    return self.request(
        "POST",
        path,
        body=payload,
        headers={"Content-Type": content_type},
        timeout=120.0,
        base_url_override=base_url_override,
    )


def _poll_translation_with_backoff(
    client: OnshapeRestClient,
    trans_id: str,
    initial_trans: Mapping[str, Any],
    *,
    base_url_override: str,
    poll_timeout_s: float,
) -> dict[str, Any]:
  """Polls an async Onshape translation using exponential backoff up to 5.0s."""
  trans: dict[str, Any] = dict(initial_trans)
  state = str(trans.get("requestState") or "ACTIVE")
  if float(poll_timeout_s) <= 0.0:
    return trans
  deadline = time.monotonic() + max(0.1, float(poll_timeout_s))
  poll_idx = 0
  while state == "ACTIVE":
    remaining = deadline - time.monotonic()
    if remaining <= 0.0:
      break
    delay = _TRANSLATION_POLL_BACKOFF_S[
        min(poll_idx, len(_TRANSLATION_POLL_BACKOFF_S) - 1)
    ]
    time.sleep(min(delay, remaining))
    poll_idx += 1
    polled = client.request(
        "GET",
        f"/api/v6/translations/{trans_id}",
        base_url_override=base_url_override,
    )
    trans = dict(polled) if isinstance(polled, Mapping) else {}
    state = str(trans.get("requestState") or "")
  return trans


def _attach_oauth_status_fields(
    payload: dict[str, Any],
    info: Mapping[str, Any],
    *,
    client: OnshapeRestClient | None = None,
) -> dict[str, Any]:
  """Attaches sanitized OAuth2 auth status and guidance fields (no secrets)."""
  configured = bool(info.get("configured", False))
  auth_mode = str(info.get("auth_mode") or ("hmac" if configured else "none"))
  payload["auth_mode"] = auth_mode
  payload["oauth_configured"] = bool(info.get("oauth_configured", False))
  payload["oauth_app_configured"] = bool(
      info.get("oauth_app_configured", False)
  )
  expires_in_s = (
      client.oauth_expires_in_s
      if (client is not None and client.auth_mode == "oauth2")
      else info.get("oauth_expires_in_s")
  )
  if expires_in_s is not None:
    payload["oauth_expires_in_s"] = expires_in_s
  if info.get("oauth_configured") or info.get("oauth_expired"):
    payload["oauth_expired"] = bool(info.get("oauth_expired", False))
    payload["oauth_has_refresh_token"] = bool(
        info.get("oauth_has_refresh_token", False)
    )
  if not configured:
    for key in (
        "oauth2_guidance",
        "oauth_authorize_url",
        "oauth_state",
        "oauth_code_challenge",
        "oauth_code_challenge_method",
    ):
      if info.get(key):
        payload[key] = info[key]
  return payload
