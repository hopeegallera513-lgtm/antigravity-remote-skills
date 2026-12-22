# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "earthengine-api>=1.0.0",
#   "google-auth>=2.0.0",
#   "httplib2",
#   "pandas>=2.0.0",
#   "numpy>=1.24.0",
#   "requests",
# ]
# ///
"""Server-side Earth Engine supervised inference on AlphaEarth embeddings."""

from __future__ import annotations

import argparse
import collections
from collections.abc import Iterator, Sequence
import colorsys
from concurrent import futures
import contextlib
import dataclasses
import datetime
import hashlib
import json
import math
import pathlib
import re
import shlex
import socket
import sys
import threading
import time
from typing import Any

import ee
import google.auth
import google.auth.exceptions
import httplib2
import numpy as np
import pandas as pd
import requests

DEFAULT_COLLECTION_ID = "GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL"
BAND_NAMES = [f"A{i:02d}" for i in range(64)]
SAMPLER_SYSTEM_COLS = frozenset({
    "Geometry_ID",
    ".geo",
    "aef_time_start",
    "aef_time_end",
    "latitude",
    "longitude",
    "source_latitude",
    "source_longitude",
    "split",
})
_SAMPLER_SYSTEM_COLS_LOWER = frozenset(c.lower() for c in SAMPLER_SYSTEM_COLS)
SKILL_NAME = "aef-supervised-inference"
DEFAULT_ASSET_FOLDER_NAME = "agy_aef_supervised_inference"
MS_PER_DAY = 86_400_000
MAX_SHARD_ROWS = 5000
MAX_SHARD_BYTES = 6 * 1024 * 1024  # 6 MB per Export.table.toAsset request
MAX_IN_FLIGHT_EXPORTS = 8
_POINT_ROW_EST_BYTES = 680
_POINT_SPLIT_PROP_EST_BYTES = 16
EXPORT_TIMEOUT_SEC = 900
EXPORT_SHARD_TIMEOUT_STEP_SEC = 180
EE_HTTP_CONNECT_TIMEOUT_SEC = 10.0
EE_INIT_READ_TIMEOUT_SEC = 30.0
EE_HTTP_READ_TIMEOUT_SEC = 120.0
EE_HTTP_MAX_RETRIES = 3
_SOCKET_TIMEOUT_LOCK = threading.Lock()
DEFAULT_SEED = 16
SPLIT_RANK_SCALE = 1_000_000
MAX_CACHED_SPLIT_COLS = 16
ASSET_SCHEMA_VERSION = 2
DEFAULT_NUM_TREES = 100
DEFAULT_GTB_SHRINKAGE = 0.05
DEFAULT_GTB_SAMPLING_RATE = 0.7
DEFAULT_GTB_LOSS = "LeastAbsoluteDeviation"
VALID_GTB_LOSSES = ("LeastAbsoluteDeviation", "LeastSquares", "Huber")
DEFAULT_KNN_K = 3
_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_ASCII_IDENT_RE = re.compile(r"^[A-Za-z0-9_]{1,32}$")
_ASSET_SEG_RE = re.compile(r"\A[A-Za-z0-9_-]+\Z")
_ASSET_PROJ_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._:-]*\Z")
_ASSET_USER_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._-]*\Z")
_NON_SPLIT_COLS = frozenset({
    *BAND_NAMES,
    ".geo",
    "latitude",
    "longitude",
    "source_latitude",
    "source_longitude",
    "Geometry_ID",
    "aef_time_start",
    "aef_time_end",
    "_target",
    "_split",
    "_split_rank",
})
_NON_SPLIT_COLS_LOWER = frozenset(c.lower() for c in _NON_SPLIT_COLS)
DEFAULT_CLASSIFICATION_BASE_PALETTE = (
    "#2563eb",
    "#16a34a",
    "#d97706",
    "#dc2626",
    "#0891b2",
    "#9333ea",
    "#ea580c",
    "#0284c7",
    "#db2777",
    "#65a30d",
)
DEFAULT_REGRESSION_PALETTE = (
    "#440154",
    "#3b528b",
    "#21918c",
    "#5ec962",
    "#fde725",
)
DEFAULT_CONFIDENCE_PALETTE = ("#000000", "#ffffff")
_GOLDEN_RATIO_CONJUGATE = 0.618033988749895


def _default_classification_palette(n_classes: int) -> list[str]:
  """Returns a deterministic qualitative hex palette of length n_classes."""
  base = list(DEFAULT_CLASSIFICATION_BASE_PALETTE)
  if n_classes <= len(base):
    return base[: max(0, n_classes)]
  colors = list(base)
  for i in range(len(base), n_classes):
    step = i - len(base)
    h = (step * _GOLDEN_RATIO_CONJUGATE) % 1.0
    s = (0.78, 0.58, 0.88)[step % 3]
    v = (0.88, 0.72)[step % 2]
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    colors.append(
        f"#{int(round(r * 255)):02x}{int(round(g * 255)):02x}{int(round(b * 255)):02x}"
    )
  return colors


class InferenceError(Exception):
  """Validation, disambiguation, or Earth Engine execution error."""


def _clean_id(value: Any, max_len: int = 40) -> str:
  """Sanitizes a string into a bounded ASCII alphanumeric/underscore ID."""
  raw = str(value)
  cleaned = re.sub(
      r"_+",
      "_",
      "".join(c if (c.isascii() and c.isalnum()) else "_" for c in raw),
  ).strip("_")
  if not cleaned:
    cleaned = "item"
  if len(cleaned) <= max_len:
    return cleaned
  digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8]
  prefix = cleaned[: max(1, max_len - 9)].rstrip("_") or "item"
  return f"{prefix}_{digest}"


class _TimeoutHttp:
  """requests.Session-backed httplib2 transport with bounded timeouts."""

  def __init__(
      self,
      timeout: tuple[float, float],
      session: requests.Session | None = None,
  ) -> None:
    self._session = session or requests.Session()
    self.timeout = timeout

  def request(
      self,
      uri: str,
      method: str = "GET",
      body: Any = None,
      headers: dict[str, str] | None = None,
      redirections: int | None = None,
      connection_type: Any = None,
  ) -> tuple[httplib2.Response, bytes]:
    """Executes an HTTP request using requests with httplib2 return semantics."""
    del redirections, connection_type
    try:
      resp = self._session.request(
          method, uri, data=body, headers=headers, timeout=self.timeout
      )
    except requests.exceptions.Timeout as exc:
      raise TimeoutError(exc) from exc
    except (
        requests.exceptions.ConnectionError,
        requests.exceptions.ChunkedEncodingError,
    ) as exc:
      raise ConnectionError(exc) from exc
    resp_headers: dict[str, Any] = dict(resp.headers)
    resp_headers["status"] = str(resp.status_code)
    return httplib2.Response(resp_headers), resp.content

  def close(self) -> None:
    """Closes the underlying requests session."""
    self._session.close()


@contextlib.contextmanager
def _bounded_socket_timeout(timeout_sec: float) -> Iterator[None]:
  """Applies a scoped default socket timeout during auth and EE init."""
  with _SOCKET_TIMEOUT_LOCK:
    prev_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(timeout_sec)
    try:
      yield
    finally:
      socket.setdefaulttimeout(prev_timeout)


def initialize_earth_engine() -> str:
  """Initializes Earth Engine via ADC; requires ee-install-and-authenticate."""
  auth_err = (
      "Earth Engine initialization failed. Read and follow the"
      " 'ee-install-and-authenticate' skill first"
  )
  net_err = (
      "Earth Engine initialization timed out or lost network connectivity;"
      " check your network connection and retry"
  )
  with _bounded_socket_timeout(EE_INIT_READ_TIMEOUT_SEC):
    try:
      creds, default_proj = google.auth.default(
          scopes=["https://www.googleapis.com/auth/earthengine"]
      )
    except (
        TimeoutError,
        ConnectionError,
        google.auth.exceptions.TransportError,
    ) as exc:
      raise InferenceError(f"{net_err}: {exc}") from exc
    except (
        google.auth.exceptions.DefaultCredentialsError,
        google.auth.exceptions.GoogleAuthError,
        OSError,
        ValueError,
    ) as exc:
      raise InferenceError(f"{auth_err}: {exc}") from exc
    project = getattr(creds, "quota_project_id", None) or default_proj
    if not project:
      raise InferenceError(
          "Earth Engine initialization failed: no Cloud quota project"
          " configured. Read and follow the 'ee-install-and-authenticate'"
          " skill first."
      )
    try:
      transport = _TimeoutHttp(
          (EE_HTTP_CONNECT_TIMEOUT_SEC, EE_INIT_READ_TIMEOUT_SEC)
      )
      try:
        ee.data.setMaxRetries(EE_HTTP_MAX_RETRIES)
        ee.Initialize(
            credentials=creds,
            project=project,
            http_transport=transport,
        )
      except BaseException:
        transport.close()
        raise
      transport.timeout = (
          EE_HTTP_CONNECT_TIMEOUT_SEC,
          EE_HTTP_READ_TIMEOUT_SEC,
      )
    except (
        TimeoutError,
        ConnectionError,
        google.auth.exceptions.TransportError,
    ) as exc:
      raise InferenceError(f"{net_err}: {exc}") from exc
    except (
        ee.EEException,
        google.auth.exceptions.DefaultCredentialsError,
        google.auth.exceptions.GoogleAuthError,
        OSError,
        ValueError,
    ) as exc:
      raise InferenceError(f"{auth_err}: {exc}") from exc
  return str(project)


def is_collection_quantized(
    col: Any, collection_id: str = DEFAULT_COLLECTION_ID
) -> bool:
  """Verifies A00-A63 bands and returns True if pixels are int8 [-128, 127]."""
  try:
    info = col.first().getInfo() or {}
  except ee.EEException as exc:
    raise InferenceError(
        f"Failed to inspect bands of collection '{collection_id}': {exc}"
    ) from exc
  bands = {b.get("id"): b.get("data_type", {}) for b in info.get("bands", [])}
  if any(b not in bands for b in BAND_NAMES):
    raise InferenceError(
        f"Collection '{collection_id}' is missing required 64D AlphaEarth"
        " bands A00-A63."
    )
  dtype = bands["A00"]
  return (
      dtype.get("precision") == "int"
      and dtype.get("min") == -128
      and dtype.get("max") == 127
  )


def dequantize_aef_image(image: Any) -> Any:
  """Transforms int8 quantized embeddings [-128, 127] to [-1, 1] float."""
  f = image.toFloat()
  res = f.divide(127.5).pow(2).multiply(f.signum()).updateMask(image.neq(-128))
  return res.copyProperties(image, image.propertyNames())


def format_epochs_summary(epochs: Sequence[tuple[str, str]]) -> str:
  """Formats a concise human-readable summary of collection epochs."""
  if not epochs:
    return "none"
  if len(epochs) <= 12:
    return ", ".join(f"{s}..{e}" for s, e in epochs)
  return (
      f"{epochs[0][0]}..{epochs[0][1]} to {epochs[-1][0]}..{epochs[-1][1]}"
      f" ({len(epochs)} epochs)"
  )


def _iso_to_ms(iso_str: str) -> int:
  """Converts a YYYY-MM-DD ISO date string into UTC epoch milliseconds."""
  return int(
      datetime.datetime.fromisoformat(iso_str)
      .replace(tzinfo=datetime.timezone.utc)
      .timestamp()
      * 1000
  )


def inspect_collection_epochs(
    col: Any,
    collection_id: str = DEFAULT_COLLECTION_ID,
    allow_empty: bool = False,
) -> list[tuple[str, str]]:
  """Introspects paired (start_iso, end_iso) intervals per image from EE."""
  distinct_col = col.distinct(["system:time_start", "system:time_end"]).sort(
      "system:time_start"
  )
  props = ["system:time_start", "system:time_end"]
  reduced = distinct_col.reduceColumns(ee.Reducer.toList(2), props)
  try:
    raw_pairs = reduced.get("list").getInfo() or []
  except ee.EEException as exc:
    raise InferenceError(
        f"Failed to inspect epochs of collection '{collection_id}': {exc}"
    ) from exc
  if not raw_pairs:
    if allow_empty:
      return []
    raise InferenceError(
        f"Collection '{collection_id}' has no valid time pairs."
    )
  utc = datetime.timezone.utc

  def _to_iso(ms: Any) -> str:
    dt = datetime.datetime.fromtimestamp(int(ms) / 1000.0, utc)
    return dt.strftime("%Y-%m-%d")

  valid = [
      p
      for p in raw_pairs
      if len(p) == 2 and p[0] is not None and p[1] is not None
  ]
  return list(dict.fromkeys((_to_iso(p[0]), _to_iso(p[1])) for p in valid))


def _parse_date_bounds(
    start_date: str, end_date: str | None = None
) -> tuple[datetime.date, datetime.date]:
  """Parses and validates ISO start_date and exclusive end_date bounds."""
  try:
    d0 = datetime.date.fromisoformat(str(start_date).strip())
  except ValueError as exc:
    raise InferenceError(
        f"Invalid `--start_date '{start_date}'`; expected YYYY-MM-DD."
    ) from exc
  if not end_date or not str(end_date).strip():
    return d0, d0 + datetime.timedelta(days=1)
  try:
    d1_raw = datetime.date.fromisoformat(str(end_date).strip())
  except ValueError as exc:
    raise InferenceError(
        f"Invalid `--end_date '{end_date}'`; expected YYYY-MM-DD."
    ) from exc
  if d1_raw < d0:
    raise InferenceError(
        f"`--start_date` ({d0}) must be <= `--end_date` ({d1_raw})."
    )
  d1 = d0 + datetime.timedelta(days=1) if d1_raw == d0 else d1_raw
  return d0, d1


