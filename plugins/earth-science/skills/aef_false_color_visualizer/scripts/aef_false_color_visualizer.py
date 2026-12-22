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
#     "earthengine-api",
#     "google-auth",
#     "httplib2",
#     "requests",
# ]
# ///
"""AEF False Color RGB Visualizer: Render 64D AlphaEarth satellite embeddings as 3-channel visualizations."""

from __future__ import annotations

import argparse
from collections.abc import Iterator, Sequence
from concurrent import futures
import contextlib
import dataclasses
import datetime
import json
import math
import pathlib
import re
import socket
import sys
import threading
from typing import Any

import ee
import google.auth
import google.auth.exceptions
import httplib2
import requests

SAFE_EXCEPTIONS: tuple[type[Exception], ...] = (
    AttributeError,
    KeyError,
    TypeError,
    ValueError,
    RuntimeError,
    ee.EEException,
)

BAND_NAMES = [f"A{i:02d}" for i in range(64)]
DEFAULT_COLLECTION = "GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL"
DEFAULT_MAX_ALL_EPOCHS = 12
EE_HTTP_CONNECT_TIMEOUT_SEC = 10.0
EE_INIT_READ_TIMEOUT_SEC = 30.0
EE_HTTP_READ_TIMEOUT_SEC = 120.0
EE_HTTP_MAX_RETRIES = 3
_MS_PER_DAY = 86_400_000
_SOCKET_TIMEOUT_LOCK = threading.Lock()

__all__ = [
    "BAND_NAMES",
    "DEFAULT_COLLECTION",
    "DEFAULT_MAX_ALL_EPOCHS",
    "EE_HTTP_CONNECT_TIMEOUT_SEC",
    "EE_HTTP_MAX_RETRIES",
    "EE_HTTP_READ_TIMEOUT_SEC",
    "EE_INIT_READ_TIMEOUT_SEC",
    "LatLon",
    "SAFE_EXCEPTIONS",
    "build_parser",
    "dequantize_aef_image",
    "ee",
    "estimate_zoom_from_bounds",
    "extract_geojson_bounds_and_center",
    "generate_layer_manifest",
    "get_tile_url_and_mapid",
    "is_collection_quantized",
    "normalize_cli_argv",
    "parse_aoi_geometry",
    "parse_temporal_token",
    "resolve_epoch_image",
    "resolve_temporal_epochs",
    "scale_to_uint8_rgb",
    "validate_band_name",
    "verify_ee_auth",
    "visualize_aef",
]


@dataclasses.dataclass(frozen=True, kw_only=True)
class LatLon:
  """Validated WGS84 geographic coordinate with explicit lat and lon fields."""

  lat: float
  lon: float

  def __post_init__(self) -> None:
    if isinstance(self.lat, bool) or isinstance(self.lon, bool):
      raise ValueError(
          f"Invalid coordinates: (lon={self.lon}, lat={self.lat}). Latitude and"
          " longitude must be finite numbers."
      )
    lat = float(self.lat)
    lon = float(self.lon)
    if not (math.isfinite(lat) and math.isfinite(lon)):
      raise ValueError(
          f"Invalid coordinates: (lon={lon}, lat={lat}). Latitude and"
          " longitude must be finite numbers."
      )
    if abs(lat) > 90 or abs(lon) > 180:
      hint = (
          " Expected 'lon,lat' order — did you swap latitude and longitude?"
          if 90 < abs(lat) <= 180 and abs(lon) <= 90
          else ""
      )
      raise ValueError(
          f"Invalid coordinates: (lon={lon}, lat={lat}). Latitude must be in"
          f" range [-90, 90] and longitude in [-180, 180].{hint}"
      )
    object.__setattr__(self, "lat", lat)
    object.__setattr__(self, "lon", lon)

  def to_lon_lat(self) -> list[float]:
    """Returns [lon, lat] in GeoJSON / Earth Engine axis order."""
    return [self.lon, self.lat]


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