def match_epochs_in_window(
    start_date: str,
    end_date: str | None,
    available_epochs: Sequence[tuple[str, str]],
) -> list[tuple[str, str]]:
  """Matches [start_date, end_date) against available collection epochs."""
  d0, d1 = _parse_date_bounds(start_date, end_date)
  overlaps: list[tuple[str, str]] = []
  for ep_s_str, ep_e_str in available_epochs:
    ep_s = datetime.date.fromisoformat(ep_s_str)
    ep_e = datetime.date.fromisoformat(ep_e_str)
    if ep_s < d1 and ep_e > d0:
      overlaps.append((ep_s_str, ep_e_str))
  if not overlaps:
    summary = format_epochs_summary(available_epochs)
    raise InferenceError(
        f"Window [{d0}, {d1}) outside collection epochs ({summary})."
    )
  if len(overlaps) == 1 and (d0.isoformat(), d1.isoformat()) != overlaps[0]:
    matched_str = format_epochs_summary(overlaps)
    print(
        f"[Temporal Alignment]: Requested window [{d0}, {d1}) matched"
        f" enclosing collection epoch: {matched_str}.",
        flush=True,
    )
  return overlaps


def _filter_epoch(col: Any, start_iso: str, end_iso: str) -> Any:
  """Filters col to tiles belonging to the [start_iso, end_iso) epoch."""
  start_ms = _iso_to_ms(start_iso)
  end_ms = _iso_to_ms(end_iso)
  filtered = col.filterDate(start_ms, start_ms + MS_PER_DAY)
  if end_ms > start_ms:
    filtered = filtered.filter(
        ee.Filter.And(
            ee.Filter.gte("system:time_end", end_ms),
            ee.Filter.lt("system:time_end", end_ms + MS_PER_DAY),
        )
    )
  return filtered


def resolve_single_inference_epoch(
    col: Any,
    collection_id: str,
    start_date: str | None,
    end_date: str | None = None,
    geom: Any = None,
) -> tuple[Any, str, str]:
  """Resolves a single collection epoch by interval overlap and filters col."""
  avail = []
  if geom is not None:
    avail = inspect_collection_epochs(
        col.filterBounds(geom), collection_id, allow_empty=True
    )
  if not avail:
    avail = inspect_collection_epochs(col, collection_id)
  if not start_date or not str(start_date).strip():
    summary = format_epochs_summary(avail)
    raise InferenceError(
        f"`--start_date` required. Available epochs: {summary}."
    )
  d0, d1 = _parse_date_bounds(start_date, end_date)
  matched = match_epochs_in_window(start_date, end_date, avail)
  if len(matched) > 1:
    summary = format_epochs_summary(matched)
    raise InferenceError(
        f"Window [{d0}, {d1}) spans {len(matched)} collection epochs"
        f" ({summary}); specify a single epoch."
    )
  ep0, ep1 = matched[0]
  ep_col = _filter_epoch(col, ep0, ep1)
  return ep_col, ep0, ep1


def _validate_wgs84_coords(
    df: pd.DataFrame, label: str = "Input DataFrame"
) -> np.ndarray:
  """Coerces and validates finite WGS84 `longitude`/`latitude` columns."""
  if "longitude" not in df.columns or "latitude" not in df.columns:
    raise InferenceError(f"{label} lacks `longitude`/`latitude` columns.")
  coords = (
      df[["longitude", "latitude"]]
      .apply(pd.to_numeric, errors="coerce")
      .to_numpy(dtype=float)
  )
  if (
      len(coords) == 0
      or not np.isfinite(coords).all()
      or not np.all((coords[:, 0] >= -180.0) & (coords[:, 0] <= 180.0))
      or not np.all((coords[:, 1] >= -90.0) & (coords[:, 1] <= 90.0))
  ):
    raise InferenceError(
        f"{label} `longitude`/`latitude` must contain finite WGS84"
        " coordinates (lon in [-180, 180], lat in [-90, 90])."
    )
  return coords


def load_and_clean_sampler_csv(
    input_csv: str | pathlib.Path, target_col: str | None
) -> pd.DataFrame:
  """Loads aef-vector-sampler CSV, drops unlabeled rows, and checks A00-A63."""
  csv_path = pathlib.Path(input_csv).expanduser()
  if not csv_path.exists() or csv_path.suffix.lower() != ".csv":
    raise InferenceError(f"Expected existing `.csv` file: '{csv_path}'.")
  try:
    df = pd.read_csv(csv_path)
  except (OSError, ValueError, pd.errors.ParserError) as exc:
    raise InferenceError(f"Failed to read CSV '{csv_path}': {exc}") from exc
  if df.empty:
    raise InferenceError(f"Input CSV '{csv_path}' contains 0 rows.")
  if any(b not in df.columns for b in BAND_NAMES):
    raise InferenceError(
        f"CSV '{csv_path.name}' is missing required 64D AlphaEarth embedding"
        " columns A00-A63. Run `aef-vector-sampler` first."
    )
  if "longitude" not in df.columns or "latitude" not in df.columns:
    raise InferenceError(
        f"CSV '{csv_path.name}' lacks `longitude`/`latitude`"
        " coordinate columns from `aef-vector-sampler`."
    )
  candidate_cols = [
      c
      for c in df.columns
      if c not in BAND_NAMES and c.lower() not in _SAMPLER_SYSTEM_COLS_LOWER
  ]
  if not candidate_cols:
    raise InferenceError(
        f"CSV '{csv_path.name}' contains no ground-truth target columns"
        " outside sampler system columns."
    )
  if not target_col or not str(target_col).strip():
    raise InferenceError(
        "`--target_column` required. Candidate target columns:"
        f" {candidate_cols}."
    )
  if target_col not in df.columns:
    raise InferenceError(
        f"Target '{target_col}' not found. Candidate target columns:"
        f" {candidate_cols}."
    )

  total_rows = len(df)
  has_target = df[target_col].notna() & (
      df[target_col].astype(str).str.strip().astype(bool)
  )
  dropped_unlabeled = int((~has_target).sum())
  if dropped_unlabeled > 0:
    pct = dropped_unlabeled / total_rows
    print(
        f"Warning: Dropped {dropped_unlabeled} of {total_rows} row(s)"
        f" ({pct:.1%}) with missing '{target_col}'.",
        file=sys.stderr,
    )
  cleaned = df.loc[has_target].copy().reset_index(drop=True)
  if cleaned.empty:
    raise InferenceError(
        f"0 labeled rows remain for '{target_col}' in '{csv_path.name}'."
    )

  emb = (
      cleaned[BAND_NAMES]
      .apply(pd.to_numeric, errors="coerce")
      .to_numpy(dtype=float)
  )
  if not np.isfinite(emb).all():
    raise InferenceError(
        f"CSV '{csv_path.name}' columns A00-A63 contain NaN or infinite"
        " values; pass a clean CSV extracted via `aef-vector-sampler`."
    )
  row_norms = np.linalg.norm(emb, axis=1)
  if float(np.max(np.abs(emb))) > 1.05 or not np.all(
      (row_norms >= 0.5) & (row_norms <= 1.5)
  ):
    raise InferenceError(
        f"CSV '{csv_path.name}' columns A00-A63 do not have valid unit-norm"
        " float embeddings in [-1, 1] (expected L2 norm ~1.0 from"
        " `aef-vector-sampler`)."
    )
  cleaned[BAND_NAMES] = emb
  cleaned[["longitude", "latitude"]] = _validate_wgs84_coords(
      cleaned, f"CSV '{csv_path.name}' columns"
  )
  return cleaned


def _coerce_code(raw: Any) -> int | str:
  """Normalizes integer-valued codes to `int` and other tokens to stripped `str`."""
  if isinstance(raw, (bool, np.bool_)):
    return str(raw)
  s = str(raw).strip()
  try:
    f = float(s)
    return int(f) if math.isfinite(f) and f.is_integer() else s
  except (ValueError, TypeError):
    return s


def _code_sort_key(code: Any) -> tuple[int, float, str]:
  """Canonical numeric-first sort key `(0, float, '')` else `(1, 0.0, str)`."""
  if not isinstance(code, (bool, np.bool_)):
    try:
      f = float(code)
      if math.isfinite(f):
        return (0, f, "")
    except (ValueError, TypeError):
      pass
  return (1, 0.0, str(code))


def _detect_companion_bijection(
    df: pd.DataFrame, target_col: str
) -> tuple[str | None, dict[Any, Any], bool]:
  """Detects a 1-to-1 `<col>`/`<col>_code` <-> `<col>_name` bijection on `df`."""
  is_name_col = target_col.lower().endswith("_name") and len(target_col) > 5
  if is_name_col:
    stem = target_col[:-5]
    candidates = [stem, f"{stem}_code"]
  elif target_col.lower().endswith("_code") and len(target_col) > 5:
    candidates = [f"{target_col}_name", f"{target_col[:-5]}_name"]
  else:
    candidates = [f"{target_col}_name"]
  lower_map = {c.lower(): c for c in df.columns}
  companion_col = next(
      (
          c if c in df.columns else lower_map[c.lower()]
          for c in candidates
          if c in df.columns or c.lower() in lower_map
      ),
      None,
  )
  if (
      not companion_col
      or companion_col == target_col
      or companion_col.lower() in _SAMPLER_SYSTEM_COLS_LOWER
      or companion_col in BAND_NAMES
      or df[companion_col].isna().any()
  ):
    return None, {}, is_name_col
  comp_strs = df[companion_col].astype(str).str.strip()
  if (
      comp_strs.str.lower()
      .isin({"", "nan", "null", "none", "na", "n/a", "#n/a"})
      .any()
  ):
    return None, {}, is_name_col

  pairs = df[[target_col, companion_col]].drop_duplicates()
  if len(pairs) != df[target_col].nunique(dropna=False):
    return None, {}, is_name_col
  codes_seen: set[int | str] = set()
  names_seen: set[str] = set()
  companion_map: dict[Any, Any] = {}
  for t_val, c_val in zip(pairs[target_col], pairs[companion_col]):
    raw_code = c_val if is_name_col else t_val
    raw_name = t_val if is_name_col else c_val
    code_norm = _coerce_code(raw_code)
    name_norm = str(raw_name).strip()
    if code_norm in codes_seen or name_norm in names_seen:
      return None, {}, is_name_col
    codes_seen.add(code_norm)
    names_seen.add(name_norm)
    companion_map[t_val] = c_val
  return companion_col, companion_map, is_name_col


def encode_target_column(
    df: pd.DataFrame,
    target_col: str,
    task: str,
    palette: Sequence[str] | None = None,
) -> tuple[pd.DataFrame, list[dict[str, Any]], list[str]]:
  """Encodes target_col into df['_target'] (0..K-1 int or float)."""
  work = df.copy()
  if task == "regression":
    num_s = pd.to_numeric(work[target_col], errors="coerce")
    if num_s.isna().any() or not np.isfinite(num_s.to_numpy(float)).all():
      raise InferenceError(
          f"Non-numeric values in '{target_col}' for `--task regression`."
      )
    work["_target"] = num_s.astype(float)
    work.attrs["companion_column"] = None
    return work, [], []
  if task != "classification":
    raise InferenceError(f"Unsupported `--task '{task}'`.")

  companion_col, companion_map, is_name_col = _detect_companion_bijection(
      work, target_col
  )

  def _sort_key_for_val(v: Any) -> tuple[int, float, str]:
    raw_code = companion_map[v] if (companion_map and is_name_col) else v
    return _code_sort_key(_coerce_code(raw_code))

  all_vals = sorted(work[target_col].unique().tolist(), key=_sort_key_for_val)
  counts = work[target_col].value_counts()
  drop_vals = [k for k, v in counts.items() if int(v) < 2]
  drop_set = set(drop_vals)
  singletons = [str(v) for v in all_vals if v in drop_set]
  if singletons:
    msg = (
        f"Warning: Excluded {len(singletons)} singleton class(es) with < 2"
        f" samples in '{target_col}': {singletons}."
    )
    print(msg, file=sys.stderr)
    work = (
        work.loc[~work[target_col].isin(drop_vals)]
        .copy()
        .reset_index(drop=True)
    )

  vals = [v for v in all_vals if v not in drop_set]
  if len(vals) < 2:
    raise InferenceError(
        f"Need >= 2 classes with >= 2 samples in '{target_col}'."
    )
  if palette is None:
    resolved_pal = _default_classification_palette(len(vals))
  elif len(palette) == len(vals):
    resolved_pal = list(palette)
  elif singletons and len(palette) == len(all_vals):
    resolved_pal = [
        palette[i] for i, v in enumerate(all_vals) if v not in drop_set
    ]
  else:
    active_str = ", ".join(f"{i}={v!r}" for i, v in enumerate(vals))
    raise InferenceError(
        f"`--palette` has {len(palette)} colors for {len(vals)} classes"
        f" in '{target_col}'. Pass {len(vals)} colors matching"
        f" sorted active class order: [{active_str}], or omit `--palette`."
    )

  work["_target"] = (
      work[target_col].map({v: i for i, v in enumerate(vals)}).astype(int)
  )
  work.attrs["companion_column"] = companion_col
  classes_meta: list[dict[str, Any]] = []
  for i, v in enumerate(vals):
    if companion_map:
      code = _coerce_code(companion_map[v] if is_name_col else v)
      name = str(v if is_name_col else companion_map[v]).strip()
    else:
      code = _coerce_code(v)
      name = str(code)
    cnt = int((work["_target"] == i).sum())
    classes_meta.append({
        "index": i,
        "code": code,
        "name": name,
        "count": cnt,
        "color": resolved_pal[i],
    })
  return work, classes_meta, singletons


def _split_prop_name(col_name: str) -> str:
  """Maps a CSV split column name to a collision-free EE property identifier."""
  raw = str(col_name).strip()
  if _ASCII_IDENT_RE.fullmatch(raw):
    return f"_split_col_{raw}"
  digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:6]
  return f"_split_col_{_clean_id(raw, max_len=24)}_{digest}"