def verify_ee_auth(project_id: str | None = None) -> Any:
  """Initializes Earth Engine; requires ee-install-and-authenticate to have run."""
  try:
    with _bounded_socket_timeout(EE_INIT_READ_TIMEOUT_SEC):
      credentials, default_project = google.auth.default(
          scopes=["https://www.googleapis.com/auth/earthengine"]
      )
      project = (
          project_id
          or getattr(credentials, "quota_project_id", None)
          or default_project
      )
      transport = _TimeoutHttp(
          (EE_HTTP_CONNECT_TIMEOUT_SEC, EE_INIT_READ_TIMEOUT_SEC)
      )
      try:
        ee.data.setMaxRetries(EE_HTTP_MAX_RETRIES)
        ee.Initialize(
            credentials=credentials,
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
    return ee
  except (
      TimeoutError,
      ConnectionError,
      google.auth.exceptions.TransportError,
  ) as e:
    raise RuntimeError(
        "Earth Engine initialization timed out or lost network connectivity;"
        f" check your network connection and retry: {e}"
    ) from e
  except (
      google.auth.exceptions.GoogleAuthError,
      ee.EEException,
      OSError,
      ValueError,
  ) as e:
    raise RuntimeError(
        "Earth Engine initialization failed. Please run the"
        f" 'ee-install-and-authenticate' skill first: {e}"
    ) from e


def _filter_col_to_aoi(
    col: Any,
    sample_geom: Any = None,
    sample_point: LatLon | None = None,
) -> tuple[Any, str | None]:
  """Filters collection to an AOI geometry or coordinate point to avoid global catalog scans."""
  if col is None or (sample_geom is None and sample_point is None):
    return col, None
  loc_desc = (
      f"coordinate ({sample_point.lon}, {sample_point.lat})"
      if sample_point is not None
      else "requested AOI"
  )
  try:
    if sample_geom is not None:
      geom = sample_geom
    else:
      assert sample_point is not None
      geom = ee.Geometry.Point(sample_point.to_lon_lat())
    return col.filterBounds(geom), loc_desc
  except SAFE_EXCEPTIONS as e:
    print(
        f"Warning: Could not spatially filter collection to {loc_desc}: {e}."
        " Falling back to unfiltered collection.",
        file=sys.stderr,
    )
    return col, None


def _iso_date_to_ms(date_str: str) -> int:
  """Converts an ISO date string (YYYY-MM-DD) into UTC epoch milliseconds."""
  dt = datetime.datetime.fromisoformat(f"{date_str}T00:00:00+00:00")
  return int(dt.timestamp() * 1000)


def _ms_to_epoch_token(start_ms: int, end_ms: int) -> str:
  """Converts (system:time_start, system:time_end) ms into YYYY or YYYY-MM-DD..YYYY-MM-DD."""
  s = datetime.datetime.fromtimestamp(
      float(start_ms) / 1000.0, tz=datetime.timezone.utc
  )
  e = datetime.datetime.fromtimestamp(
      float(end_ms) / 1000.0, tz=datetime.timezone.utc
  )
  if (s.month, s.day, e.year - s.year, e.month, e.day) == (1, 1, 1, 1, 1):
    return f"{s.year:04d}"
  return f"{s:%Y-%m-%d}..{e:%Y-%m-%d}"


def _extract_time_pairs_and_count(
    col: Any,
) -> tuple[list[tuple[int, int]], int]:
  """Extracts (system:time_start, system:time_end) ms pairs and distinct image count."""
  distinct_col = col.distinct(["system:time_start", "system:time_end"]).sort(
      "system:time_start"
  )
  reduced = distinct_col.reduceColumns(
      ee.Reducer.toList(2), ["system:time_start", "system:time_end"]
  )
  info = ee.Dictionary({
      "count": distinct_col.size(),
      "pairs": reduced.get("list"),
  }).getInfo()
  if not isinstance(info, dict):
    return [], 0
  count = int(info.get("count") or 0)
  pairs = [
      (int(s), int(e))
      for s, e in (info.get("pairs") or [])
      if s is not None and e is not None
  ]
  return pairs, count


def _fetch_collection_intervals(
    col: Any,
    collection_id: str = DEFAULT_COLLECTION,
    sample_geom: Any = None,
    sample_point: LatLon | None = None,
) -> list[tuple[int, int]]:
  """Discovers unique sorted (start_ms, end_ms) epoch intervals from Earth Engine."""
  if col is None:
    raise ValueError(
        "Earth Engine collection cannot be None for epoch discovery."
    )
  sub, loc_desc = _filter_col_to_aoi(
      col, sample_geom=sample_geom, sample_point=sample_point
  )
  pairs, count = _extract_time_pairs_and_count(sub)
  if count == 0 and loc_desc is not None:
    print(
        f"Note: No embedding tiles intersect {loc_desc}; location may be in"
        " open water or outside collection coverage. Discovering epochs from"
        " the full collection."
    )
    pairs, count = _extract_time_pairs_and_count(col)

  if count == 0:
    raise ValueError(
        f"Collection '{collection_id}' returned no valid epochs (it may be"
        " empty or inaccessible)."
    )

  for s_ms, e_ms in pairs:
    if e_ms <= s_ms:
      raise ValueError(
          f"Collection '{collection_id}' contains an invalid epoch interval"
          f" where system:time_end ({e_ms}) <= system:time_start ({s_ms})."
      )

  if len(pairs) != count:
    raise ValueError(
        f"Collection '{collection_id}' is missing required 'system:time_start'"
        " or 'system:time_end' properties on its images."
    )
  return sorted(set(pairs))


def _intervals_to_tokens(intervals: Sequence[tuple[int, int]]) -> list[str]:
  """Converts (start_ms, end_ms) interval tuples into deduplicated epoch tokens."""
  return list(
      dict.fromkeys(_ms_to_epoch_token(s_ms, e_ms) for s_ms, e_ms in intervals)
  )


def validate_band_name(band: str) -> bool:
  """Validates that an embedding band name matches standard A00-A63 format."""
  return bool(re.fullmatch(r"A(0[0-9]|[1-5][0-9]|6[0-3])", band.strip()))


def _validate_annual_token(
    token_str: str,
    min_year: int,
    max_year: int,
) -> list[str]:
  """Validates an annual token or range against [min_year, max_year] without silent snapping."""
  s = token_str.strip()
  if s.lower() == "all":
    return [str(y) for y in range(min_year, max_year + 1)]

  if re.fullmatch(r"^\d{4}$", s):
    y = int(s)
    if y < min_year or y > max_year:
      nearest = min(max(y, min_year), max_year)
      raise ValueError(
          f"Requested year '{s}' is outside the available AlphaEarth catalog"
          f" range ({min_year} to {max_year}). Ask the user if they would like"
          f" to view the nearest available year ({nearest}) or another year"
          f" between {min_year} and {max_year}."
      )
    return [str(y)]

  m_yr = re.fullmatch(r"^(\d{4})(?:-|\.\.)(\d{4})$", s)
  if m_yr:
    y1, y2 = int(m_yr.group(1)), int(m_yr.group(2))
    if y1 > y2:
      raise ValueError(
          f"Invalid year range '{s}': start year ({y1}) must be <= end year"
          f" ({y2})."
      )
    if y1 < min_year or y2 > max_year:
      c_start = max(y1, min_year)
      c_end = min(y2, max_year)
      if c_start > c_end:
        suggestion = str(min(max(y1, min_year), max_year))
      elif c_start < c_end:
        suggestion = f"{c_start} to {c_end}"
      else:
        suggestion = str(c_start)
      raise ValueError(
          f"Requested year range '{s}' extends outside the available AlphaEarth"
          f" catalog range ({min_year} to {max_year}). Ask the user if they"
          f" would like to view {suggestion} instead."
      )
    return [str(y) for y in range(y1, y2 + 1)]

  years_found = [int(y) for y in re.findall(r"\b\d{4}\b", s)]
  if years_found:
    y_min = min(max(min(years_found), min_year), max_year)
    y_max = min(max(max(years_found), min_year), max_year)
    yr_label = str(y_min) if y_min == y_max else f"{y_min} to {y_max}"
    raise ValueError(
        f"Requested date '{s}' specifies a sub-annual period, but the"
        f" AlphaEarth annual catalog ({DEFAULT_COLLECTION}) only provides"
        f" full-year annual summaries ({min_year} to {max_year}). Ask the user"
        f" if they would like to view the full {yr_label} annual summary"
        " instead."
    )

  raise ValueError(
      f"Invalid date specification '{s}'. Specify a 4-digit year between"
      f" {min_year} and {max_year}, a year range, 'latest', or 'all'."
  )


def parse_temporal_token(
    token: str | int, *, expand_same_day: bool = True
) -> tuple[str, str, str]:
  """Parses a concrete temporal token into (start_date, end_date, label)."""
  s = str(token).strip()
  if ".." in s:
    parts = [p.strip() for p in s.split("..")]
    if len(parts) == 2:
      p0 = (
          parts[0]
          if re.fullmatch(r"^\d{4}-\d{2}-\d{2}$", parts[0])
          else parse_temporal_token(parts[0])[0]
      )
      p1_is_explicit_date = bool(
          re.fullmatch(r"^\d{4}-\d{2}-\d{2}$", parts[1])
      )
      p1 = (
          parts[1]
          if p1_is_explicit_date
          else parse_temporal_token(parts[1])[1]
      )
      d0 = datetime.date.fromisoformat(p0)
      d1 = datetime.date.fromisoformat(p1)
      if d1 < d0 or (d1 == d0 and not p1_is_explicit_date):
        raise ValueError(
            f"Invalid date range '{s}': start ({parts[0]}) must not be after"
            f" end ({parts[1]})."
        )
      if d1 == d0 and expand_same_day:
        p1 = (d0 + datetime.timedelta(days=1)).isoformat()
      return p0, p1, f"{parts[0]}..{parts[1]}"

  if re.fullmatch(r"^\d{4}-\d{4}$", s):
    y1, y2 = int(s[:4]), int(s[5:])
    if y1 > y2:
      raise ValueError(
          f"Invalid year range '{s}': start year ({y1}) must be <= end year"
          f" ({y2})."
      )
    return f"{y1:04d}-01-01", f"{y2 + 1:04d}-01-01", s

  if s.isdigit() and len(s) == 4:
    y = int(s)
    return f"{y}-01-01", f"{y + 1}-01-01", s

  if re.fullmatch(r"^\d{4}-\d{2}-\d{2}$", s):
    try:
      dt = datetime.date.fromisoformat(s)
      return s, (dt + datetime.timedelta(days=1)).isoformat(), s
    except ValueError as e:
      raise ValueError(f"Invalid calendar date '{s}': {e}") from e

  raise ValueError(
      f"Unrecognized temporal token '{s}'. Expected 'YYYY', 'YYYY-MM-DD',"
      " 'start..end', or 'latest'."
  )


def resolve_temporal_epochs(
    tokens_input: str | None,
    collection_id: str = DEFAULT_COLLECTION,
    col: Any = None,
    sample_point: LatLon | None = None,
    max_epochs: int | None = DEFAULT_MAX_ALL_EPOCHS,
    sample_geom: Any = None,
) -> tuple[list[str], int]:
  """Resolves a date spec into (epoch_tokens, total_matching_epochs)."""
  if max_epochs is not None and max_epochs < 0:
    raise ValueError(
        f"max_epochs ({max_epochs}) must be >= 0 (0 means unlimited)."
    )
  target_col = col if col is not None else ee.ImageCollection(collection_id)
  all_intervals = _fetch_collection_intervals(
      target_col,
      collection_id=collection_id,
      sample_geom=sample_geom,
      sample_point=sample_point,
  )
  all_tokens = _intervals_to_tokens(all_intervals)

  s_in = str(tokens_input).strip() if tokens_input is not None else ""
  if not s_in or s_in.lower() == "latest":
    return [all_tokens[-1]], 1

  if s_in.lower() == "all":
    total = len(all_tokens)
    if (
        collection_id == DEFAULT_COLLECTION
        or max_epochs is None
        or max_epochs == 0
    ):
      eff_cap = None
    else:
      eff_cap = max_epochs
    if eff_cap is not None and total > eff_cap:
      selected = all_tokens[-eff_cap:]
      epoch_word = "epoch" if len(selected) == 1 else "epochs"
      print(
          f"Note: Found {total} available epochs"
          f" ({all_tokens[0]} to {all_tokens[-1]}); displaying the latest"
          f" {len(selected)} contiguous {epoch_word}"
          f" ({selected[0]} to {selected[-1]}). Inform the user of the full"
          " available range and offer to focus on an earlier window or load"
          " all epochs (via --max_epochs 0)."
      )
      return selected, total
    return all_tokens, total

  raw_items = [x.strip() for x in s_in.split(",") if x.strip()]
  if not raw_items:
    raise ValueError(
        f"Invalid empty date specification '{s_in}'. Specify a year, date,"
        " date range, 'latest', or 'all'."
    )
  resolved: list[str] = []

  if collection_id == DEFAULT_COLLECTION:
    years = [
        int(ep[:4]) for ep in all_tokens if len(ep) >= 4 and ep[:4].isdigit()
    ]
    if not years:
      raise ValueError(
          "Could not determine available catalog years from collection"
          f" '{DEFAULT_COLLECTION}'."
      )
    min_ann_yr, max_ann_yr = min(years), max(years)
    for p in raw_items:
      for yr_tok in _validate_annual_token(
          p, min_year=min_ann_yr, max_year=max_ann_yr
      ):
        if yr_tok not in resolved:
          resolved.append(yr_tok)
    return resolved, len(resolved)

  for p in raw_items:
    st_d, en_d, _ = parse_temporal_token(p)
    q_start_ms = _iso_date_to_ms(st_d)
    q_end_ms = _iso_date_to_ms(en_d)
    matched = [
        (s_ms, e_ms)
        for s_ms, e_ms in all_intervals
        if s_ms < q_end_ms and e_ms > q_start_ms
    ]
    if matched:
      for d_tok in _intervals_to_tokens(matched):
        if d_tok not in resolved:
          resolved.append(d_tok)
      continue
    avail_desc = (
        all_tokens[0]
        if len(all_tokens) == 1
        else f"{all_tokens[0]} to {all_tokens[-1]}"
    )
    raise ValueError(
        f"Requested date '{p}' has no overlapping imagery in collection"
        f" '{collection_id}' (available epochs: {avail_desc}). Ask the"
        " user which available epoch they would like to view instead."
    )

  return resolved, len(resolved)


def is_collection_quantized(col: Any) -> bool:
  """Detects whether collection pixels are int8 quantized [-128, 127] via band A00 PixelType."""
  try:
    first_img = col.first()
    info = first_img.getInfo() if first_img is not None else None
    if isinstance(info, dict) and info.get("bands"):
      bands = info["bands"]
      target_band = next(
          (b for b in bands if b.get("id") == "A00"),
          bands[0],
      )
      dt = target_band.get("data_type") or {}
      return (
          dt.get("precision") == "int"
          and dt.get("min") == -128
          and dt.get("max") == 127
      )
  except SAFE_EXCEPTIONS as e:
    print(
        "Warning: Could not inspect collection band precision for"
        f" quantization check: {e}. Defaulting to float embeddings.",
        file=sys.stderr,
    )
  return False


def dequantize_aef_image(image: Any) -> Any:
  """Transforms raw 8-bit quantized integer embeddings to [-1, 1] floating-point domain."""
  valid_mask = image.neq(-128)
  float_img = image.toFloat()
  res = (
      float_img.divide(127.5)
      .pow(2)
      .multiply(float_img.signum())
      .updateMask(valid_mask)
  )
  return res.copyProperties(image, image.propertyNames())


def _filter_epoch(col: Any, start_iso: str, end_iso: str) -> Any:
  """Filters col to tiles belonging to the exact [start_iso, end_iso) epoch."""
  start_ms = _iso_date_to_ms(start_iso)
  end_ms = _iso_date_to_ms(end_iso)
  return col.filterDate(start_ms, start_ms + _MS_PER_DAY).filter(
      ee.Filter.And(
          ee.Filter.gte("system:time_end", end_ms),
          ee.Filter.lt("system:time_end", end_ms + _MS_PER_DAY),
      )
  )


def resolve_epoch_image(
    col: Any,
    epoch_token: str | int,
    aoi_geom: Any = None,
    bands: list[str] | None = None,
    clip: bool = False,
    dequantize: bool = False,
) -> tuple[Any, str]:
  """Cadence-agnostic temporal resolver returning (mosaic_image, label)."""
  if clip and aoi_geom is None:
    raise ValueError(
        "Boundary clipping (--clip) requires a valid Earth Engine geometry,"
        " but none could be constructed for the requested AOI."
    )
  target_bands = bands or BAND_NAMES
  start_date, end_date, label = parse_temporal_token(
      epoch_token, expand_same_day=False
  )
  sub = _filter_epoch(col, start_date, end_date)
  if clip:
    sub = sub.filterBounds(aoi_geom)
  sub = sub.select(target_bands)
  if dequantize:
    sub = sub.map(dequantize_aef_image)
  img = sub.mosaic()
  return (img.clip(aoi_geom) if clip else img), label


_GEOJSON_GEOMETRY_TYPES = frozenset({
    "Point",
    "MultiPoint",
    "LineString",
    "MultiLineString",
    "Polygon",
    "MultiPolygon",
})


def extract_geojson_bounds_and_center(
    data: Any,
) -> tuple[list[float] | None, LatLon | None]:
  """Extracts [min_lon, min_lat, max_lon, max_lat] and center LatLon from GeoJSON."""
  coords: list[LatLon] = []

  def _parse_position(pos: Any) -> LatLon:
    if (
        not isinstance(pos, (list, tuple))
        or len(pos) < 2
        or not isinstance(pos[0], (int, float))
        or not isinstance(pos[1], (int, float))
    ):
      raise ValueError(
          f"Invalid GeoJSON coordinate position: {pos!r}. Expected numeric"
          " [lon, lat]."
      )
    return LatLon(lat=pos[1], lon=pos[0])

  def _collect_positions(node: Any) -> None:
    if not isinstance(node, (list, tuple)):
      raise ValueError(
          f"Invalid GeoJSON coordinates: {node!r}. Expected coordinate array."
      )
    if not node:
      return
    if any(not isinstance(item, (list, tuple)) for item in node):
      coords.append(_parse_position(node))
    else:
      for item in node:
        _collect_positions(item)

  def _walk_geojson(obj: Any) -> None:
    if not isinstance(obj, dict):
      return
    gtype = obj.get("type")
    if gtype == "FeatureCollection":
      features = obj.get("features")
      if isinstance(features, list):
        for feat in features:
          _walk_geojson(feat)
    elif gtype == "Feature":
      _walk_geojson(obj.get("geometry"))
    elif gtype == "GeometryCollection":
      geometries = obj.get("geometries")
      if isinstance(geometries, list):
        for geom in geometries:
          _walk_geojson(geom)
    elif gtype in _GEOJSON_GEOMETRY_TYPES:
      _collect_positions(obj.get("coordinates"))
    elif "center_point" in obj:
      coords.append(_parse_position(obj.get("center_point")))

  _walk_geojson(data)
  if coords:
    lons = [c.lon for c in coords]
    lats = [c.lat for c in coords]
    bounds = [min(lons), min(lats), max(lons), max(lats)]
    center = LatLon(
        lat=(bounds[1] + bounds[3]) / 2.0,
        lon=(bounds[0] + bounds[2]) / 2.0,
    )
    return bounds, center
  return None, None


def _buffer_point(
    center: LatLon, buffer_km: float | None = 5.0
) -> tuple[Any, list[float], LatLon]:
  """Buffers a coordinate point in kilometers and computes bounding box offline."""
  b_km = buffer_km if buffer_km is not None else 5.0
  if not math.isfinite(b_km) or b_km <= 0:
    raise ValueError(f"buffer_km ({b_km}) must be a positive finite number.")
  d_lat = b_km / 111.32
  cos_lat = max(0.01, math.cos(math.radians(center.lat)))
  d_lon = b_km / (111.32 * cos_lat)
  bounds = [
      max(-180.0, center.lon - d_lon),
      max(-90.0, center.lat - d_lat),
      min(180.0, center.lon + d_lon),
      min(90.0, center.lat + d_lat),
  ]
  try:
    geom = ee.Geometry.Point(center.to_lon_lat()).buffer(b_km * 1000.0).bounds()
  except SAFE_EXCEPTIONS:
    geom = None
  return geom, bounds, center


def parse_aoi_geometry(
    aoi_input: str | dict[str, Any],
    buffer_km: float = 5.0,
) -> tuple[Any, list[float] | None, LatLon | None]:
  """Parses AOI inputs ('lon,lat', bbox, GeoJSON path/dict, or EE asset ID) into (ee.Geometry, bounds, center)."""
  if isinstance(aoi_input, str):
    aoi_path = pathlib.Path(aoi_input).expanduser()
    if aoi_path.is_file():
      aoi_input = json.loads(aoi_path.read_text(encoding="utf-8"))
    elif aoi_input.lower().endswith((
        ".geojson",
        ".json",
        ".shp",
        ".kml",
        ".gpkg",
        ".csv",
        ".parquet",
    )) or aoi_input.startswith(("./", "../", "/", "~")):
      raise FileNotFoundError(f"AOI file not found: '{aoi_input}'")

  if isinstance(aoi_input, dict):
    bounds, center = extract_geojson_bounds_and_center(aoi_input)
    if (
        bounds is not None
        and center is not None
        and bounds[0] == bounds[2]
        and bounds[1] == bounds[3]
    ):
      return _buffer_point(center, buffer_km)
    gtype = aoi_input.get("type")
    if gtype == "FeatureCollection":
      return ee.FeatureCollection(aoi_input).geometry(), bounds, center
    if gtype == "Feature":
      feat_geom = aoi_input.get("geometry")
      return (
          ee.Geometry(feat_geom) if feat_geom is not None else None,
          bounds,
          center,
      )
    return ee.Geometry(aoi_input), bounds, center

  if isinstance(aoi_input, str):
    if "/" in aoi_input or aoi_input.startswith(("projects/", "users/")):
      return ee.FeatureCollection(aoi_input).geometry(), None, None

    try:
      parts = [float(p.strip()) for p in aoi_input.split(",") if p.strip()]
    except ValueError:
      parts = []

    if len(parts) == 2:
      return _buffer_point(LatLon(lat=parts[1], lon=parts[0]), buffer_km)
    if len(parts) == 4:
      min_lon, min_lat, max_lon, max_lat = parts
      if not all(math.isfinite(v) for v in parts):
        raise ValueError(
            f"Invalid bounding box coordinates: {parts}. Coordinates must be"
            " finite numbers."
        )
      if (
          abs(min_lat) > 90
          or abs(max_lat) > 90
          or abs(min_lon) > 180
          or abs(max_lon) > 180
      ):
        swapped_valid = (
            abs(min_lat) <= 180
            and abs(max_lat) <= 180
            and abs(min_lon) <= 90
            and abs(max_lon) <= 90
        )
        hint = ""
        if swapped_valid:
          hint = (
              " Expected 'min_lon,min_lat,max_lon,max_lat' order — did you swap"
              " latitude and longitude?"
          )
        raise ValueError(
            f"Invalid bounding box coordinates: {parts}. Latitude must be in"
            f" range [-90, 90] and longitude in [-180, 180].{hint}"
        )
      if min_lon >= max_lon or min_lat >= max_lat:
        raise ValueError(
            f"Invalid bounding box coordinates: {parts}. min_lon must be"
            " strictly less than max_lon and min_lat strictly less than"
            " max_lat."
        )
      center = LatLon(
          lat=(min_lat + max_lat) / 2.0,
          lon=(min_lon + max_lon) / 2.0,
      )
      try:
        geom = ee.Geometry.BBox(min_lon, min_lat, max_lon, max_lat)
      except SAFE_EXCEPTIONS:
        geom = None
      return geom, [min_lon, min_lat, max_lon, max_lat], center

    raise ValueError(
        f"Unrecognized AOI specification: '{aoi_input}'. Expected coordinates"
        " ('lon,lat' or 'min_lon,min_lat,max_lon,max_lat'), a GeoJSON path, or"
        " an Earth Engine asset ID. If referencing a named place (e.g."
        f" '{aoi_input}'), resolve to geographic coordinates ('lon,lat') first."
    )

  raise ValueError(f"Unrecognized AOI specification: {aoi_input}")


def estimate_zoom_from_bounds(
    bounds: list[float] | None, default_zoom: int = 13
) -> int:
  """Estimates an appropriate Web Mercator integer zoom level from bounding box."""
  if not bounds or len(bounds) != 4:
    return default_zoom
  delta = max(abs(bounds[2] - bounds[0]), abs(bounds[3] - bounds[1]))
  return (
      max(2, min(16, int(math.floor(math.log2(360.0 / delta)))))
      if delta > 0
      else default_zoom
  )


def normalize_cli_argv(argv: list[str]) -> list[str]:
  """Normalizes negative coordinate CLI arguments so argparse does not treat them as flags."""
  clean_argv, i = [], 0
  while i < len(argv):
    arg = argv[i]
    if (
        arg in ("--center_point", "--aoi")
        and i + 1 < len(argv)
        and not argv[i + 1].startswith("--")
    ):
      clean_argv.append(f"{arg}={argv[i + 1]}")
      i += 2
    else:
      clean_argv.append(arg)
      i += 1
  return clean_argv


def _validate_stretch_params(
    min_val: float, max_val: float, gamma: float
) -> None:
  """Validates finite min_val < max_val and positive finite gamma."""
  if not math.isfinite(min_val) or not math.isfinite(max_val):
    raise ValueError(
        f"min_val ({min_val}) and max_val ({max_val}) must be finite numbers."
    )
  if min_val >= max_val:
    raise ValueError(
        f"min_val ({min_val}) must be strictly less than max_val ({max_val})."
    )
  if not math.isfinite(gamma) or gamma <= 0:
    raise ValueError(f"gamma ({gamma}) must be a positive finite number.")


def scale_to_uint8_rgb(
    image: ee.Image,
    bands: Sequence[str] | None = None,
    min_val: float = -0.35,
    max_val: float = 0.35,
    gamma: float = 1.1,
    aoi_geom: ee.Geometry | None = None,
    clip: bool = False,
) -> ee.Image:
  """Applies zero-centered symmetric scaling from latent values to uint8 [0, 255] RGB."""
  _validate_stretch_params(min_val, max_val, gamma)
  if clip and aoi_geom is None:
    raise ValueError(
        "Boundary clipping (--clip) requires a valid Earth Engine geometry,"
        " but none could be constructed for the requested AOI."
    )
  target_bands: list[Any] = list(bands)[:3] if bands is not None else [0, 1, 2]
  out_img = (
      image.select(target_bands)
      .unitScale(min_val, max_val)
      .clamp(0, 1)
      .pow(1.0 / gamma)
      .multiply(255)
      .byte()
      .rename(["R", "G", "B"])
  )
  if clip:
    out_img = out_img.clip(aoi_geom)
  return out_img


def get_tile_url_and_mapid(image: ee.Image) -> tuple[str, str]:
  """Retrieves cloud XYZ tile URL template and map ID from an Earth Engine Image."""
  mid = image.getMapId()
  mid_str = mid.get("mapid", "")
  tile_url = (
      f"https://earthengine.googleapis.com/v1/{mid_str}/tiles/{{z}}/{{x}}/{{y}}"
      if mid_str
      else mid["tile_fetcher"].url_format
  )
  return tile_url, mid_str


def _get_mode_explainer(
    mode: str,
    bands: list[str] | None = None,
    temporal_band: str = "A05",
) -> tuple[str, str]:
  """Returns (colors_desc, dimensions_desc) for the layer manifest."""
  if mode == "temporal":
    t_band = (
        bands[0] if (bands and len(bands) == 1) else (temporal_band or "A05")
    )
    return (
        (
            "Neutral gray/white indicates stability; chromatic color shifts"
            " highlight land cover transitions over time."
        ),
        f"1 embedding dimension ({t_band}) across 3 observation epochs",
    )
  return (
      (
          "Similar colors represent similar surface and environmental"
          " characteristics."
      ),
      "3 of 64 embedding dimensions",
  )


def generate_layer_manifest(
    tile_url: str,
    mapid: str,
    layer_title: str,
    center_lon: float = 0.0,
    center_lat: float = 0.0,
    zoom: int | None = None,
    bounds: list[float] | None = None,
    mode: str = "custom",
    collection_id: str = DEFAULT_COLLECTION,
    year: str | int = "latest",
    bands: list[str] | None = None,
    min_val: float = -0.35,
    max_val: float = 0.35,
    gamma: float = 1.1,
    dequantized: bool = False,
    clip: bool = False,
    total_matching_epochs: int | None = None,
) -> dict[str, Any]:
  """Generates a standard Earth Engine layer manifest dictionary."""
  eff_yr = str(year)
  eff_zoom = zoom if zoom is not None else estimate_zoom_from_bounds(bounds, 13)
  ep_parts = [p.strip() for p in eff_yr.split("/") if p.strip()]
  if len(ep_parts) > 3:
    first_ep = ep_parts[0].split("..")[0].strip()
    last_ep = ep_parts[-1].split("..")[-1].strip()
    yr_slug = f"{first_ep}_to_{last_ep}_{len(ep_parts)}epochs"
  else:
    yr_slug = "_".join(ep_parts) if ep_parts else eff_yr
  clean_year = re.sub(r"[^A-Za-z0-9_-]+", "_", yr_slug).strip("_")
  layer_id = (
      f"aef_{mode}_{clean_year}_{abs(int(center_lat * 100))}_{abs(int(center_lon * 100))}"
  )
  colors_desc, dims_desc = _get_mode_explainer(mode, bands)
  metadata: dict[str, Any] = {
      "collection": collection_id,
      "dataset_type": "alphaearth_satellite_embedding",
      "mode": mode,
      "year": eff_yr,
      "dequantized": dequantized,
      "clipped": clip,
      "bands": (
          bands or (["A02", "A01", "A00"] if mode == "custom" else None)
      ),
      "explainer": {
          "dimensions": dims_desc,
          "color_interpretation": colors_desc,
      },
      "created_at_utc": (
          datetime.datetime.now(datetime.timezone.utc).isoformat()
      ),
  }
  if total_matching_epochs is not None:
    metadata["total_matching_epochs"] = total_matching_epochs
  return {
      "layer_id": layer_id,
      "display_name": layer_title,
      "tile_url": tile_url,
      "mapid": mapid,
      "viewport": {
          "center": [center_lon, center_lat],
          "zoom": eff_zoom,
          "bounds": None if zoom is not None else bounds,
      },
      "vis_params": {
          "bands": ["R", "G", "B"],
          "min": min_val,
          "max": max_val,
          "gamma": gamma,
      },
      "metadata": metadata,
  }


def visualize_aef(
    aoi: str | None = None,
    center_point: str | None = None,
    buffer_km: float | None = None,
    zoom: int | None = None,
    mode: str = "custom",
    bands: str | None = None,
    temporal_band: str | None = None,
    dates: str | None = None,
    min_val: float = -0.35,
    max_val: float = 0.35,
    gamma: float = 1.1,
    collection: str = DEFAULT_COLLECTION,
    clip: bool = False,
    output: str | None = None,
    project: str | None = None,
    dequantize: str = "auto",
    max_epochs: int | None = DEFAULT_MAX_ALL_EPOCHS,
) -> dict[str, Any]:
  """Renders AEF false color RGB visualizations and layer manifests."""
  if mode not in ("custom", "temporal"):
    raise ValueError(
        f"Invalid mode '{mode}'. Supported modes are 'custom' and 'temporal'."
    )

  _validate_stretch_params(min_val, max_val, gamma)

  if buffer_km is not None and (not math.isfinite(buffer_km) or buffer_km <= 0):
    raise ValueError(
        f"buffer_km ({buffer_km}) must be a positive finite number."
    )

  if max_epochs is not None and max_epochs < 0:
    raise ValueError(
        f"max_epochs ({max_epochs}) must be >= 0 (0 means unlimited)."
    )

  if zoom is not None and not 0 <= zoom <= 20:
    raise ValueError(f"zoom ({zoom}) must be between 0 and 20.")

  if aoi is not None and center_point is not None:
    raise ValueError(
        "Cannot specify both --aoi and --center_point; provide only one"
        " location argument."
    )
  if aoi is not None and not aoi.strip():
    raise ValueError("Invalid empty --aoi specification.")
  if center_point is not None and not center_point.strip():
    raise ValueError("Invalid empty --center_point specification.")

  eff_dates = dates
  b_list: list[str] = ["A02", "A01", "A00"]
  eff_t_band = "A05"

  if mode == "custom":
    if temporal_band is not None:
      raise ValueError(
          f"Received temporal band '{temporal_band}', but mode is 'custom'.\n "
          " - To track change across 3 dates on this band, specify --mode"
          f" temporal (e.g. --mode temporal --temporal_band {temporal_band}"
          f" --dates {eff_dates or '2021,2023,2025'}).\n  - To visualize a"
          " custom 3-axis false-color composite, specify exactly 3 bands using"
          " --bands (e.g. --bands A02,A01,A00)."
      )
    raw_bands = "A02,A01,A00" if bands is None else bands
    b_list = [b.strip() for b in raw_bands.split(",") if b.strip()]
    if len(b_list) != 3:
      raise ValueError(
          "Custom RGB visualization requires exactly 3 embedding bands, got"
          f" {len(b_list)}: '{raw_bands}'."
      )
    for b in b_list:
      if not validate_band_name(b):
        raise ValueError(
            f"Invalid AEF embedding band '{b}'. Expected format 'A00'-'A63'."
        )
  if mode == "temporal":
    if temporal_band is not None and bands is not None:
      raise ValueError(
          f"Cannot specify both --bands ('{bands}') and --temporal_band"
          f" ('{temporal_band}') in temporal mode. Specify a single band using"
          " only --temporal_band (e.g. --temporal_band A05) or --bands."
      )
    if bands is not None:
      t_band_parts = [b.strip() for b in bands.split(",") if b.strip()]
      if len(t_band_parts) > 1:
        raise ValueError(
            "Multi-temporal change mode tracks a single embedding axis across 3"
            f" observation epochs, but received multiple bands: '{bands}'.\n  "
            " Specify a single band (e.g. --temporal_band A05 or --bands"
            " A05).\n   To compare 3-axis false-color across multiple dates,"
            " use default custom mode: --dates"
            f" {eff_dates or '2021,2023,2025'}."
        )
      if not t_band_parts:
        raise ValueError(
            f"Invalid empty temporal band specification '{bands}'. Expected"
            " format 'A00'-'A63'."
        )
      eff_t_band = t_band_parts[0]
    else:
      eff_t_band = "A05" if temporal_band is None else temporal_band.strip()
    if not validate_band_name(eff_t_band):
      raise ValueError(
          f"Invalid temporal AEF embedding band '{eff_t_band}'. Expected format"
          " 'A00'-'A63'."
      )

  target_aoi = aoi if aoi is not None else center_point
  if clip and not target_aoi:
    raise ValueError(
        "Boundary clipping (--clip) requires an area of interest (--aoi or"
        " --center_point)."
    )

  out_path = pathlib.Path(output).expanduser().resolve() if output else None
  if out_path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
  print("=== AEF False Color RGB Visualizer ===")
  verify_ee_auth(project)

  default_center = LatLon(lat=20.0, lon=0.0)
  aoi_geom: Any = None
  bbox_coords: list[float] | None = None
  center_coords: LatLon | None = None
  if target_aoi:
    aoi_geom, bbox_coords, center_coords = parse_aoi_geometry(
        target_aoi, buffer_km=buffer_km if buffer_km is not None else 5.0
    )
    if clip and aoi_geom is None:
      raise ValueError(
          "Boundary clipping (--clip) was requested, but a valid Earth Engine"
          f" geometry could not be constructed from '{target_aoi}'."
      )
    if (bbox_coords is None or center_coords is None) and aoi_geom is not None:
      try:
        b = aoi_geom.bounds().coordinates().getInfo()
        if (
            b
            and len(b) > 0
            and len(b[0]) >= 4
            and all(
                isinstance(pt, (list, tuple)) and len(pt) >= 2 for pt in b[0]
            )
        ):
          pts = [LatLon(lat=pt[1], lon=pt[0]) for pt in b[0]]
          lons = [p.lon for p in pts]
          lats = [p.lat for p in pts]
          cand_bbox = [min(lons), min(lats), max(lons), max(lats)]
          cand_center = LatLon(
              lat=(cand_bbox[1] + cand_bbox[3]) / 2.0,
              lon=(cand_bbox[0] + cand_bbox[2]) / 2.0,
          )
          if bbox_coords is None:
            bbox_coords = cand_bbox
          if center_coords is None:
            center_coords = cand_center
      except SAFE_EXCEPTIONS:
        # Best-effort bounds query; keeps default viewport center/zoom on error.
        pass
  eff_center = center_coords or default_center
  if (
      not target_aoi
      and zoom is None
      and bbox_coords is None
      and eff_center == default_center
  ):
    zoom = 4

  col = ee.ImageCollection(collection)
  deq_arg = str(dequantize).strip().lower()
  if deq_arg == "true":
    is_quantized = True
  elif deq_arg == "false" or collection == DEFAULT_COLLECTION:
    is_quantized = False
  else:
    is_quantized = is_collection_quantized(col)
  if is_quantized:
    print(
        "Note: Detected quantized integer embeddings. Applying automatic"
        " dequantization."
    )

  layers_data: list[dict[str, Any]] = []
  sample_pt = center_coords if target_aoi else None
  ep_kw = {
      "aoi_geom": aoi_geom,
      "clip": clip,
      "dequantize": is_quantized,
  }
  sc_kw = {
      "min_val": min_val,
      "max_val": max_val,
      "gamma": gamma,
  }

  capped_total_epochs: int | None = None
  if mode == "temporal":
    if eff_dates is not None and str(eff_dates).strip().lower() != "latest":
      t_dates = eff_dates
    else:
      t_dates = "all"
    tokens, _ = resolve_temporal_epochs(
        t_dates,
        collection_id=collection,
        col=col,
        sample_point=sample_pt,
        sample_geom=aoi_geom,
        max_epochs=None,
    )
    if len(tokens) > 3:
      selected = [tokens[0], tokens[len(tokens) // 2], tokens[-1]]
      print(
          f"Note: Subsampled {len(tokens)} epochs to 3 representative epochs"
          f" for RGB temporal mapping: {selected}."
      )
      tokens = selected
    if len(tokens) != 3:
      raise ValueError(
          "Multi-temporal RGB visualization requires 3 observation"
          f" epochs, got {len(tokens)}: {tokens}."
      )
    imgs, labels = [], []
    for tok in tokens:
      img_ep, lbl_ep = resolve_epoch_image(
          col, tok, bands=[eff_t_band], **ep_kw
      )
      imgs.append(img_ep)
      labels.append(lbl_ep)
    manifest_year, meta_bands = "/".join(labels), [eff_t_band]
    rgb_image = ee.Image.cat([
        imgs[0].select([eff_t_band], ["R_band"]),
        imgs[1].select([eff_t_band], ["G_band"]),
        imgs[2].select([eff_t_band], ["B_band"]),
    ])
    layer_title = f"AEF Multi-Temporal ({eff_t_band}: {'/'.join(labels)})"
    scaled_rgb = scale_to_uint8_rgb(
        rgb_image, ["R_band", "G_band", "B_band"], **sc_kw
    )
    tile_url, mapid_str = get_tile_url_and_mapid(scaled_rgb)
    layers_data = [{
        "title": layer_title,
        "label": manifest_year,
        "tile_url": tile_url,
        "mapid": mapid_str,
        "active": True,
    }]
  else:
    epoch_tokens, total_matching = resolve_temporal_epochs(
        eff_dates,
        collection_id=collection,
        col=col,
        sample_point=sample_pt,
        sample_geom=aoi_geom,
        max_epochs=max_epochs,
    )
    if total_matching > len(epoch_tokens):
      capped_total_epochs = total_matching
    elif (
        collection != DEFAULT_COLLECTION
        and len(epoch_tokens) > DEFAULT_MAX_ALL_EPOCHS
    ):
      print(
          f"Note: Matched {len(epoch_tokens)} overlapping epochs"
          f" ({epoch_tokens[0]} to {epoch_tokens[-1]}); generating all"
          f" {len(epoch_tokens)} layers."
      )
    meta_bands = b_list
    if len(epoch_tokens) > 1:
      print(
          f"Generating multi-epoch layers for {len(epoch_tokens)} epochs...",
          flush=True,
      )
    epoch_specs: list[tuple[str, str, Any]] = []
    for tok in epoch_tokens:
      img_ep, lbl_ep = resolve_epoch_image(col, tok, bands=b_list, **ep_kw)
      ep_title = (
          f"AEF False Color ({b_list[0]}/{b_list[1]}/{b_list[2]}, {lbl_ep})"
      )
      epoch_specs.append(
          (ep_title, lbl_ep, scale_to_uint8_rgb(img_ep, b_list, **sc_kw))
      )
    scaled_imgs = [spec[2] for spec in epoch_specs]
    if len(scaled_imgs) <= 1:
      resolved_tiles = [get_tile_url_and_mapid(img) for img in scaled_imgs]
    else:
      with futures.ThreadPoolExecutor(
          max_workers=min(8, len(scaled_imgs))
      ) as pool:
        resolved_tiles = list(pool.map(get_tile_url_and_mapid, scaled_imgs))
    for idx_t, ((ep_title, lbl_ep, _), (t_url, m_id)) in enumerate(
        zip(epoch_specs, resolved_tiles, strict=True), 1
    ):
      layers_data.append({
          "title": ep_title,
          "label": lbl_ep,
          "tile_url": t_url,
          "mapid": m_id,
          "active": idx_t == len(epoch_tokens),
      })
    tile_url, mapid_str = layers_data[-1]["tile_url"], layers_data[-1]["mapid"]
    manifest_year = (
        "/".join(l["label"] for l in layers_data)
        if len(layers_data) > 1
        else layers_data[-1]["label"]
    )
    layer_title = (
        "AEF Multi-Epoch False Color"
        if len(epoch_tokens) > 1
        else layers_data[-1]["title"]
    )

  manifest = generate_layer_manifest(
      tile_url,
      mapid_str,
      layer_title,
      eff_center.lon,
      eff_center.lat,
      zoom,
      bbox_coords,
      mode,
      collection,
      manifest_year,
      meta_bands,
      min_val,
      max_val,
      gamma,
      is_quantized,
      clip,
      total_matching_epochs=capped_total_epochs,
  )
  if len(layers_data) > 1:
    manifest["layers"] = layers_data
  bands_str = ",".join(meta_bands) if meta_bands else ""
  if out_path:
    out_path.write_text(
        json.dumps(manifest, indent=2, allow_nan=False), encoding="utf-8"
    )
    print(f"Generated Layer Manifest JSON to {output}")
  print(
      f"   Resolved Epoch(s): {manifest_year} | Mode: {mode} | Bands:"
      f" {bands_str}"
  )
  print(f"   Tile URL: {tile_url}")
  return manifest


def build_parser() -> argparse.ArgumentParser:
  """Constructs the CLI argument parser for AEF False Color RGB Visualizer."""
  parser = argparse.ArgumentParser(description="AEF False Color RGB Visualizer")
  parser.add_argument(
      "--aoi",
      type=str,
      default=None,
      help=(
          "Bounding box ('min_lon,min_lat,max_lon,max_lat'), GeoJSON path,"
          " or Earth Engine FeatureCollection asset ID."
      ),
  )
  parser.add_argument(
      "--center_point",
      type=str,
      default=None,
      help="Target center coordinate as 'lon,lat'.",
  )
  parser.add_argument(
      "--clip",
      action="store_true",
      default=False,
      help="Mask output imagery strictly to the --aoi boundary.",
  )
  parser.add_argument(
      "--buffer_km",
      type=float,
      default=None,
      help="Viewport buffer radius in kilometers around --center_point.",
  )
  parser.add_argument(
      "--zoom",
      type=int,
      default=None,
      help=(
          "Explicit initial Web Mercator zoom level override"
          " (0=world to 20=building)."
      ),
  )
  parser.add_argument(
      "--mode",
      choices=["custom", "temporal"],
      default="custom",
      help="Visualization mode: 'custom' (3-band RGB) or 'temporal' (3-epoch).",
  )
  parser.add_argument(
      "--bands",
      type=str,
      default=None,
      help=(
          "Three comma-separated AEF bands for custom RGB mode"
          " (default: A02,A01,A00)."
      ),
  )
  parser.add_argument(
      "--temporal_band",
      type=str,
      default=None,
      help="Single AEF band for 3-epoch temporal change mode (default: A05).",
  )
  parser.add_argument(
      "--dates",
      type=str,
      default=None,
      help=(
          "Observation epoch(s): single year/date, comma-separated list,"
          " 'start..end' range, 'latest' (default in custom mode), or 'all'"
          " (default in temporal mode, subsampled to [first, middle, last])."
      ),
  )
  parser.add_argument(
      "--min_val",
      type=float,
      default=-0.35,
      help="Minimum value for symmetric stretch (default: -0.35).",
  )
  parser.add_argument(
      "--max_val",
      type=float,
      default=0.35,
      help="Maximum value for symmetric stretch (default: 0.35).",
  )
  parser.add_argument(
      "--gamma",
      type=float,
      default=1.1,
      help="Gamma contrast correction factor (default: 1.1).",
  )
  parser.add_argument(
      "--collection",
      type=str,
      default=DEFAULT_COLLECTION,
      help=f"Earth Engine ImageCollection ID (default: {DEFAULT_COLLECTION}).",
  )
  parser.add_argument(
      "--dequantize",
      choices=["auto", "true", "false"],
      default="auto",
      help="Dequantize int8 embeddings to float (default: 'auto').",
  )
  parser.add_argument(
      "--max_epochs",
      type=int,
      default=DEFAULT_MAX_ALL_EPOCHS,
      help=(
          "Maximum contiguous recent epochs rendered for '--dates all' on"
          f" custom collections (default: {DEFAULT_MAX_ALL_EPOCHS}; 0 for"
          " unlimited)."
      ),
  )
  parser.add_argument(
      "--output",
      type=str,
      required=True,
      help="Destination file path for the generated JSON layer manifest.",
  )
  parser.add_argument(
      "--project",
      type=str,
      default=None,
      help="Optional Google Cloud Project ID override for Earth Engine.",
  )
  return parser


def main() -> None:
  parser = build_parser()
  args = parser.parse_args(normalize_cli_argv(sys.argv[1:]))
  try:
    visualize_aef(**vars(args))
  except (*SAFE_EXCEPTIONS, FileNotFoundError, OSError) as e:
    err_msg = str(e)
    if "did not match any bands" in err_msg or "Pattern 'A00'" in err_msg:
      print(
          "\nError: Earth Engine failed to find embedding bands:"
          f" {e}\nDiagnostic Tip: Verify collection covers requested temporal"
          " range/AOI.",
          file=sys.stderr,
      )
    else:
      print(f"\nError: {e}", file=sys.stderr)
    sys.exit(2 if "Ask the user" in err_msg else 1)


if __name__ == "__main__":
  main()