def _discover_csv_split_columns(
    df: pd.DataFrame, target_col: str | None = None
) -> dict[str, list[str]]:
  """Discovers up to MAX_CACHED_SPLIT_COLS valid 'train'/'test' CSV columns."""
  companion = df.attrs.get("companion_column")
  skip = {c for c in (target_col, companion) if c}
  ordered_cols = [
      *(["split"] if "split" in df.columns else []),
      *(c for c in df.columns if c != "split"),
  ]
  found: dict[str, list[str]] = {}
  for col in ordered_cols:
    if (
        col.lower() in _NON_SPLIT_COLS_LOWER
        or col in skip
        or str(col).startswith("_split_col_")
    ):
      continue
    toks = df[col].fillna("").astype(str).str.strip().str.lower()
    is_tr, is_te = (toks == "train"), (toks == "test")
    if bool(is_tr.any()) and not bool((~(is_tr | is_te)).any()):
      found[str(col)] = np.where(is_tr, "train", "test").tolist()
      if len(found) >= MAX_CACHED_SPLIT_COLS:
        break
  return found


def _compute_stratified_group_ranks(
    df: pd.DataFrame, task: str, seed: int = DEFAULT_SEED
) -> tuple[np.ndarray, bool]:
  """Computes group-stratified integer scores in [0, SPLIT_RANK_SCALE]."""
  rng = np.random.default_rng(seed)
  if "Geometry_ID" in df.columns:
    raw_gid = df["Geometry_ID"].fillna("").astype(str).str.strip()
    fallback = pd.Series(
        [f"__missing_gid_{i}__" for i in range(len(df))], index=df.index
    )
    grps = raw_gid.where(raw_gid != "", fallback)
  else:
    grps = pd.Series(np.arange(len(df)).astype(str), index=df.index)
  dup_gid = bool(grps.nunique() < len(df))
  grp_df = (
      pd.DataFrame({"_grp": grps, "_target": df["_target"]})
      .groupby("_grp", sort=False)
      .first()
      .reset_index()
  )
  if task == "classification" or grp_df["_target"].nunique() <= 1:
    strata = grp_df["_target"].to_numpy()
  else:
    q = min(5, len(grp_df))
    strata = pd.qcut(
        grp_df["_target"], q=q, labels=False, duplicates="drop"
    ).to_numpy()
  rank_map: dict[Any, int] = {}
  strata_iter = (
      dict.fromkeys(strata.tolist())
      if task == "classification"
      else np.unique(strata).tolist()
  )
  for s_val in strata_iter:
    gids = grp_df.loc[strata == s_val, "_grp"].to_numpy()
    m = len(gids)
    perm = rng.permutation(gids) if m >= 2 else gids
    for r, g in enumerate(perm):
      if r == m - 1:
        rank_map[g] = SPLIT_RANK_SCALE
      elif r == 0:
        rank_map[g] = 0
      else:
        rank_map[g] = int(round((r + 0.5) * SPLIT_RANK_SCALE / m))
  return grps.map(rank_map).to_numpy(dtype=int), dup_gid


def assign_train_test_split(
    df: pd.DataFrame,
    task: str,
    split_column: str | None = None,
    test_fraction: float | None = None,
    seed: int = DEFAULT_SEED,
) -> tuple[pd.DataFrame, str, str]:
  """Assigns `_split` and `_split_rank`, returning `(df, method, mode)`."""
  has_col = bool(split_column and str(split_column).strip())
  if has_col == (test_fraction is not None):
    raise InferenceError(
        "Split policy required: pass exactly one of `--split_column` or"
        " `--test_fraction`."
    )
  work = df.copy()
  ranks, dup_gid = _compute_stratified_group_ranks(work, task, seed)
  work["_split_rank"] = ranks
  if has_col:
    assert split_column is not None
    col_name = split_column.strip()
    if col_name not in work.columns:
      raise InferenceError(f"`--split_column '{col_name}'` not in CSV.")
    toks = work[col_name].fillna("").astype(str).str.strip().str.lower()
    is_tr, is_te = (toks == "train"), (toks == "test")
    if not is_tr.any() or (~(is_tr | is_te)).any():
      observed = sorted(
          work[col_name].dropna().astype(str).str.strip().unique().tolist()
      )
      raise InferenceError(
          f"Column '{col_name}' must contain only 'train' and 'test'"
          f" values; found: {observed[:10]}."
      )
    work["_split"] = np.where(is_tr, "train", "test")
    work[_split_prop_name(col_name)] = work["_split"]
    if "Geometry_ID" in work.columns:
      tr_s = (
          work.loc[work["_split"] == "train", "Geometry_ID"]
          .fillna("")
          .astype(str)
          .str.strip()
      )
      te_s = (
          work.loc[work["_split"] == "test", "Geometry_ID"]
          .fillna("")
          .astype(str)
          .str.strip()
      )
      overlap = set(tr_s[tr_s != ""]) & set(te_s[te_s != ""])
      if overlap:
        print(
            f"Warning: `--split_column '{col_name}'` shares {len(overlap)}"
            " Geometry_ID(s) across train and test splits, which can cause"
            " spatial data leakage. Consider assigning all rows of each"
            " Geometry_ID to the same split, or use `--test_fraction` for an"
            " automatic group-aware stratified split.",
            file=sys.stderr,
        )
    tr_k = work.loc[work["_split"] == "train", "_target"].nunique()
    if task == "classification" and tr_k < work["_target"].nunique():
      raise InferenceError(
          f"Every class needs >= 1 'train' row in '{col_name}'."
      )
    full_tr = int((work["_split"] == "test").sum()) == 0
    sfx = "(full_train_resubstitution)" if full_tr else ""
    mode = "resubstitution_train" if full_tr else "held_out_test"
    return work, f"column:{col_name}{sfx}", mode

  frac = float(test_fraction or 0.0)
  if not 0.0 <= frac < 1.0:
    raise InferenceError(
        f"`--test_fraction` must be in [0.0, 1.0); got {frac}."
    )
  if frac == 0.0:
    work["_split"] = "train"
    return work, "full_train_resubstitution", "resubstitution_train"

  thresh = int(round(frac * SPLIT_RANK_SCALE))
  work["_split"] = np.where(ranks < thresh, "test", "train")
  if int((work["_split"] == "test").sum()) == 0:
    raise InferenceError(
        f"Requested `--test_fraction {frac}` produced 0 held-out 'test' rows"
        " (each stratum needs >= 2 samples or distinct `Geometry_ID` groups);"
        " pass `--test_fraction 0` for full-sample training or supply"
        " `--split_column`."
    )
  if task == "classification":
    tr_k = work.loc[work["_split"] == "train", "_target"].nunique()
    if tr_k < work["_target"].nunique():
      raise InferenceError(
          "Stratified group split left >= 1 class with 0 'train' rows (due to"
          " mixed-label `Geometry_ID` groups); adjust `--test_fraction` or"
          " provide `--split_column`."
      )
  p_tr, p_te = int(round((1.0 - frac) * 100)), int(round(frac * 100))
  pfx = "stratified_group" if dup_gid else "stratified"
  return work, f"{pfx}_{p_tr}_{p_te}_seed{seed}", "held_out_test"


def _build_ee_split_filters(
    split_column: str | None,
    test_fraction: float | None,
    eval_mode: str,
) -> tuple[Any, Any]:
  """Builds server-side (train_filter, test_filter) predicates for `fc`."""
  if eval_mode == "resubstitution_train":
    return None, None
  if split_column and str(split_column).strip():
    prop = _split_prop_name(split_column.strip())
    return ee.Filter.eq(prop, "train"), ee.Filter.eq(prop, "test")
  frac = 0.2 if test_fraction is None else float(test_fraction)
  thresh = int(round(frac * SPLIT_RANK_SCALE))
  return (
      ee.Filter.gte("_split_rank", thresh),
      ee.Filter.lt("_split_rank", thresh),
  )


def _collect_split_props(
    df: pd.DataFrame, target_col: str | None = None
) -> dict[str, list[str]]:
  """Collects all `_split_col_*` feature properties packed for `df`."""
  props = {
      _split_prop_name(c): vals
      for c, vals in _discover_csv_split_columns(df, target_col).items()
  }
  for col in sorted(str(c) for c in df.columns):
    if col.startswith("_split_col_") and col not in props:
      props[col] = df[col].astype(str).tolist()
  return props


def _reject_json_constant(token: str) -> Any:
  """Rejects non-standard JSON constants (`NaN`, `Infinity`) in `.geo`."""
  raise ValueError(f"Non-finite JSON constant '{token}' is not allowed")


def _parse_wgs84_lon_lat(
    lon_raw: Any, lat_raw: Any
) -> tuple[float, float] | None:
  """Returns `(lon, lat)` if both are valid WGS84 floats, else None."""
  try:
    lon_v, lat_v = float(lon_raw), float(lat_raw)
  except (TypeError, ValueError):
    return None
  if -180.0 <= lon_v <= 180.0 and -90.0 <= lat_v <= 90.0:
    return lon_v, lat_v
  return None


def _parse_wgs84_2d_point(g_dict: dict[str, Any]) -> tuple[float, float] | None:
  """Returns `(lon, lat)` if `g_dict` is a plain WGS84 2D GeoJSON Point."""
  if g_dict.get("type") != "Point" or not set(g_dict.keys()).issubset(
      {"type", "coordinates"}
  ):
    return None
  coords = g_dict.get("coordinates")
  if not isinstance(coords, list) or len(coords) != 2:
    return None
  return _parse_wgs84_lon_lat(coords[0], coords[1])


def _build_point_shard_fcs(
    chunk_items: Sequence[tuple[int, int, tuple[float, float]]],
    bands_mat: np.ndarray,
    targets: Sequence[float | int],
    ranks: Sequence[int],
    split_keys: Sequence[str],
    split_cols: Sequence[Sequence[str]],
    max_shard_bytes: int,
) -> list[Any]:
  """Encodes a pure WGS84 point chunk into `ee.String.decodeJSON` shards."""
  if not chunk_items:
    return []
  row_positions = [pos for pos, _, _ in chunk_items]
  band_slice = bands_mat[row_positions].tolist()
  rows = [
      [
          coords[0],
          coords[1],
          *b_vals,
          targets[pos],
          ranks[pos],
          *(s_vals[pos] for s_vals in split_cols),
      ]
      for (pos, _, coords), b_vals in zip(chunk_items, band_slice)
  ]
  prop_keys = [*BAND_NAMES, "_target", "_split_rank", *split_keys]

  def _row_to_feature(r: Any) -> Any:
    r_list = ee.List(r)
    return ee.Feature(
        ee.Geometry.Point(r_list.slice(0, 2)),
        ee.Dictionary.fromLists(prop_keys, r_list.slice(2)),
    )

  envelope = min(4096, max(0, max_shard_bytes // 4))
  budget = max(1, max_shard_bytes - envelope)
  pending_chunks: collections.deque[list[list[Any]]] = collections.deque([rows])
  shard_fcs: list[Any] = []
  while pending_chunks:
    chunk = pending_chunks.popleft()
    try:
      payload_json = json.dumps(chunk, separators=(",", ":"), allow_nan=False)
    except ValueError as exc:
      raise InferenceError(
          f"Non-finite numeric value encountered while packing shard: {exc}"
      ) from exc
    wire_bytes = len(json.dumps(payload_json).encode("utf-8"))
    if wire_bytes > budget and len(chunk) > 1:
      mid = len(chunk) // 2
      pending_chunks.appendleft(chunk[mid:])
      pending_chunks.appendleft(chunk[:mid])
      continue
    raw_rows = ee.List(ee.String(payload_json).decodeJSON())
    shard_fcs.append(ee.FeatureCollection(raw_rows.map(_row_to_feature)))
  return shard_fcs


def _estimate_shard_count(
    n_rows: int, tot_bytes: int, row_limit: int, byte_limit: int
) -> int:
  """Estimates balanced shard count for `n_rows` totaling `tot_bytes`."""
  if n_rows <= 0:
    return 0
  return max(
      1,
      math.ceil(n_rows / row_limit),
      math.ceil(tot_bytes / byte_limit),
  )


def _partition_balanced_chunks(
    items: Sequence[tuple[int, int, Any]],
    row_limit: int,
    byte_limit: int,
) -> list[list[tuple[int, int, Any]]]:
  """Partitions `(pos, row_bytes, geom)` items into balanced chunks."""
  if not items:
    return []
  tot_bytes = sum(r_bytes for _, r_bytes, _ in items)
  n_est = _estimate_shard_count(len(items), tot_bytes, row_limit, byte_limit)
  row_cap = min(row_limit, math.ceil(len(items) / n_est))
  chunks: list[list[tuple[int, int, Any]]] = []
  cur: list[tuple[int, int, Any]] = []
  cur_bytes = 0
  for item in items:
    r_bytes = item[1]
    if cur and (len(cur) >= row_cap or cur_bytes + r_bytes > byte_limit):
      chunks.append(cur)
      cur, cur_bytes = [], 0
    cur.append(item)
    cur_bytes += r_bytes
  if cur:
    chunks.append(cur)
  return chunks


def _build_general_shard_fc(
    chunk_items: Sequence[tuple[int, int, Any]],
    bands_mat: np.ndarray,
    targets: Sequence[float | int],
    ranks: Sequence[int],
    split_keys: Sequence[str],
    split_cols: Sequence[Sequence[str]],
) -> Any:
  """Builds a per-feature `ee.FeatureCollection` shard for general `.geo`."""
  row_positions = [pos for pos, _, _ in chunk_items]
  band_slice = bands_mat[row_positions].tolist()
  feats: list[Any] = []
  for (pos, _, geom), b_vals in zip(chunk_items, band_slice):
    props: dict[str, Any] = dict(zip(BAND_NAMES, b_vals))
    props["_target"] = targets[pos]
    props["_split_rank"] = ranks[pos]
    for prop_key, s_vals in zip(split_keys, split_cols):
      props[prop_key] = s_vals[pos]
    feats.append(ee.Feature(geom, props))
  return ee.FeatureCollection(feats)


def pack_dataframe_into_ee_shards(
    df: pd.DataFrame,
    task: str,
    max_shard_bytes: int = MAX_SHARD_BYTES,
    max_shard_rows: int = MAX_SHARD_ROWS,
    target_col: str | None = None,
) -> list[Any]:
  """Packs DataFrame rows into balanced, byte- and row-bounded EE shards."""
  if df.empty:
    return []
  has_geo, is_reg = (".geo" in df.columns), (task == "regression")
  ranks = (
      df["_split_rank"].to_numpy(dtype=int)
      if "_split_rank" in df.columns
      else _compute_stratified_group_ranks(df, task, DEFAULT_SEED)[0]
  )
  ranks_list = ranks.astype(int).tolist()
  split_props = _collect_split_props(df, target_col)
  split_keys = list(split_props.keys())
  split_cols = [split_props[k] for k in split_keys]
  extra_prop_bytes = 32 * len(split_keys)
  point_row_bytes = _POINT_ROW_EST_BYTES + _POINT_SPLIT_PROP_EST_BYTES * len(
      split_keys
  )

  # Keep bands as a contiguous NumPy matrix and slice per shard to bound RAM.
  bands_mat = np.round(df[BAND_NAMES].to_numpy(dtype=float), 6) + 0.0
  if not np.isfinite(bands_mat).all():
    raise InferenceError(
        "Non-finite numeric value encountered in A00-A63 while packing shard."
    )
  targets: list[float | int] = (
      df["_target"].astype(float).tolist()
      if is_reg
      else df["_target"].astype(int).tolist()
  )
  if is_reg and not all(math.isfinite(v) for v in targets):
    raise InferenceError(
        "Non-finite numeric value encountered in `_target` while packing shard."
    )
  lon_vals = df["longitude"].tolist() if "longitude" in df.columns else None
  lat_vals = df["latitude"].tolist() if "latitude" in df.columns else None
  geo_vals = df[".geo"].tolist() if has_geo else None

  # Classify rows into pure WGS84 2D points vs. general .geo geometries.
  point_items: list[tuple[int, int, tuple[float, float]]] = []
  general_items: list[tuple[int, int, Any]] = []
  for pos in range(len(df)):
    raw_geo = geo_vals[pos] if geo_vals is not None else None
    if raw_geo is not None and pd.notna(raw_geo) and str(raw_geo).strip():
      geo_str = str(raw_geo).strip()
      try:
        g_dict = json.loads(geo_str, parse_constant=_reject_json_constant)
        if not isinstance(g_dict, dict):
          raise ValueError("Expected GeoJSON object")
        if g_dict.get("type") in ("Point", "MultiPoint"):
          g_dict.pop("geodesic", None)
        pt_coords = _parse_wgs84_2d_point(g_dict)
        if pt_coords is not None:
          point_items.append((pos, point_row_bytes, pt_coords))
        else:
          geom = ee.Geometry(g_dict)
          gen_bytes = 2850 + extra_prop_bytes + 2 * len(geo_str)
          general_items.append((pos, gen_bytes, geom))
      except (ValueError, TypeError, ee.EEException) as exc:
        raise InferenceError(f"Invalid `.geo` geometry JSON: {exc}") from exc
    else:
      if lon_vals is None or lat_vals is None:
        raise InferenceError(
            "Missing `longitude`/`latitude` columns for rows without `.geo`."
        )
      pt_coords = _parse_wgs84_lon_lat(lon_vals[pos], lat_vals[pos])
      if pt_coords is None:
        raise InferenceError(
            f"Coordinates ({lon_vals[pos]!r}, {lat_vals[pos]!r}) invalid or out"
            " of bounds."
        )
      point_items.append((pos, point_row_bytes, pt_coords))

  row_limit = max(1, int(max_shard_rows))
  byte_limit = max(1, int(max_shard_bytes))

  # For small mixed Point+Polygon datasets (e.g. <= 2k rows), keep all rows in
  # unified per-feature shards only when doing so uses strictly fewer shards.
  if point_items and general_items:
    n_split = _estimate_shard_count(
        len(point_items),
        sum(b for _, b, _ in point_items),
        row_limit,
        byte_limit,
    ) + _estimate_shard_count(
        len(general_items),
        sum(b for _, b, _ in general_items),
        row_limit,
        byte_limit,
    )
    pt_gen_bytes = 2850 + extra_prop_bytes + 56
    unified_tot_bytes = pt_gen_bytes * len(point_items) + sum(
        b for _, b, _ in general_items
    )
    n_unified = _estimate_shard_count(
        len(df), unified_tot_bytes, row_limit, byte_limit
    )
    if n_unified < n_split:
      unified_items: list[tuple[int, int, Any]] = [
          (pos, pt_gen_bytes, ee.Geometry.Point([pt_coords[0], pt_coords[1]]))
          for pos, _, pt_coords in point_items
      ] + list(general_items)
      unified_items.sort(key=lambda item: item[0])
      return [
          _build_general_shard_fc(
              chunk, bands_mat, targets, ranks_list, split_keys, split_cols
          )
          for chunk in _partition_balanced_chunks(
              unified_items, row_limit, byte_limit
          )
      ]

  shards: list[Any] = []
  for pt_chunk in _partition_balanced_chunks(
      point_items, row_limit, byte_limit
  ):
    shards.extend(
        _build_point_shard_fcs(
            pt_chunk,
            bands_mat,
            targets,
            ranks_list,
            split_keys,
            split_cols,
            byte_limit,
        )
    )
  for gen_chunk in _partition_balanced_chunks(
      general_items, row_limit, byte_limit
  ):
    shards.append(
        _build_general_shard_fc(
            gen_chunk, bands_mat, targets, ranks_list, split_keys, split_cols
        )
    )
  return shards


def _is_already_exists_error(exc: BaseException) -> bool:
  msg = str(exc).lower()
  return "already exists" in msg or "cannot overwrite" in msg


def _is_asset_not_found_error(exc: BaseException) -> bool:
  msg = str(exc).lower()
  return "not found" in msg or "does not exist" in msg or "not exist" in msg


def _compute_data_fingerprint(
    df: pd.DataFrame,
    task: str,
    target_col: str,
    classes_meta: Sequence[dict[str, Any]] | None = None,
) -> str:
  """Computes a 16-char SHA-256 hex digest of dataset features and targets."""
  ranks = (
      df["_split_rank"].astype(int).tolist()
      if "_split_rank" in df.columns
      else _compute_stratified_group_ranks(df, task, DEFAULT_SEED)[0].tolist()
  )
  split_props = _collect_split_props(df, target_col)
  targets = (
      [float(f"{float(v):.12g}") + 0.0 for v in df["_target"].tolist()]
      if task == "regression"
      else [int(v) for v in df["_target"].tolist()]
  )
  class_order = (
      [(c.get("index"), c.get("code"), c.get("name")) for c in classes_meta]
      if classes_meta
      else []
  )
  num_df = (
      df[[*BAND_NAMES, "longitude", "latitude"]]
      .apply(pd.to_numeric, errors="coerce")
      .round(6)
      + 0.0
  )
  feat_hasher = hashlib.sha256(num_df.to_csv(index=False).encode("utf-8"))
  if ".geo" in df.columns:
    feat_hasher.update(
        df[".geo"]
        .fillna("")
        .astype(str)
        .str.strip()
        .to_csv(index=False)
        .encode("utf-8")
    )
  payload = json.dumps(
      {
          "schema_version": ASSET_SCHEMA_VERSION,
          "task": str(task),
          "target_column": str(target_col),
          "class_order": class_order,
          "targets": targets,
          "split_ranks": ranks,
          "split_properties": split_props,
          "features_geom_sha256": feat_hasher.hexdigest()[:16],
      },
      separators=(",", ":"),
      sort_keys=True,
  )
  return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _verify_reused_asset_props(
    base_id: str,
    props: dict[str, Any],
    task: str,
    target_col: str,
    n_rows: int,
    data_sha256: str,
) -> None:
  """Verifies that an existing asset matches the current dataset."""
  if props.get("skill_name") != SKILL_NAME:
    raise InferenceError(
        f"Asset '{base_id}' was not created by `{SKILL_NAME}` (missing"
        " matching `skill_name` property); choose a different `--asset_id` or"
        " omit `--skip_upload` on a new destination."
    )
  mismatches: list[str] = []
  if str(props.get("task", "")) != str(task):
    mismatches.append(f"task={props.get('task')!r} vs {task!r}")
  if str(props.get("target_column", "")) != str(target_col):
    mismatches.append(
        f"target_column={props.get('target_column')!r} vs {target_col!r}"
    )
  try:
    prop_rows = int(props.get("n_rows", -1))
  except (TypeError, ValueError):
    prop_rows = -1
  if prop_rows != int(n_rows):
    mismatches.append(f"n_rows={props.get('n_rows')!r} vs {n_rows}")
  if str(props.get("data_sha256", "")) != str(data_sha256):
    mismatches.append(
        f"data_sha256={props.get('data_sha256')!r} vs {data_sha256!r}"
    )
  if mismatches:
    detail = "; ".join(mismatches)
    raise InferenceError(
        f"Existing asset '{base_id}' does not match current dataset ({detail});"
        " omit `--asset_id` and `--skip_upload` so this dataset uses its own"
        " content-addressed asset, pass the matching `--input` /"
        " `--target_column`, or replace `--skip_upload` with `--force_upload`"
        " to overwrite this asset in place."
    )


_LEGACY_ASSET_PREFIX = "projects/earthengine-legacy/assets/"


def _child_asset_id(entry: dict[str, Any], base_id: str) -> str:
  """Normalizes a `listAssets` child entry ID to match `base_id`'s namespace."""
  if base_id.startswith(_LEGACY_ASSET_PREFIX):
    raw = str(entry.get("name") or entry.get("id") or "")
    return f"{_LEGACY_ASSET_PREFIX}{raw}" if raw.startswith("users/") else raw
  raw = str(entry.get("id") or entry.get("name") or "")
  return raw.removeprefix(_LEGACY_ASSET_PREFIX)


def _parse_shard_count(props: dict[str, Any]) -> int:
  """Parses positive integer `n_shards` from asset properties, or -1."""
  val = props.get("n_shards", -1)
  if isinstance(val, bool):
    return -1
  try:
    n = int(val)
  except (TypeError, ValueError):
    return -1
  return n if n >= 1 else -1


def _format_cleanup_command(base_id: str, sharded: bool) -> str:
  """Returns a shell-quoted `earthengine rm` command for `base_id`."""
  flag = "-r " if sharded else ""
  return f"earthengine rm {flag}{shlex.quote(base_id)}"


def _format_reuse_hint(base_id: str) -> str:
  """Returns a shell-quoted CLI reuse hint for `base_id`."""
  return f"--asset_id {shlex.quote(base_id)} --skip_upload"


def _shard_pattern(base_id: str) -> re.Pattern[str]:
  """Returns an ASCII-digit pattern matching sharded TABLE asset children."""
  return re.compile(rf"\A{re.escape(base_id)}/shard_[0-9]{{3,}}\Z")


def _normalize_and_validate_asset_id(
    base_id: str, folder: str | None = None
) -> str:
  """Validates Earth Engine asset ID syntax and guards container folder."""
  norm = base_id.strip(" ").rstrip("/") if isinstance(base_id, str) else ""
  stripped = norm.removeprefix(_LEGACY_ASSET_PREFIX)
  parts = stripped.split("/")
  valid = False
  if len(parts) >= 3 and parts[0] == "users":
    valid = (
        bool(_ASSET_USER_RE.fullmatch(parts[1]))
        and ".." not in parts[1]
        and all(_ASSET_SEG_RE.fullmatch(seg) for seg in parts[2:])
    )
  elif (
      not norm.startswith(_LEGACY_ASSET_PREFIX)
      and len(parts) >= 4
      and parts[0] == "projects"
      and parts[2] == "assets"
  ):
    valid = (
        bool(_ASSET_PROJ_RE.fullmatch(parts[1]))
        and ".." not in parts[1]
        and all(_ASSET_SEG_RE.fullmatch(seg) for seg in parts[3:])
    )
  norm_folder = folder.strip(" ").rstrip("/") if folder is not None else None
  if not valid or (norm_folder is not None and norm == norm_folder):
    folder_clause = (
        f" distinct from container folder '{folder}'"
        if folder is not None
        else ""
    )
    raise InferenceError(
        f"Invalid `--asset_id '{base_id}'`; expected an Earth Engine asset"
        " path under `projects/<project>/assets/...` or `users/<user>/...`"
        f"{folder_clause}."
    )
  return norm


def _get_shard_properties(s_id: str) -> tuple[str, dict[str, Any]]:
  """Fetches Earth Engine asset properties for a single shard ID."""
  try:
    s_meta = ee.data.getAsset(s_id) or {}
  except ee.EEException as exc:
    raise InferenceError(f"Failed to inspect shard '{s_id}': {exc}") from exc
  return s_id, s_meta.get("properties") or {}


def _fetch_shard_properties(
    shard_ids: Sequence[str],
) -> list[tuple[str, dict[str, Any]]]:
  """Fetches Earth Engine asset properties for each shard ID concurrently."""
  if len(shard_ids) <= 1:
    return [_get_shard_properties(s_id) for s_id in shard_ids]
  with futures.ThreadPoolExecutor(max_workers=min(8, len(shard_ids))) as pool:
    return list(pool.map(_get_shard_properties, shard_ids))


def _prepare_asset_destination(
    folder: str, base_id: str, n_shards: int
) -> None:
  """Verifies ownership before overwriting and ensures parent folders exist."""
  base_id = _normalize_and_validate_asset_id(base_id, folder)
  try:
    meta = ee.data.getAsset(base_id) or {}
  except ee.EEException as exc:
    if not _is_asset_not_found_error(exc):
      raise InferenceError(
          f"Failed to inspect Earth Engine asset '{base_id}': {exc}"
      ) from exc
    meta = {}

  m_type = str(meta.get("type", "")).upper()
  shard_pat = _shard_pattern(base_id)
  if "FOLDER" in m_type:
    try:
      children = ee.data.listAssets({"parent": base_id}).get("assets", [])
    except ee.EEException as exc:
      raise InferenceError(
          f"Failed to list Earth Engine folder '{base_id}': {exc}"
      ) from exc
    ch_entries = [(ch, _child_asset_id(ch, base_id)) for ch in children]
    for ch, ch_id in ch_entries:
      ch_type = str(ch.get("type", "TABLE")).upper()
      if not shard_pat.fullmatch(ch_id) or "TABLE" not in ch_type:
        raise InferenceError(
            f"Refusing to modify existing Earth Engine folder '{base_id}'"
            f" because it contains non-shard child asset '{ch_id}'. Choose a"
            " new `--asset_id` destination."
        )
    if ch_entries:
      for ch_id, ch_props in _fetch_shard_properties(
          [ch_id for _, ch_id in ch_entries]
      ):
        if ch_props.get("skill_name") != SKILL_NAME:
          raise InferenceError(
              f"Refusing to modify existing Earth Engine folder '{base_id}'"
              f" because shard '{ch_id}' was not created by `{SKILL_NAME}`."
          )
    elif not base_id.startswith(f"{folder}/"):
      raise InferenceError(
          f"Refusing to overwrite or delete existing empty folder '{base_id}'"
          f" outside '{folder}'. Choose a new `--asset_id` destination."
      )
    valid = {f"{base_id}/shard_{i:03d}" for i in range(n_shards)}
    for _, ch_id in ch_entries:
      if ch_id and (n_shards == 1 or ch_id not in valid):
        try:
          ee.data.deleteAsset(ch_id)
        except ee.EEException as exc:
          if not _is_asset_not_found_error(exc):
            raise InferenceError(
                f"Failed to delete stale shard '{ch_id}': {exc}"
            ) from exc
    if n_shards == 1:
      try:
        ee.data.deleteAsset(base_id)
      except ee.EEException as exc:
        if not _is_asset_not_found_error(exc):
          raise InferenceError(
              f"Failed to delete stale shard folder '{base_id}': {exc}"
          ) from exc
  elif "TABLE" in m_type:
    if (meta.get("properties") or {}).get("skill_name") != SKILL_NAME:
      raise InferenceError(
          "Refusing to overwrite or delete existing Earth Engine TABLE asset"
          f" '{base_id}' because it was not created by `{SKILL_NAME}`. Choose"
          " a new `--asset_id` destination."
      )
    if n_shards > 1:
      try:
        ee.data.deleteAsset(base_id)
      except ee.EEException as exc:
        if not _is_asset_not_found_error(exc):
          raise InferenceError(
              f"Failed to delete existing TABLE asset '{base_id}': {exc}"
          ) from exc
  elif meta:
    raise InferenceError(
        "Refusing to overwrite or delete existing Earth Engine asset"
        f" '{base_id}' of unsupported type '{m_type or 'UNKNOWN'}'."
        " Choose a new `--asset_id` destination."
    )
  else:
    parent_dir = base_id.rsplit("/", 1)[0]
    norm_parent = parent_dir.removeprefix(_LEGACY_ASSET_PREFIX)
    is_root_parent = (
        parent_dir.startswith("projects/")
        and parent_dir.count("/") == 2
        and parent_dir.endswith("/assets")
    ) or (norm_parent.startswith("users/") and norm_parent.count("/") == 1)
    if not is_root_parent:
      try:
        ee.data.createAsset({"type": "FOLDER"}, parent_dir)
      except ee.EEException as exc:
        if not _is_already_exists_error(exc):
          raise InferenceError(
              f"Failed to create Earth Engine folder '{parent_dir}': {exc}"
          ) from exc

  if n_shards > 1:
    try:
      ee.data.createAsset({"type": "FOLDER"}, base_id)
    except ee.EEException as exc:
      if not _is_already_exists_error(exc):
        raise InferenceError(
            f"Failed to create shard folder '{base_id}': {exc}"
        ) from exc


def _try_load_cached_asset(
    base_id: str,
    task: str,
    target_col: str,
    n_rows: int,
    data_sha256: str,
    reuse_str: str,
    strict: bool,
) -> tuple[Any, dict[str, Any]] | None:
  """Loads a matching cached EE Table/Folder asset, or returns None on miss."""
  try:
    meta = ee.data.getAsset(base_id) or {}
  except ee.EEException as exc:
    if _is_asset_not_found_error(exc):
      if strict:
        raise InferenceError(
            f"Asset '{base_id}' not found; re-run without --skip_upload to"
            f" export it first ({exc})."
        ) from exc
      return None
    raise InferenceError(
        f"Failed to inspect Earth Engine asset '{base_id}': {exc}"
    ) from exc

  if not meta:
    if strict:
      raise InferenceError(
          f"Asset '{base_id}' not found; re-run without --skip_upload to"
          " export it first."
      )
    return None

  m_type = str(meta.get("type", "")).upper()
  if "FOLDER" in m_type:
    try:
      children = ee.data.listAssets({"parent": base_id}).get("assets", [])
    except ee.EEException as exc:
      raise InferenceError(
          f"Failed to list sharded folder '{base_id}': {exc}"
      ) from exc
    shard_pat = _shard_pattern(base_id)
    ch_ids = [_child_asset_id(a, base_id) for a in children]
    s_ids = sorted(
        (
            ch_id
            for a, ch_id in zip(children, ch_ids)
            if "TABLE" in str(a.get("type", "")).upper()
            and shard_pat.fullmatch(ch_id)
        ),
        key=lambda sid: int(sid.rsplit("_", 1)[1]),
    )
    if not s_ids:
      if strict:
        raise InferenceError(
            f"Folder asset '{base_id}' contains no completed TABLE shards;"
            " re-run without --skip_upload."
        )
      return None
    if len(s_ids) != len(children):
      if strict:
        raise InferenceError(
            f"Folder '{base_id}' was not created by `{SKILL_NAME}` (contains"
            " non-shard child assets)."
        )
      return None
    shard_props_list = _fetch_shard_properties(s_ids)
    props = shard_props_list[0][1]
    expected_created = str(props.get("created_at_utc", ""))
    try:
      for s_id, s_props in shard_props_list:
        _verify_reused_asset_props(
            s_id, s_props, task, target_col, n_rows, data_sha256
        )
      expected_n = _parse_shard_count(props)
      if expected_n < 1:
        raise InferenceError(
            f"Sharded folder '{base_id}' has invalid"
            f" n_shards={props.get('n_shards')!r} on '{s_ids[0]}'; omit"
            " `--asset_id` and `--skip_upload` or replace `--skip_upload` with"
            " `--force_upload`."
        )
      for s_id, s_props in shard_props_list[1:]:
        if (
            _parse_shard_count(s_props) != expected_n
            or str(s_props.get("created_at_utc", "")) != expected_created
        ):
          raise InferenceError(
              f"Sharded folder '{base_id}' has inconsistent shard metadata on"
              f" '{s_id}'; replace `--skip_upload` with `--force_upload` (or"
              " omit `--skip_upload`) to re-export all shards."
          )
    except InferenceError:
      if strict:
        raise
      return None
    expected_ids = [f"{base_id}/shard_{i:03d}" for i in range(expected_n)]
    if s_ids != expected_ids:
      if strict:
        raise InferenceError(
            f"Sharded folder '{base_id}' is incomplete (found"
            f" {len(s_ids)}/{expected_n} expected TABLE shards); re-run"
            " without --skip_upload to complete the export."
        )
      return None
    fc = ee.FeatureCollection(
        [ee.FeatureCollection(s) for s in s_ids]
    ).flatten()
    rm_cmd = _format_cleanup_command(base_id, sharded=True)
  elif "TABLE" in m_type:
    props = meta.get("properties") or {}
    try:
      _verify_reused_asset_props(
          base_id, props, task, target_col, n_rows, data_sha256
      )
    except InferenceError:
      if strict:
        raise
      return None
    s_ids, fc, rm_cmd = (
        [base_id],
        ee.FeatureCollection(base_id),
        _format_cleanup_command(base_id, sharded=False),
    )
  else:
    if strict:
      raise InferenceError(
          f"Asset '{base_id}' has unsupported type '{m_type}'; expected TABLE"
          " or sharded FOLDER."
      )
    return None

  print(
      f"[Asset Ingestion]: Reusing cached Earth Engine asset '{base_id}'.",
      flush=True,
  )
  info = {
      "asset_id": base_id,
      "shard_asset_ids": s_ids,
      "sharded": len(s_ids) > 1,
      "reused_existing": True,
      "properties": props,
      "reuse_hint": reuse_str,
      "cleanup_command": rm_cmd,
  }
  return fc, info


def upload_training_fc(
    df: pd.DataFrame,
    task: str,
    project: str,
    input_csv: str | pathlib.Path,
    target_col: str,
    asset_id: str | None = None,
    skip_upload: bool = False,
    force_upload: bool = False,
    max_shard_bytes: int = MAX_SHARD_BYTES,
    max_shard_rows: int = MAX_SHARD_ROWS,
    classes_meta: Sequence[dict[str, Any]] | None = None,
    max_in_flight_exports: int = MAX_IN_FLIGHT_EXPORTS,
) -> tuple[Any, dict[str, Any]]:
  """Caches or uploads dataset DataFrame to a content-addressed EE Asset."""
  if skip_upload and force_upload:
    raise InferenceError(
        "Cannot pass both `--skip_upload` and `--force_upload`."
    )
  stem = _clean_id(pathlib.Path(input_csv).stem, max_len=36)
  t_slug = _clean_id(target_col, max_len=36)
  data_sha256 = _compute_data_fingerprint(df, task, target_col, classes_meta)
  folder = f"projects/{project}/assets/{DEFAULT_ASSET_FOLDER_NAME}"
  raw_id = (
      asset_id
      if asset_id is not None
      else f"{folder}/{stem}_{t_slug}_{data_sha256[:12]}"
  )
  base_id = _normalize_and_validate_asset_id(raw_id, folder)
  reuse_str = _format_reuse_hint(base_id)

  if not force_upload:
    cached = _try_load_cached_asset(
        base_id=base_id,
        task=task,
        target_col=target_col,
        n_rows=len(df),
        data_sha256=data_sha256,
        reuse_str=reuse_str,
        strict=skip_upload,
    )
    if cached is not None:
      return cached

  shards = pack_dataframe_into_ee_shards(
      df, task, max_shard_bytes, max_shard_rows, target_col=target_col
  )
  total_shards = len(shards)
  if total_shards == 0:
    raise InferenceError("Cannot upload an empty training table (0 rows).")
  _prepare_asset_destination(folder, base_id, total_shards)
  created_utc = datetime.datetime.now(datetime.timezone.utc).strftime(
      "%Y-%m-%dT%H:%M:%SZ"
  )
  asset_props = {
      "created_by": "agy",
      "skill_name": SKILL_NAME,
      "schema_version": ASSET_SCHEMA_VERSION,
      "source_csv": pathlib.Path(input_csv).name,
      "target_column": str(target_col),
      "task": str(task),
      "n_rows": int(len(df)),
      "n_shards": int(total_shards),
      "data_sha256": data_sha256,
      "created_at_utc": created_utc,
  }

  window_cap = max(1, int(max_in_flight_exports))
  queue: collections.deque[tuple[str, str, Any]] = collections.deque(
      (
          base_id if total_shards == 1 else f"{base_id}/shard_{idx:03d}",
          f"agy_aef_sup_{stem}_{t_slug if total_shards == 1 else f'{idx:03d}'}"[
              :100
          ],
          shard_fc,
      )
      for idx, shard_fc in enumerate(shards)
  )
  started_tasks: list[tuple[str, Any]] = []
  initial_task_ids: list[str] = []
  in_flight: dict[str, Any] = {}
  completed_n = 0
  timeout_sec = EXPORT_TIMEOUT_SEC + EXPORT_SHARD_TIMEOUT_STEP_SEC * max(
      0, total_shards - 1
  )

  def _fill_window(record_initial: bool = False) -> int:
    launched = 0
    while queue and len(in_flight) < window_cap:
      s_id, desc, shard_fc = queue.popleft()
      s_fc = shard_fc.set(asset_props)
      try:
        t_obj = ee.batch.Export.table.toAsset(
            collection=s_fc,
            description=desc,
            assetId=s_id,
            overwrite=True,
        )
        t_obj.start()
      except (ee.EEException, OSError) as exc:
        raise InferenceError(
            f"Failed to start export task for '{s_id}': {exc}"
        ) from exc
      in_flight[s_id] = t_obj
      started_tasks.append((s_id, t_obj))
      launched += 1
      if record_initial:
        tid = getattr(t_obj, "id", None)
        if isinstance(tid, str) and tid:
          initial_task_ids.append(tid)
    return launched

  try:
    if total_shards > 1:
      print(
          f"[Asset Ingestion]: Preparing {len(df):,} rows across"
          f" {total_shards} shards under '{base_id}/'...",
          flush=True,
      )
    _fill_window(record_initial=True)
    t_str = (
        f" (tasks: {', '.join(initial_task_ids)})" if initial_task_ids else ""
    )
    if total_shards == 1:
      msg = f"Table Asset '{base_id}'"
    elif total_shards > window_cap:
      msg = (
          f"{total_shards} shards under '{base_id}/' (up to"
          f" {window_cap} concurrent)"
      )
    else:
      msg = f"{total_shards} shards under '{base_id}/'"
    print(
        f"[Asset Ingestion]: Uploading {len(df):,} rows to {msg}{t_str}...",
        flush=True,
    )

    t0 = last_log = time.monotonic()
    queue_wait_warned = False
    while in_flight or queue:
      states: dict[str, int] = {}
      progressed = False
      for s_id, t_obj in list(in_flight.items()):
        try:
          st = t_obj.status()
        except (ee.EEException, OSError) as exc:
          raise InferenceError(
              f"Failed to poll export status for '{s_id}': {exc}"
          ) from exc
        if not isinstance(st, dict):
          raise InferenceError(
              f"Unexpected export status response for '{s_id}': expected dict,"
              f" got {type(st).__name__} ({st!r})."
          )
        raw_state = st.get("state")
        state = (
            raw_state.strip().upper()
            if isinstance(raw_state, str) and raw_state.strip()
            else "UNKNOWN"
        )
        if state == "COMPLETED":
          del in_flight[s_id]
          completed_n += 1
          progressed = True
        elif state in ("FAILED", "CANCELLED", "CANCEL_REQUESTED"):
          del in_flight[s_id]
          err = str(st.get("error_message") or "").strip() or state
          raise InferenceError(f"Asset export failed for '{s_id}': {err}")
        else:
          states[state] = states.get(state, 0) + 1
      if in_flight or queue:
        now = time.monotonic()
        elapsed = now - t0
        if elapsed > timeout_sec:
          raise InferenceError(
              f"Asset export timed out after {timeout_sec}s ('{base_id}')."
          )
        if progressed and queue:
          launched = _fill_window()
          if launched:
            states["READY"] = states.get("READY", 0) + launched
        if (
            not queue_wait_warned
            and elapsed >= 60.0
            and completed_n == 0
            and states
            and set(states.keys()) == {"READY"}
        ):
          print(
              "[Asset Ingestion]: All active export tasks are still READY"
              f" after {int(elapsed)}s — Earth Engine may be queueing them"
              " behind other running batch tasks in your project.",
              flush=True,
          )
          queue_wait_warned = True
        if now - last_log >= 10.0:
          st_s = ", ".join(f"{k}: {v}" for k, v in sorted(states.items()))
          q_s = f", {len(queue)} queued" if queue else ""
          print(
              f"[Asset Ingestion]: {int(elapsed)}s elapsed —"
              f" {completed_n}/{total_shards} completed ({st_s}{q_s})...",
              flush=True,
          )
          last_log = now
        time.sleep(2.0)
  except BaseException as exc:
    cause = exc.__cause__
    if isinstance(exc, (TimeoutError, ConnectionError)) or isinstance(
        cause, (TimeoutError, ConnectionError)
    ):
      if in_flight:
        print(
            f"Warning: Skipping remote cancellation of {len(in_flight)}"
            " in-flight export task(s) after network failure.",
            file=sys.stderr,
        )
    else:
      for s_id, other in in_flight.items():
        try:
          other.cancel()
        except (TimeoutError, ConnectionError) as cancel_exc:
          print(
              f"Warning: Network failure cancelling export task for '{s_id}':"
              f" {cancel_exc}. Stopping remaining cancellations.",
              file=sys.stderr,
          )
          break
        except Exception as cancel_exc:
          print(
              f"Warning: Failed to cancel export task for '{s_id}':"
              f" {cancel_exc}",
              file=sys.stderr,
          )
    raise

  s_ids = [s for s, _ in started_tasks]
  if len(s_ids) == 1:
    fc = ee.FeatureCollection(base_id)
    rm_cmd = _format_cleanup_command(base_id, sharded=False)
  else:
    fc = ee.FeatureCollection(
        [ee.FeatureCollection(s) for s in s_ids]
    ).flatten()
    rm_cmd = _format_cleanup_command(base_id, sharded=True)
  print(
      f"[Asset Ingestion]: Export completed ({base_id}).\n  • Reuse:"
      f" `{reuse_str}` | Clean up: `{rm_cmd}`",
      flush=True,
  )
  info = {
      "asset_id": base_id,
      "shard_asset_ids": s_ids,
      "sharded": len(s_ids) > 1,
      "reused_existing": False,
      "properties": asset_props,
      "reuse_hint": reuse_str,
      "cleanup_command": rm_cmd,
  }
  return fc, info


def _validate_model_hyperparams(
    model: str,
    task: str,
    num_trees: int,
    shrinkage: float,
    loss: str,
    knn_k: int,
) -> None:
  """Validates model compatibility and hyperparameter bounds."""
  if model not in ("rf", "gtb", "knn", "centroid"):
    raise InferenceError(f"Unsupported `--model '{model}'`.")
  if task == "regression" and model in ("knn", "centroid"):
    raise InferenceError(f"Model '{model}' only supports classification.")
  if int(num_trees) < 1:
    raise InferenceError(f"`--num_trees` must be >= 1; got {num_trees}.")
  if not math.isfinite(shrinkage) or not 0.0 < float(shrinkage) <= 1.0:
    raise InferenceError(
        f"`--shrinkage` must be in (0.0, 1.0]; got {shrinkage}."
    )
  if loss not in VALID_GTB_LOSSES:
    raise InferenceError(
        f"Unsupported `--loss '{loss}'`; expected one of"
        f" {list(VALID_GTB_LOSSES)}."
    )
  if int(knn_k) < 1:
    raise InferenceError(f"`--knn_k` must be >= 1; got {knn_k}.")


def build_ee_classifier(
    model: str,
    task: str,
    num_trees: int = DEFAULT_NUM_TREES,
    shrinkage: float = DEFAULT_GTB_SHRINKAGE,
    loss: str = DEFAULT_GTB_LOSS,
    knn_k: int = DEFAULT_KNN_K,
    seed: int = DEFAULT_SEED,
) -> Any:
  """Constructs a server-side ee.Classifier."""
  _validate_model_hyperparams(model, task, num_trees, shrinkage, loss, knn_k)
  if model == "rf":
    clf = ee.Classifier.smileRandomForest(
        numberOfTrees=int(num_trees), seed=int(seed)
    )
  elif model == "gtb":
    clf = ee.Classifier.smileGradientTreeBoost(
        numberOfTrees=int(num_trees),
        shrinkage=float(shrinkage),
        samplingRate=DEFAULT_GTB_SAMPLING_RATE,
        loss=str(loss),
        seed=int(seed),
    )
  elif model == "knn":
    clf = ee.Classifier.smileKNN(
        k=int(knn_k), searchMethod="AUTO", metric="EUCLIDEAN"
    )
  else:
    clf = ee.Classifier.minimumDistance(metric="cosine")
  mode = (
      "REGRESSION"
      if task == "regression"
      else ("MULTIPROBABILITY" if model in ("rf", "gtb") else "CLASSIFICATION")
  )
  return clf.setOutputMode(mode)


def compute_classification_metrics_from_matrix(
    cm_list: Sequence[Sequence[float | int]],
    classes_meta: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
  """Computes accuracy, balanced accuracy, Macro F1, Kappa, per-class stats."""
  mat = np.asarray(cm_list, dtype=float)
  if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
    raise InferenceError("Confusion matrix must be a 2D square array.")
  k, total = mat.shape[0], float(mat.sum())
  if total <= 0:
    raise InferenceError("Evaluation set contains 0 samples.")

  diag, r_sum, c_sum = np.diag(mat), mat.sum(axis=1), mat.sum(axis=0)
  acc = float(diag.sum() / total)
  rec = np.where(r_sum > 0, diag / np.maximum(r_sum, 1.0), 0.0)
  prec = np.where(c_sum > 0, diag / np.maximum(c_sum, 1.0), 0.0)
  f1s = np.where(
      (prec + rec) > 0, 2.0 * prec * rec / np.maximum(prec + rec, 1e-12), 0.0
  )
  act = r_sum > 0
  p_e = float(np.sum(r_sum * c_sum) / (total * total))
  kap = float((acc - p_e) / (1.0 - p_e)) if abs(1.0 - p_e) > 1e-12 else 0.0

  per_cls = []
  for i in range(k):
    m = (
        classes_meta[i]
        if (classes_meta and i < len(classes_meta))
        else {"index": i, "code": i, "name": str(i)}
    )
    per_cls.append({
        "index": int(m["index"]),
        "code": m["code"],
        "name": str(m["name"]),
        "support": int(r_sum[i]),
        "producers_accuracy": round(float(rec[i]), 4),
        "users_accuracy": round(float(prec[i]), 4),
        "f1": round(float(f1s[i]), 4),
    })
  return {
      "overall_accuracy": round(acc, 4),
      "balanced_accuracy": round(
          float(rec[act].mean()) if act.any() else 0.0, 4
      ),
      "macro_f1": round(float(f1s[act].mean()) if act.any() else 0.0, 4),
      "kappa": round(kap, 4),
      "confusion_matrix": mat.astype(int).tolist(),
      "per_class": per_cls,
  }


def _round_magnitude(val: float, sig_figs: int = 6) -> float:
  """Rounds magnitude metrics while preserving sub-unit significant digits."""
  if val == 0.0:
    return 0.0
  if abs(val) >= 1.0:
    return round(val, 4) + 0.0
  return float(f"{val:.{sig_figs}g}") + 0.0


def compute_regression_metrics(
    y_true: Sequence[float], y_pred: Sequence[float]
) -> dict[str, Any]:
  """Computes R2, Pearson r, RMSE, MAE, and Mean Bias Error (MBE)."""
  try:
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
  except (TypeError, ValueError) as exc:
    raise InferenceError(
        f"Regression targets and predictions must be numeric: {exc}"
    ) from exc
  if yt.ndim != 1 or yp.ndim != 1 or yt.size == 0 or yt.size != yp.size:
    raise InferenceError(
        "y_true and y_pred must be non-empty equal-length arrays."
    )
  finite = np.isfinite(yt) & np.isfinite(yp)
  n_dropped = int(yt.size - int(np.sum(finite)))
  if n_dropped > 0:
    print(
        f"Warning: Excluded {n_dropped} non-finite regression evaluation"
        " pair(s).",
        file=sys.stderr,
    )
    yt, yp = yt[finite], yp[finite]
  if yt.size == 0:
    raise InferenceError(
        "Regression evaluation contains 0 finite (y_true, y_pred) pairs."
    )

  def _scaled_centered(
      arr: np.ndarray,
  ) -> tuple[float, np.ndarray, float, bool]:
    scale = float(np.max(np.abs(arr)))
    scaled = arr / scale if scale > 0.0 else arr
    centered = scaled - float(np.mean(scaled))
    ss = float(np.sum(centered * centered))
    has_var = (
        arr.size >= 2
        and float(np.min(arr)) < float(np.max(arr))
        and math.sqrt(ss / arr.size) > 1e-14
    )
    return scale, centered, ss, has_var

  diff = yp - yt
  t_scale, ct, ss_tot, has_t_var = _scaled_centered(yt)
  if has_t_var and ss_tot > 0.0:
    diff_s = diff / t_scale
    r2 = float(1.0 - float(np.sum(diff_s * diff_s)) / ss_tot)
  else:
    r2 = 0.0

  _, cp, _, has_p_var = _scaled_centered(yp)
  if has_t_var and has_p_var:
    denom = float(np.linalg.norm(ct) * np.linalg.norm(cp))
    pr = (
        float(np.clip(np.dot(ct, cp) / denom, -1.0, 1.0))
        if denom > 0.0
        else 0.0
    )
  else:
    pr = 0.0

  rmse = float(np.sqrt(np.mean(diff * diff)))
  mae = float(np.mean(np.abs(diff)))
  mbe = float(np.mean(diff))
  if not all(math.isfinite(v) for v in (r2, pr, rmse, mae, mbe)):
    raise InferenceError("Regression metrics produced non-finite values.")
  return {
      "r2": round(r2, 4) + 0.0,
      "pearson_r": round(pr, 4) + 0.0,
      "rmse": _round_magnitude(rmse),
      "mae": _round_magnitude(mae),
      "mean_bias_error": _round_magnitude(mbe),
      "n_evaluated": int(yt.size),
  }


def _format_ee_eval_error(
    stage: str,
    exc: BaseException,
    task: str = "classification",
    model: str = "rf",
    num_trees: int = DEFAULT_NUM_TREES,
) -> str:
  """Formats an EE evaluation error with task/model-aware recovery options."""
  options: list[str] = []
  if model in ("rf", "gtb") and num_trees > 50:
    options.append("fewer trees via `--num_trees 50`")
  if task == "classification" and model != "centroid":
    options.append("`--model centroid`")
  options.append("a stratified subsample of the input CSV")
  joined = (
      f"{', '.join(options[:-1])}, or {options[-1]}"
      if len(options) > 1
      else options[0]
  )
  if isinstance(exc, (TimeoutError, ConnectionError)):
    return (
        f"Server-side {stage} failed: {exc} "
        "(Check your network connection and retry, or if this is an Earth"
        f" Engine compute/timeout limit, try {joined}.)"
    )
  return (
      f"Server-side {stage} failed: {exc} "
      "(If this is an Earth Engine memory, size, or timeout limit, try"
      f" {joined}.)"
  )


def train_and_evaluate_server_side(
    fc: Any,
    task: str,
    model: str,
    eval_mode: str,
    classes_meta: Sequence[dict[str, Any]] | None = None,
    num_trees: int = DEFAULT_NUM_TREES,
    shrinkage: float = DEFAULT_GTB_SHRINKAGE,
    loss: str = DEFAULT_GTB_LOSS,
    knn_k: int = DEFAULT_KNN_K,
    seed: int = DEFAULT_SEED,
    train_filter: Any = None,
    test_filter: Any = None,
) -> tuple[Any, dict[str, Any]]:
  """Trains a single ee.Classifier on train_fc and evaluates on eval_fc."""
  if eval_mode == "resubstitution_train":
    tr_fc = fc
    ev_fc = tr_fc
  else:
    if train_filter is None or test_filter is None:
      raise InferenceError(
          "`train_filter` and `test_filter` are required for held-out splits."
      )
    tr_fc = fc.filter(train_filter)
    ev_fc = fc.filter(test_filter)
  clf = build_ee_classifier(
      model=model,
      task=task,
      num_trees=num_trees,
      shrinkage=shrinkage,
      loss=loss,
      knn_k=knn_k,
      seed=seed,
  ).train(tr_fc, "_target", BAND_NAMES)
  ev = ev_fc.classify(clf)

  if task == "classification":
    if model in ("rf", "gtb"):
      ev = ev.map(
          lambda f: f.set(
              "classification",
              ee.Array(f.get("classification")).argmax().get(0),
          )
      )
    order = list(range(len(classes_meta))) if classes_meta else None
    em = (
        ev.errorMatrix("_target", "classification", order)
        if order
        else ev.errorMatrix("_target", "classification")
    )
    try:
      info = ee.Dictionary({"matrix": em.array()}).getInfo() or {}
    except (ee.EEException, OSError) as exc:
      raise InferenceError(
          _format_ee_eval_error(
              "classification evaluation",
              exc,
              task=task,
              model=model,
              num_trees=num_trees,
          )
      ) from exc
    metrics = compute_classification_metrics_from_matrix(
        info.get("matrix", []), classes_meta
    )
    metrics["eval_mode"] = eval_mode
    return clf, metrics

  try:
    reduced = ev.reduceColumns(
        ee.Reducer.toList(2), ["_target", "classification"]
    )
    info = ee.Dictionary({"pairs": reduced.get("list", [])}).getInfo() or {}
  except (ee.EEException, OSError) as exc:
    raise InferenceError(
        _format_ee_eval_error(
            "regression evaluation",
            exc,
            task=task,
            model=model,
            num_trees=num_trees,
        )
    ) from exc
  raw_pairs = info.get("pairs")
  if not isinstance(raw_pairs, list):
    raise InferenceError(
        "Unexpected regression evaluation response from Earth Engine:"
        f" {raw_pairs!r}"
    )
  y_true: list[float] = []
  y_pred: list[float] = []
  for pair in raw_pairs:
    if (
        isinstance(pair, (list, tuple))
        and len(pair) == 2
        and pair[0] is not None
        and pair[1] is not None
    ):
      y_true.append(pair[0])
      y_pred.append(pair[1])
  metrics = compute_regression_metrics(y_true, y_pred)
  metrics["eval_mode"] = eval_mode
  return clf, metrics


def resolve_spatial_viewport(
    df: pd.DataFrame,
) -> tuple[float, float, list[float], int]:
  """Resolves (center_lon, center_lat, bounds, zoom) from sample coordinates."""
  coords = _validate_wgs84_coords(df)
  x0, y0 = float(coords[:, 0].min()), float(coords[:, 1].min())
  x1, y1 = float(coords[:, 0].max()), float(coords[:, 1].max())
  px, py = max(0.02, (x1 - x0) * 0.10), max(0.02, (y1 - y0) * 0.10)
  bounds = [
      round(max(-180.0, x0 - px), 6),
      round(max(-90.0, y0 - py), 6),
      round(min(180.0, x1 + px), 6),
      round(min(90.0, y1 + py), 6),
  ]
  span = max(abs(bounds[2] - bounds[0]), abs(bounds[3] - bounds[1]))
  zoom = (
      14 if span <= 0 else max(4, min(15, int(round(math.log2(360.0 / span)))))
  )
  return (
      round((bounds[0] + bounds[2]) / 2.0, 6),
      round((bounds[1] + bounds[3]) / 2.0, 6),
      bounds,
      zoom,
  )


@dataclasses.dataclass(frozen=True)
class _LayerSpec:
  """Specification for a single Earth Engine map layer."""

  role: str
  ep: str
  title: str
  label: str
  img: Any
  vis_params: dict[str, Any]
  map_vis: dict[str, Any] | None = None
  active: bool = False
  opacity: float = 1.0


def _make_layer(spec: _LayerSpec) -> dict[str, Any]:
  """Requests an Earth Engine tile URL via getMapId and returns a layer dict."""
  try:
    mid = (
        spec.img.getMapId(spec.map_vis)
        if spec.map_vis is not None
        else spec.img.getMapId()
    )
  except ee.EEException as exc:
    raise InferenceError(
        f"Failed to generate map tiles for layer '{spec.title}': {exc}"
    ) from exc
  mid_str = mid.get("mapid", "") if isinstance(mid, dict) else ""
  tf = mid.get("tile_fetcher") if isinstance(mid, dict) else None
  url = tf.url_format if (tf and hasattr(tf, "url_format")) else ""
  return {
      "layer_id": f"{spec.role}_{spec.ep}",
      "title": spec.title,
      "label": spec.label,
      "layer_role": spec.role,
      "epoch": spec.ep,
      "tile_url": url,
      "mapid": mid_str,
      "vis_params": spec.vis_params,
      "active": spec.active,
      "opacity": spec.opacity,
  }


def _resolve_continuous_vis_bounds(
    t_arr: np.ndarray,
    vis_min: float | None,
    vis_max: float | None,
) -> tuple[float, float]:
  """Computes scale-relative continuous stretch bounds with `vmin < vmax`."""
  if vis_min is not None and vis_max is not None:
    return float(vis_min), float(vis_max)

  vals = np.asarray(t_arr, dtype=float)
  vals = vals[np.isfinite(vals)]
  if vals.size == 0:
    raise InferenceError(
        "Cannot compute display bounds for empty or non-finite target values."
    )
  data_min, data_max = float(vals.min()), float(vals.max())

  def _pad(anchor: float) -> float:
    return abs(anchor) * 1e-6 if anchor != 0.0 else 1e-6

  if vis_min is not None:
    vmin = float(vis_min)
    vmax = float(np.percentile(vals, 98))
    if vmax <= vmin:
      vmax = data_max if data_max > vmin else vmin + _pad(vmin)
    return vmin, vmax

  if vis_max is not None:
    vmax = float(vis_max)
    vmin = float(np.percentile(vals, 2))
    if vmin >= vmax:
      vmin = data_min if data_min < vmax else vmax - _pad(vmax)
    return vmin, vmax

  # Neither bound specified: infer from target distribution.
  if data_min == data_max:
    return data_min, data_min + _pad(data_min)
  p2, p98 = (float(v) for v in np.percentile(vals, [2, 98]))
  return (p2, p98) if p98 > p2 else (data_min, data_max)


def build_inference_layers(
    ep_col: Any,
    clf: Any,
    fc: Any,
    df_ready: pd.DataFrame,
    task: str,
    model: str,
    classes_meta: Sequence[dict[str, Any]],
    ep_str: str,
    pal: Sequence[str] | None,
    vis_min: float | None,
    vis_max: float | None,
    dequant: bool,
    train_filter: Any = None,
    test_filter: Any = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
  """Constructs prediction, confidence, and painted sample map layers."""
  _validate_vis_bounds(task, vis_min, vis_max)
  raw_pred = ep_col.map(
      lambda t: (dequantize_aef_image(t) if dequant else t)
      .select(BAND_NAMES)
      .classify(clf)
  ).mosaic()

  has_prob = task == "classification" and model in ("rf", "gtb")
  if has_prob:
    pred_img = raw_pred.arrayArgmax().arrayGet([0]).rename("classification")
    conf_img = (
        raw_pred.arrayReduce(ee.Reducer.max(), [0])
        .arrayGet([0])
        .rename("confidence")
    )
  else:
    pred_img = raw_pred
    conf_img = None

  if task == "classification":
    k_max = max(0, len(classes_meta) - 1)
    cls_pal = [c["color"] for c in classes_meta]
    pred_vis = {"min": 0, "max": k_max, "palette": cls_pal}
    layer_specs: list[_LayerSpec] = [
        _LayerSpec(
            role="prediction",
            ep=ep_str,
            title=f"Prediction ({ep_str})",
            label="Prediction",
            img=pred_img,
            vis_params=pred_vis,
            map_vis=pred_vis,
            active=True,
        )
    ]
  else:
    cls_pal = []
    vmin, vmax = _resolve_continuous_vis_bounds(
        df_ready["_target"].to_numpy(float), vis_min, vis_max
    )
    pred_vis = {
        "min": vmin,
        "max": vmax,
        "palette": list(pal) if pal else list(DEFAULT_REGRESSION_PALETTE),
    }
    layer_specs = [
        _LayerSpec(
            role="prediction",
            ep=ep_str,
            title=f"Prediction ({ep_str})",
            label="Prediction",
            img=pred_img,
            vis_params=pred_vis,
            map_vis=pred_vis,
            active=True,
        )
    ]

  if conf_img is not None:
    p_min = 1.0 / max(2, len(classes_meta))
    c_norm = conf_img.subtract(p_min).divide(1.0 - p_min).clamp(0.0, 1.0)
    rgb = pred_img.visualize(**pred_vis).divide(255.0)
    hsv = rgb.rgbToHsv()
    blend_img = ee.Image.cat([
        hsv.select("hue"),
        hsv.select("saturation").multiply(c_norm),
        hsv.select("value"),
    ]).hsvToRgb()
    layer_specs.append(
        _LayerSpec(
            role="prediction_confidence",
            ep=ep_str,
            title=f"Confidence-Modulated Prediction ({ep_str})",
            label="Pred + Conf",
            img=blend_img,
            vis_params={
                **pred_vis,
                "saturation_modulated": True,
                "confidence_min": round(p_min, 4),
            },
        )
    )
    conf_vis = {
        "min": 0.0,
        "max": 1.0,
        "palette": list(DEFAULT_CONFIDENCE_PALETTE),
    }
    layer_specs.append(
        _LayerSpec(
            role="confidence",
            ep=ep_str,
            title=f"Prediction Confidence ({ep_str})",
            label="Confidence",
            img=conf_img,
            vis_params=conf_vis,
            map_vis=conf_vis,
        )
    )

  n_tr_pts = int((df_ready["_split"] == "train").sum())
  n_te_pts = int((df_ready["_split"] == "test").sum())
  if n_te_pts == 0:
    tr_fc_s = fc
    te_fc_s = None
  else:
    if train_filter is None or test_filter is None:
      raise InferenceError(
          "`train_filter` and `test_filter` are required for held-out splits."
      )
    tr_fc_s = fc.filter(train_filter)
    te_fc_s = fc.filter(test_filter)
  te_s = None
  if task == "classification":
    c_hex = ee.List(
        [f"{cls_pal[i].lstrip('#')}dd" for i in range(len(classes_meta))]
    )
    tr_s = tr_fc_s.map(
        lambda f: f.set(
            "_s",
            {"fillColor": c_hex.get(ee.Number(f.get("_target")).toInt())},
        )
    ).style(
        color="111827",
        pointSize=5,
        width=1.5,
        neighborhood=8,
        styleProperty="_s",
    )
    if te_fc_s is not None:
      te_s = te_fc_s.map(
          lambda f: f.set(
              "_s",
              {"fillColor": c_hex.get(ee.Number(f.get("_target")).toInt())},
          )
      ).style(
          color="ffffff",
          pointSize=6,
          width=2.0,
          neighborhood=8,
          styleProperty="_s",
      )
  else:
    # Without styleProperty, EE SimpleStyle derives neighborhood from
    # top-level pointSize and width automatically.
    tr_s = tr_fc_s.style(
        color="111827", fillColor="2563ebcc", pointSize=5, width=1.5
    )
    if te_fc_s is not None:
      te_s = te_fc_s.style(
          color="ffffff", fillColor="f59e0bcc", pointSize=6, width=2.0
      )
  layer_specs.append(
      _LayerSpec(
          role="samples_train",
          ep=ep_str,
          title="Training Samples (Server-Side Painted)",
          label="Train Samples",
          img=tr_s,
          vis_params={
              "painted_feature_collection": True,
              "split": "train",
              "count": n_tr_pts,
              "stroke_color": "#111827",
              "stroke_width": 1.5,
              "point_size": 5,
              "fill_color": (
                  "class_palette" if task == "classification" else "#2563eb"
              ),
          },
      )
  )
  if n_te_pts > 0:
    layer_specs.append(
        _LayerSpec(
            role="samples_test",
            ep=ep_str,
            title="Test Samples (Server-Side Painted)",
            label="Test Samples",
            img=te_s,
            vis_params={
                "painted_feature_collection": True,
                "split": "test",
                "count": n_te_pts,
                "stroke_color": "#ffffff",
                "stroke_width": 2.0,
                "point_size": 6,
                "fill_color": (
                    "class_palette" if task == "classification" else "#f59e0b"
                ),
            },
        )
    )
  with futures.ThreadPoolExecutor(max_workers=min(5, len(layer_specs))) as pool:
    layers = list(pool.map(_make_layer, layer_specs))
  return layers, pred_vis


def _parse_palette(palette: str | None) -> list[str] | None:
  """Parses comma-separated 6-digit hex color strings (#RRGGBB)."""
  if not palette or not palette.strip():
    return None
  colors: list[str] = []
  for raw in palette.split(","):
    tok = raw.strip()
    if not tok:
      continue
    hex_str = tok if tok.startswith("#") else f"#{tok}"
    if not _HEX_COLOR_RE.match(hex_str):
      raise InferenceError(
          f"Invalid `--palette` entry '{tok}'; expected 6-digit hex colors"
          " (#RRGGBB, see references/palettes.md)."
      )
    colors.append(hex_str)
  return colors or None


def _validate_vis_bounds(
    task: str, vis_min: float | None, vis_max: float | None
) -> None:
  """Validates optional `--vis_min` and `--vis_max` visualization bounds."""
  if (vis_min is not None or vis_max is not None) and task != "regression":
    raise InferenceError(
        "`--vis_min` and `--vis_max` only apply to `--task regression`."
    )
  if vis_min is not None and not math.isfinite(float(vis_min)):
    raise InferenceError(f"`--vis_min` must be finite; got {vis_min}.")
  if vis_max is not None and not math.isfinite(float(vis_max)):
    raise InferenceError(f"`--vis_max` must be finite; got {vis_max}.")
  if (
      vis_min is not None
      and vis_max is not None
      and float(vis_min) >= float(vis_max)
  ):
    raise InferenceError(
        f"`--vis_min` ({vis_min}) must be < `--vis_max` ({vis_max})."
    )


def _build_model_params_metadata(
    model: str,
    task: str,
    num_trees: int,
    shrinkage: float,
    loss: str,
    knn_k: int,
    eff_k: int,
) -> dict[str, Any]:
  """Builds a dictionary of effective model hyperparameters for the manifest."""
  if model == "rf":
    return {
        "numberOfTrees": int(num_trees),
        "seed": DEFAULT_SEED,
    }
  if model == "gtb":
    return {
        "numberOfTrees": int(num_trees),
        "shrinkage": float(shrinkage),
        "samplingRate": DEFAULT_GTB_SAMPLING_RATE,
        "loss": "LogLikelihood" if task == "classification" else str(loss),
        "seed": DEFAULT_SEED,
    }
  if model == "knn":
    return {
        "requested_k": int(knn_k),
        "effective_k": int(eff_k),
        "searchMethod": "AUTO",
        "metric": "EUCLIDEAN",
    }
  return {"metric": "cosine"}


def _validate_output_path(output: str) -> pathlib.Path:
  """Validates that `--output` is a local `.json` manifest file path."""
  raw = str(output or "").strip()
  if not raw or raw.endswith(("/", "\\")):
    raise InferenceError(
        f"Invalid `--output` path '{output}'; expected a local `.json` file"
        " path."
    )
  if raw.startswith(("projects/", "users/", "gs://")):
    raise InferenceError(
        f"Remote `--output` destination '{raw}' is not supported; specify a"
        " local `.json` file path."
    )
  out_p = pathlib.Path(raw).expanduser()
  if out_p.suffix.lower() != ".json":
    hint = (
        f"; e.g., '{raw}.json'"
        if out_p.name not in ("", ".", "..") and out_p.name.lower() != ".json"
        else ""
    )
    raise InferenceError(
        f"`--output` must end with `.json` (got '{raw}'{hint})."
    )
  try:
    if out_p.exists() and out_p.is_dir():
      raise InferenceError(
          f"`--output` path '{out_p}' is an existing directory."
      )
  except (OSError, ValueError) as exc:
    raise InferenceError(f"Invalid `--output` path '{raw}': {exc}") from exc
  return out_p


def run_supervised_inference(
    input: str,
    output: str,
    target_column: str | None = None,
    task: str = "classification",
    model: str = "rf",
    start_date: str | None = None,
    end_date: str | None = None,
    split_column: str | None = None,
    test_fraction: float | None = None,
    num_trees: int = DEFAULT_NUM_TREES,
    shrinkage: float = DEFAULT_GTB_SHRINKAGE,
    loss: str = DEFAULT_GTB_LOSS,
    knn_k: int = DEFAULT_KNN_K,
    palette: str | None = None,
    vis_min: float | None = None,
    vis_max: float | None = None,
    collection: str = DEFAULT_COLLECTION_ID,
    asset_id: str | None = None,
    skip_upload: bool = False,
    force_upload: bool = False,
) -> dict[str, Any]:
  """Executes local pandas preprocessing and server-side EE inference."""
  if skip_upload and force_upload:
    raise InferenceError(
        "Cannot pass both `--skip_upload` and `--force_upload`."
    )
  jp = _validate_output_path(output)
  if asset_id is not None:
    _normalize_and_validate_asset_id(asset_id)
  _validate_model_hyperparams(model, task, num_trees, shrinkage, loss, knn_k)
  _validate_vis_bounds(task, vis_min, vis_max)
  pal = _parse_palette(palette)
  if (
      end_date
      and str(end_date).strip()
      and (not start_date or not str(start_date).strip())
  ):
    raise InferenceError(
        "`--start_date` is required when `--end_date` is specified."
    )
  if start_date and str(start_date).strip():
    _parse_date_bounds(start_date, end_date)
  df_clean = load_and_clean_sampler_csv(input, target_column)
  assert target_column is not None
  df_enc, classes_meta, excluded = encode_target_column(
      df_clean, target_column, task, pal
  )
  companion_col = df_enc.attrs.get("companion_column")
  df_ready, split_method, eval_mode = assign_train_test_split(
      df_enc, task, split_column, test_fraction, DEFAULT_SEED
  )

  proj = initialize_earth_engine()
  c_lon, c_lat, bounds, zoom = resolve_spatial_viewport(df_ready)
  sample_pt = ee.Geometry.Point([
      float(df_ready["longitude"].iloc[0]),
      float(df_ready["latitude"].iloc[0]),
  ])
  print(
      f"[Epoch Check]: Verifying target epoch on '{collection}'...",
      flush=True,
  )
  col = ee.ImageCollection(collection)
  ep_col, ep0, ep1 = resolve_single_inference_epoch(
      col, collection, start_date, end_date, geom=sample_pt
  )
  dequant = collection != DEFAULT_COLLECTION_ID and is_collection_quantized(
      ep_col, collection
  )
  fc, asset_info = upload_training_fc(
      df_ready,
      task,
      proj,
      input,
      target_column,
      asset_id,
      skip_upload,
      force_upload=force_upload,
      classes_meta=classes_meta,
  )
  train_filter, test_filter = _build_ee_split_filters(
      split_column, test_fraction, eval_mode
  )

  n_tr = int((df_ready["_split"] == "train").sum())
  n_te = int((df_ready["_split"] == "test").sum())
  print(
      f"[Training & Validation]: Training {model} ({task}) on {n_tr:,} rows"
      f" and evaluating ({eval_mode}, n_test={n_te:,})...",
      flush=True,
  )
  if task == "classification" and model == "knn":
    min_tr_cls = int(
        df_ready.loc[df_ready["_split"] == "train", "_target"]
        .value_counts()
        .min()
    )
    eff_k = max(1, min(int(knn_k), min_tr_cls))
    if eff_k > 1 and eff_k % 2 == 0:
      eff_k -= 1
    if eff_k != int(knn_k):
      print(
          f"Warning: Clamped `--knn_k` from {knn_k} to {eff_k}"
          f" (min_train_class_count={min_tr_cls}).",
          file=sys.stderr,
      )
  else:
    eff_k = int(knn_k)
  clf, metrics = train_and_evaluate_server_side(
      fc=fc,
      task=task,
      model=model,
      eval_mode=eval_mode,
      classes_meta=classes_meta,
      num_trees=num_trees,
      shrinkage=shrinkage,
      loss=loss,
      knn_k=eff_k,
      seed=DEFAULT_SEED,
      train_filter=train_filter,
      test_filter=test_filter,
  )

  ep_str = f"{ep0}..{ep1}"
  print(
      f"[Map Layer Generation]: Requesting Earth Engine tiles ({ep_str})...",
      flush=True,
  )
  layers, pred_vis = build_inference_layers(
      ep_col=ep_col,
      clf=clf,
      fc=fc,
      df_ready=df_ready,
      task=task,
      model=model,
      classes_meta=classes_meta,
      ep_str=ep_str,
      pal=pal,
      vis_min=vis_min,
      vis_max=vis_max,
      dequant=dequant,
      train_filter=train_filter,
      test_filter=test_filter,
  )

  ee_ver = getattr(ee, "__version__", None)
  meta = {
      "input_csv": str(pathlib.Path(input).expanduser()),
      "ee_training_asset": asset_info,
      "collection": collection,
      "dataset_type": "alphaearth_supervised_inference",
      "task": task,
      "model": model,
      "model_params": _build_model_params_metadata(
          model, task, num_trees, shrinkage, loss, knn_k, eff_k
      ),
      "earthengine_version": ee_ver if isinstance(ee_ver, str) else "unknown",
      "target_column": target_column,
      **({"companion_column": companion_col} if companion_col else {}),
      "split_method": split_method,
      "eval_mode": eval_mode,
      "n_total": int(len(df_ready)),
      "n_train": int((df_ready["_split"] == "train").sum()),
      "n_test": int((df_ready["_split"] == "test").sum()),
      "epoch": ep_str,
      "start_date": ep0,
      "end_date": ep1,
      "dequantized": dequant,
      "classes": classes_meta,
      "excluded_classes": excluded,
      "metrics": metrics,
      "created_at_utc": (
          datetime.datetime.now(datetime.timezone.utc).isoformat()
      ),
  }
  p0 = layers[0]
  manifest = {
      "layer_id": (
          f"aef_supervised_{_clean_id(target_column)}_{_clean_id(ep_str)}"
      ),
      "display_name": p0["title"],
      "tile_url": p0["tile_url"],
      "mapid": p0.get("mapid", ""),
      "viewport": {"center": [c_lon, c_lat], "zoom": zoom, "bounds": bounds},
      "vis_params": pred_vis,
      "layers": layers,
      "metadata": meta,
  }

  try:
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(manifest, indent=2, allow_nan=False), "utf-8")
  except (OSError, ValueError) as exc:
    raise InferenceError(
        f"Failed to write output manifest '{jp}': {exc}"
    ) from exc
  print(f"[Manifest Saved]: {jp} ({len(layers)} layers)", flush=True)
  return manifest


def build_parser() -> argparse.ArgumentParser:
  """Builds the CLI ArgumentParser for aef_supervised_inference."""
  p = argparse.ArgumentParser(
      description=(
          "Server-side Earth Engine supervised inference on AlphaEarth"
          " embeddings (A00-A63)."
      )
  )
  p.add_argument(
      "--input",
      required=True,
      help="Local `.csv` file from `aef-vector-sampler` containing A00-A63.",
  )
  p.add_argument(
      "--target_column",
      default=None,
      help="Ground-truth column in `--input` to predict.",
  )
  p.add_argument(
      "--task",
      choices=["classification", "regression"],
      default="classification",
      help="Modeling task (`classification` or `regression`).",
  )
  p.add_argument(
      "--model",
      choices=["rf", "gtb", "knn", "centroid"],
      default="rf",
      help="Server-side ee.Classifier (`rf`, `gtb`, `knn`, `centroid`).",
  )
  p.add_argument(
      "--start_date",
      default=None,
      help="Target inference start date YYYY-MM-DD.",
  )
  p.add_argument(
      "--end_date",
      default=None,
      help=(
          "Target inference exclusive end date YYYY-MM-DD (defaults to"
          " start_date + 1 day)."
      ),
  )
  p.add_argument(
      "--split_column",
      default=None,
      help="Pre-defined train/test split column ('train'/'test').",
  )
  p.add_argument(
      "--test_fraction",
      type=float,
      default=None,
      help="Held-out test fraction in [0.0, 1.0) (pass 0 for 100%% training).",
  )
  p.add_argument(
      "--num_trees",
      type=int,
      default=DEFAULT_NUM_TREES,
      help=(
          f"Number of trees for `rf` and `gtb` (default: {DEFAULT_NUM_TREES})."
      ),
  )
  p.add_argument(
      "--shrinkage",
      type=float,
      default=DEFAULT_GTB_SHRINKAGE,
      help=(
          "Learning rate in (0.0, 1.0] for `gtb` (default:"
          f" {DEFAULT_GTB_SHRINKAGE})."
      ),
  )
  p.add_argument(
      "--loss",
      choices=list(VALID_GTB_LOSSES),
      default=DEFAULT_GTB_LOSS,
      help=f"Loss function for `gtb` regression (default: {DEFAULT_GTB_LOSS}).",
  )
  p.add_argument(
      "--knn_k",
      type=int,
      default=DEFAULT_KNN_K,
      help=(
          "Neighbor count k for `knn` (default:"
          f" {DEFAULT_KNN_K}, clamped to largest odd integer <="
          " min_train_class_count)."
      ),
  )
  p.add_argument(
      "--palette",
      default=None,
      help=(
          "Comma-separated 6-digit hex color strings (#RRGGBB) ordered by"
          " sorted class value (or companion <col>/<col>_code when targeting"
          " <col>_name)."
      ),
  )
  p.add_argument(
      "--vis_min",
      type=float,
      default=None,
      help="Minimum display value for continuous regression.",
  )
  p.add_argument(
      "--vis_max",
      type=float,
      default=None,
      help="Maximum display value for continuous regression.",
  )
  p.add_argument(
      "--collection",
      default=DEFAULT_COLLECTION_ID,
      help=(
          f"Earth Engine ImageCollection ID ({DEFAULT_COLLECTION_ID} default)."
      ),
  )
  p.add_argument(
      "--asset_id",
      default=None,
      help="Optional custom Earth Engine Table Asset destination/reuse path.",
  )
  p.add_argument(
      "--skip_upload",
      action="store_true",
      help=(
          "Strictly reuse an existing Earth Engine Table Asset without"
          " running Export.table.toAsset (errors if missing or mismatched)."
      ),
  )
  p.add_argument(
      "--force_upload",
      action="store_true",
      help=(
          "Force re-exporting and overwriting the cached Earth Engine Table"
          " Asset even if a matching asset already exists."
      ),
  )
  p.add_argument(
      "--output",
      required=True,
      help="Output path for the generated layer manifest (.json).",
  )
  return p


def main(argv: Sequence[str] | None = None) -> int:
  raw_argv = list(sys.argv[1:] if argv is None else argv)
  norm_argv: list[str] = []
  neg_value_flags = (
      "--vis_min",
      "--vis_max",
      "--test_fraction",
      "--num_trees",
      "--shrinkage",
      "--knn_k",
  )
  i = 0
  while i < len(raw_argv):
    if (
        raw_argv[i] in neg_value_flags
        and i + 1 < len(raw_argv)
        and raw_argv[i + 1].startswith("-")
        and not raw_argv[i + 1].startswith("--")
    ):
      norm_argv.append(f"{raw_argv[i]}={raw_argv[i + 1]}")
      i += 2
    else:
      norm_argv.append(raw_argv[i])
      i += 1
  args = build_parser().parse_args(norm_argv)
  try:
    manifest = run_supervised_inference(**vars(args))
  except (InferenceError, OSError) as exc:
    print(f"\nError: {exc}\n", file=sys.stderr)
    return 1
  m = manifest["metadata"]
  print(
      f"[Supervised Inference Complete]: task={m['task']} model={m['model']}"
      f" target={m['target_column']} epoch={m['epoch']} n_train={m['n_train']}"
      f" n_test={m['n_test']}",
      flush=True,
  )
  if m.get("classes"):
    print(
        "[Classes]: "
        + ", ".join(
            f"{c['index']}={c['name']} ({c['color']})" for c in m["classes"]
        ),
        flush=True,
    )
  print(
      f"Metrics ({m['eval_mode']}): {json.dumps(m['metrics'])}",
      flush=True,
  )
  return 0


if __name__ == "__main__":
  sys.exit(main())
