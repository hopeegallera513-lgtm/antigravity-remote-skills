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
#     "geopandas",
#     "google-auth",
#     "httplib2",
#     "numpy",
#     "pandas",
#     "requests",
#     "shapely",
# ]
# ///
"""Unified CLI and micro-batched streaming sampler for AlphaEarth Foundations embeddings."""

import argparse
from collections.abc import Iterator, Sequence
from concurrent import futures
import contextlib
import datetime
import json
import math
import os
import random
import socket
import sys
import threading
import time
from typing import Any, NoReturn

import ee
import geopandas as gpd
import google.auth
import google.auth.exceptions
import httplib2
import numpy as np
import pandas as pd
import requests
import shapely
import shapely.errors
import shapely.geometry
import shapely.wkt

DEFAULT_COLLECTION_ID = 'GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL'
DEFAULT_BAND_NAMES = [f'A{i:02d}' for i in range(64)]
MS_PER_DAY = 86_400_000
POINT_BATCH_SIZE = 200
POLYGON_BATCH_SIZE = 10
DEFAULT_MAX_WORKERS = 8
EE_HTTP_CONNECT_TIMEOUT_SEC = 10.0
EE_INIT_READ_TIMEOUT_SEC = 30.0
EE_HTTP_READ_TIMEOUT_SEC = 120.0
EE_HTTP_MAX_RETRIES = 3
_SOCKET_TIMEOUT_LOCK = threading.Lock()

INTERNAL_PROPERTIES = ('_aef_row_idx', '_aef_sample_id')
SUPPORTED_INPUT_EXTENSIONS = ('.csv', '.geojson', '.shp', '.zip')
_WKT_TYPE_TOKENS = frozenset({
    'POINT',
    'LINESTRING',
    'POLYGON',
    'MULTIPOINT',
    'MULTILINESTRING',
    'MULTIPOLYGON',
    'GEOMETRYCOLLECTION',
})


class SamplerError(Exception):
  """User-facing validation, disambiguation, or runtime error."""


def fail(message: str) -> NoReturn:
  """Prints a formatted diagnostic message to stderr and exits with code 1."""
  print(f'\nError: {message}\n', file=sys.stderr)
  sys.exit(1)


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
      method: str = 'GET',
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
    resp_headers['status'] = str(resp.status_code)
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


def initialize_earth_engine(project_id: str | None = None) -> None:
  """Initializes Earth Engine on the standard endpoint using Application Default Credentials."""
  try:
    with _bounded_socket_timeout(EE_INIT_READ_TIMEOUT_SEC):
      credentials, default_project = google.auth.default(
          scopes=['https://www.googleapis.com/auth/earthengine']
      )
      project = (
          project_id
          or getattr(credentials, 'quota_project_id', None)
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
  except (
      TimeoutError,
      ConnectionError,
      google.auth.exceptions.TransportError,
  ) as e:
    raise SamplerError(
        'Earth Engine initialization timed out or lost network connectivity;'
        f' check your network connection and retry: {e}'
    ) from e
  except (
      google.auth.exceptions.GoogleAuthError,
      ee.EEException,
      OSError,
      ValueError,
  ) as e:
    raise SamplerError(
        'Earth Engine initialization failed. Read and follow the'
        " 'ee-install-and-authenticate' skill to authenticate and configure"
        f' your Cloud project: {e}'
    ) from e


def _extract_time_pairs_and_count(
    target_col: Any,
) -> tuple[list[tuple[int, int]], int]:
  """Extracts server-paired (system:time_start, system:time_end) ms pairs and distinct image count."""
  distinct_col = target_col.distinct(
      ['system:time_start', 'system:time_end']
  ).sort('system:time_start')
  reduced = distinct_col.reduceColumns(
      ee.Reducer.toList(2), ['system:time_start', 'system:time_end']
  )
  info = ee.Dictionary({
      'count': distinct_col.size(),
      'pairs': reduced.get('list'),
  }).getInfo()
  if not isinstance(info, dict):
    return [], 0
  count = int(info.get('count') or 0)
  raw_pairs = info.get('pairs')
  if not isinstance(raw_pairs, list):
    return [], count
  pairs = [
      (int(pair[0]), int(pair[1]))
      for pair in raw_pairs
      if isinstance(pair, (list, tuple))
      and len(pair) == 2
      and pair[0] is not None
      and pair[1] is not None
  ]
  return pairs, count


def format_epochs_summary(epochs: Sequence[tuple[str, str]]) -> str:
  """Formats available (start_iso, end_iso) epoch tuples for diagnostic messages."""
  if not epochs:
    return 'none'
  if len(epochs) <= 12:
    return ', '.join(f'{s}..{e}' for s, e in epochs)
  first_s, first_e = epochs[0]
  last_s, last_e = epochs[-1]
  return f'{first_s}..{first_e} to {last_s}..{last_e} ({len(epochs)} epochs)'


def _ms_to_iso(ms: int) -> str:
  """Converts UTC epoch milliseconds into a YYYY-MM-DD ISO date string."""
  return datetime.datetime.fromtimestamp(
      ms / 1000.0, tz=datetime.timezone.utc
  ).strftime('%Y-%m-%d')


def inspect_collection_epochs(
    collection_id: str = DEFAULT_COLLECTION_ID,
) -> dict[str, Any]:
  """Introspects available (start_iso, end_iso) epoch intervals of an ImageCollection."""
  col = ee.ImageCollection(collection_id)
  pairs, count = _extract_time_pairs_and_count(col)

  if count == 0:
    raise SamplerError(
        f"Collection '{collection_id}' returned no images or timestamps. Verify"
        ' the ImageCollection ID and read permissions.'
    )

  for s_ms, e_ms in pairs:
    if e_ms <= s_ms:
      raise SamplerError(
          f"Collection '{collection_id}' contains an invalid epoch interval"
          f' where system:time_end ({e_ms}) <= system:time_start ({s_ms}).'
      )

  if len(pairs) != count:
    raise SamplerError(
        f"Collection '{collection_id}' is missing required 'system:time_start'"
        " or 'system:time_end' properties on its images."
    )

  epochs = list(
      dict.fromkeys(
          (_ms_to_iso(s_ms), _ms_to_iso(e_ms))
          for s_ms, e_ms in sorted(set(pairs))
      )
  )
  return {'collection': collection_id, 'epochs': epochs}


def is_collection_quantized(col: Any) -> bool:
  """Detects whether collection pixels are int8 quantized [-128, 127] based on server-side PixelType."""
  try:
    first_img = col.first()
    info = first_img.getInfo() if first_img is not None else None
    if isinstance(info, dict) and 'bands' in info and info['bands']:
      bands = info['bands']
      target_band = next(
          (b for b in bands if b.get('id') == 'A00'),
          bands[0],
      )
      dt = target_band.get('data_type') or {}
      return (
          dt.get('precision') == 'int'
          and dt.get('min') == -128
          and dt.get('max') == 127
      )
  except ee.EEException as e:
    print(
        'Warning: Could not inspect collection band precision for'
        f' quantization check: {e}. Defaulting to float embeddings.',
        file=sys.stderr,
    )
  return False


def dequantize_aef_image(image: Any) -> Any:
  """Transforms raw 8-bit quantized integer embeddings to [-1, 1] floating-point domain."""
  valid_mask = image.neq(-128)
  float_img = image.toFloat()
  return (
      float_img.divide(127.5)
      .pow(2)
      .multiply(float_img.signum())
      .updateMask(valid_mask)
  )


def validate_wgs84_bounds(
    min_x: float,
    min_y: float,
    max_x: float,
    max_y: float,
    label: str,
    require_bbox_order: bool = False,
    hint: str = '',
) -> None:
  """Validates WGS84 degree bounds and bbox order, raising SamplerError."""
  hint_suffix = f' {hint}' if hint else ''
  if not all(math.isfinite(v) for v in (min_x, min_y, max_x, max_y)):
    raise SamplerError(
        f'Coordinates in {label} contain non-finite (NaN/Inf) values. Ask the'
        ' user to verify the coordinate values and `--crs` before'
        f' re-running.{hint_suffix}'
    )
  coords_in_wgs84 = (
      -180.0 <= min_x <= 180.0
      and -180.0 <= max_x <= 180.0
      and -90.0 <= min_y <= 90.0
      and -90.0 <= max_y <= 90.0
  )
  if not coords_in_wgs84:
    raise SamplerError(
        f'Coordinates in {label} exceed WGS84 degree bounds (lon [-180, 180],'
        f' lat [-90, 90]): observed x=[{min_x:.4f}, {max_x:.4f}],'
        f' y=[{min_y:.4f}, {max_y:.4f}]. Ask the user to confirm the coordinate'
        f' system or coordinate order before re-running.{hint_suffix}'
    )
  if require_bbox_order and (min_x >= max_x or min_y >= max_y):
    raise SamplerError(
        f'Bounding box {label} has inverted bounds'
        f' (x=[{min_x:.4f}, {max_x:.4f}], y=[{min_y:.4f}, {max_y:.4f}]);'
        f' expected min_lon < max_lon and min_lat < max_lat.{hint_suffix}'
    )


def feature_label(props: Any, default_idx: int) -> str:
  """Returns a display identifier for a feature row."""
  if hasattr(props, 'get'):
    for key in ('Geometry_ID', 'site_id', 'point_id', 'survey_id', 'id'):
      val = props.get(key)
      if val is not None and not pd.isna(val):
        return str(val)
  return f'row_{default_idx}'


def _single_geom_gdf(
    geom: shapely.geometry.base.BaseGeometry,
    site_id: str,
    crs: str | None = 'EPSG:4326',
) -> gpd.GeoDataFrame:
  """Wraps a single Shapely geometry into a 1-row GeoDataFrame."""
  return gpd.GeoDataFrame(
      {'site_id': [site_id]},
      geometry=[shapely.force_2d(geom)],
      crs=crs,
  )


def _geojson_dict_to_gdf(parsed: dict[str, Any]) -> gpd.GeoDataFrame:
  """Converts a parsed GeoJSON dict (FeatureCollection, Feature, or Geometry) into a GeoDataFrame."""
  gtype = parsed.get('type')
  if gtype == 'FeatureCollection':
    return gpd.GeoDataFrame.from_features(
        parsed.get('features') or [], crs='EPSG:4326'
    )
  if gtype == 'Feature':
    return gpd.GeoDataFrame.from_features([parsed], crs='EPSG:4326')
  return _single_geom_gdf(shapely.geometry.shape(parsed), 'inline_geom')


def _looks_like_wkt(s: str) -> bool:
  """Returns True if `s` has the leading token structure of inline WKT."""
  if '(' not in s or '/' in s or '\\' in s:
    return False
  if s.lower().endswith(SUPPORTED_INPUT_EXTENSIONS):
    return False
  prefix = s.split('(', 1)[0].strip()
  if ';' in prefix and prefix.upper().startswith('SRID='):
    prefix = prefix.split(';', 1)[1].strip()
  head = prefix.split()[0].upper() if prefix else ''
  return head in _WKT_TYPE_TOKENS


def _parse_inline_gdf(fc_input: str) -> gpd.GeoDataFrame | None:
  """Parses inline GeoJSON, WKT, or coordinate/bbox strings into a GeoDataFrame."""
  s_trim = fc_input.strip()
  if s_trim.startswith('{'):
    try:
      return _geojson_dict_to_gdf(json.loads(s_trim))
    except (
        json.JSONDecodeError,
        KeyError,
        ValueError,
        TypeError,
        IndexError,
        AttributeError,
        shapely.errors.ShapelyError,
    ) as exc:
      raise SamplerError(f"Invalid inline GeoJSON '{s_trim}': {exc}") from exc

  try:
    return _single_geom_gdf(shapely.wkt.loads(s_trim), 'inline_wkt', crs=None)
  except shapely.errors.ShapelyError as exc:
    if _looks_like_wkt(s_trim):
      raise SamplerError(
          f"Invalid inline WKT geometry '{s_trim}': {exc}"
      ) from exc

  coord_str = s_trim.strip('[]()')
  raw_parts = [
      p.strip() for p in coord_str.replace(',', ' ').split() if p.strip()
  ]
  if len(raw_parts) in (2, 4):
    try:
      parts = [float(p) for p in raw_parts]
    except (ValueError, TypeError):
      return None

    if len(parts) == 2:
      lon, lat = parts[0], parts[1]
      validate_wgs84_bounds(
          lon,
          lat,
          lon,
          lat,
          f"coordinate input '{s_trim}'",
          hint='Expected [longitude, latitude] in WGS84 degrees.',
      )
      return _single_geom_gdf(shapely.geometry.Point(lon, lat), 'inline_point')

    min_x, min_y, max_x, max_y = parts
    validate_wgs84_bounds(
        min_x,
        min_y,
        max_x,
        max_y,
        f"bounding box '{s_trim}'",
        require_bbox_order=True,
        hint='Expected [min_lon, min_lat, max_lon, max_lat] in WGS84 degrees.',
    )
    return _single_geom_gdf(
        shapely.geometry.box(min_x, min_y, max_x, max_y), 'inline_bbox'
    )

  return None


def _summarize_csv_columns(df: pd.DataFrame) -> str:
  """Formats CSV column names with numeric [min, max] ranges for disambiguation."""
  summaries: list[str] = []
  for col in df.columns:
    num_s = pd.to_numeric(df[col], errors='coerce').dropna()
    if not num_s.empty:
      summaries.append(
          f'{col} (numeric: [{num_s.min():.2f}, {num_s.max():.2f}])'
      )
    else:
      summaries.append(str(col))
  return ', '.join(summaries)


def _read_csv_as_gdf(
    fc_input: str,
    lat_column: str | None = None,
    lon_column: str | None = None,
    x_column: str | None = None,
    y_column: str | None = None,
    geometry_column: str | None = None,
) -> tuple[gpd.GeoDataFrame, str | None, tuple[str, str] | None]:
  """Reads a local CSV file using explicit coordinate or geometry column flags."""
  df = pd.read_csv(fc_input)
  if df.empty:
    return gpd.GeoDataFrame(df, geometry=[]), None, None

  has_geo_flags = bool(lat_column or lon_column)
  has_planar_flags = bool(x_column or y_column)
  has_geom_flag = bool(geometry_column)

  if sum([has_geo_flags, has_planar_flags, has_geom_flag]) > 1:
    raise SamplerError(
        'Cannot combine `--lat_column`/`--lon_column`,'
        ' `--x_column`/`--y_column`, and `--geometry_column`. Specify only one'
        ' coordinate or geometry column mode.'
    )

  if has_geom_flag:
    assert geometry_column is not None
    if geometry_column not in df.columns:
      raise SamplerError(
          f"Specified geometry column '{geometry_column}' was not found in"
          f" '{fc_input}'. Available columns: {list(df.columns)}."
      )
    print(f"Parsing geometry strings from column '{geometry_column}'...")

    def parse_geom(val: Any) -> shapely.geometry.base.BaseGeometry | None:
      if pd.isna(val) or val is None:
        return None
      val_str = str(val).strip()
      if not val_str:
        return None
      if val_str.startswith('{'):
        return shapely.from_geojson(val_str)
      return shapely.wkt.loads(val_str)

    geoms = [parse_geom(v) for v in df[geometry_column]]
    return (
        gpd.GeoDataFrame(df.drop(columns=[geometry_column]), geometry=geoms),
        'geometry',
        None,
    )

  if has_planar_flags:
    if not x_column or not y_column:
      raise SamplerError(
          'Both `--x_column` and `--y_column` must be provided together when'
          ' specifying planar/generic coordinate columns.'
      )
    if x_column not in df.columns or y_column not in df.columns:
      raise SamplerError(
          f"Specified coordinate columns ('{x_column}', '{y_column}') were not"
          f" found in '{fc_input}'. Available columns: {list(df.columns)}."
      )
    coord_mode = 'planar'
    lon_cand, lat_cand = x_column, y_column
  elif has_geo_flags:
    if not lat_column or not lon_column:
      raise SamplerError(
          'Both `--lat_column` and `--lon_column` must be provided together'
          ' when specifying geographic coordinate columns.'
      )
    if lat_column not in df.columns or lon_column not in df.columns:
      raise SamplerError(
          f"Specified coordinate columns ('{lon_column}', '{lat_column}') were"
          f" not found in '{fc_input}'. Available columns: {list(df.columns)}."
      )
    coord_mode = 'geographic'
    lon_cand, lat_cand = lon_column, lat_column
  else:
    col_summary = _summarize_csv_columns(df)
    raise SamplerError(
        'No coordinate or geometry columns were specified for CSV'
        f" '{fc_input}'.\nAvailable columns: {col_summary}.\nPass `--lat_column"
        ' <col> --lon_column <col>` for geographic degrees (EPSG:4326),'
        ' `--x_column <col> --y_column <col> --crs <EPSG_CODE>` for'
        ' planar/projected coordinates, or `--geometry_column <col>` for'
        ' WKT/GeoJSON strings.'
    )

  print(f"Building point geometries from '{lat_cand}' and '{lon_cand}'...")
  xs = pd.to_numeric(df[lon_cand], errors='coerce')
  ys = pd.to_numeric(df[lat_cand], errors='coerce')
  valid_coords = xs.notna() & ys.notna()
  pts = gpd.points_from_xy(xs, ys)
  geoms = [pt if is_valid else None for pt, is_valid in zip(pts, valid_coords)]
  return (
      gpd.GeoDataFrame(df, geometry=geoms),
      coord_mode,
      (lon_cand, lat_cand),
  )


def load_geodataframe(
    fc_input: str,
    lat_column: str | None = None,
    lon_column: str | None = None,
    x_column: str | None = None,
    y_column: str | None = None,
    geometry_column: str | None = None,
    crs: str | None = None,
) -> gpd.GeoDataFrame:
  """Loads any supported local spatial/tabular file or inline geometry string into a validated EPSG:4326 GeoDataFrame."""
  if not isinstance(fc_input, str):
    raise SamplerError(f'Unsupported input type: {type(fc_input)!r}')

  gdf: gpd.GeoDataFrame | None = None
  label = fc_input
  coord_mode: str | None = None
  coord_cols: tuple[str, str] | None = None

  s_trim = fc_input.strip()
  if s_trim.startswith(('projects/', 'users/')):
    raise SamplerError(
        f"Remote Earth Engine Table Asset '{s_trim}' is not supported."
        ' Provide a local spatial/tabular file (.csv, .geojson, .shp, .zip)'
        ' or inline geometry.'
    )
  fc_path = os.path.expanduser(s_trim)
  if os.path.exists(fc_path):
    lower_path = fc_path.lower()
    if not lower_path.endswith(SUPPORTED_INPUT_EXTENSIONS):
      raise SamplerError(
          f"Unsupported input file format '{fc_path}'. Supported local file"
          ' formats: .csv, .geojson, .shp, .zip.'
      )
    print(f'Reading local spatial file: {fc_path}')
    label = f"'{fc_path}'"
    if lower_path.endswith('.csv'):
      gdf, coord_mode, coord_cols = _read_csv_as_gdf(
          fc_path,
          lat_column=lat_column,
          lon_column=lon_column,
          x_column=x_column,
          y_column=y_column,
          geometry_column=geometry_column,
      )
    else:
      gdf = gpd.read_file(fc_path)
  else:
    gdf = _parse_inline_gdf(s_trim)
    if gdf is None:
      raise SamplerError(f"Local spatial file '{fc_input}' was not found.")

  if gdf is None or len(gdf) == 0:
    raise SamplerError(f'Input spatial dataset {label} contains 0 features.')

  total_rows = len(gdf)
  if '_aef_row_idx' not in gdf.columns:
    gdf['_aef_row_idx'] = np.arange(total_rows, dtype=int)

  valid_mask = gdf.geometry.notna() & ~gdf.geometry.is_empty
  if not valid_mask.any():
    raise SamplerError('Input spatial dataset contains 0 valid geometries.')

  if not valid_mask.all():
    omitted_rows = gdf[~valid_mask]
    omitted_labels = [
        feature_label(row, int(row['_aef_row_idx']))
        for _, row in omitted_rows.iterrows()
    ]
    suffix = (
        f' ... (+{len(omitted_labels) - 10} more)'
        if len(omitted_labels) > 10
        else ''
    )
    print(
        f'\nWarning: Omitted {len(omitted_labels)} of {total_rows}'
        ' input row(s) with missing or invalid coordinates:'
        f' {omitted_labels[:10]}{suffix}'
    )
    gdf = gdf[valid_mask].copy()

  raw_min_x, raw_min_y, raw_max_x, raw_max_y = gdf.total_bounds
  if coord_mode == 'planar':
    x_col, y_col = coord_cols or ('x', 'y')
    if not crs:
      raise SamplerError(
          f"Planar/generic coordinate columns ('{x_col}', '{y_col}') in {label}"
          ' were provided without `--crs` (observed raw range:'
          f' x=[{raw_min_x:.4f}, {raw_max_x:.4f}],'
          f' y=[{raw_min_y:.4f}, {raw_max_y:.4f}]). Ask the user to confirm'
          ' the coordinate reference system before re-running with'
          f' `--x_column {x_col} --y_column {y_col} --crs <EPSG_CODE>` (use'
          ' `--crs EPSG:4326` if WGS84 lon/lat).'
      )
    gdf = gdf.set_crs(crs)
  elif coord_mode == 'geographic':
    gdf = gdf.set_crs('EPSG:4326')
    if crs:
      user_crs = gpd.GeoSeries([], crs=crs).crs
      if user_crs is not None and user_crs.to_epsg() != 4326:
        lon_col, lat_col = coord_cols or ('longitude', 'latitude')
        raise SamplerError(
            f"Geographic coordinate columns ('{lon_col}', '{lat_col}') in"
            f' {label} were paired with non-WGS84 projection `--crs {crs}`'
            f' (observed raw range: x=[{raw_min_x:.4f}, {raw_max_x:.4f}],'
            f' y=[{raw_min_y:.4f}, {raw_max_y:.4f}]). Ask the user to confirm'
            ' whether these columns are already in WGS84 degrees (omit'
            f' `--crs`) or in {crs} (re-run with `--x_column {lon_col}'
            f' --y_column {lat_col} --crs {crs}`).'
        )
  else:
    if gdf.crs is not None:
      if crs:
        user_crs = gpd.GeoSeries([], crs=crs).crs
        if user_crs != gdf.crs and (
            user_crs is None
            or gdf.crs.to_epsg() is None
            or user_crs.to_epsg() != gdf.crs.to_epsg()
        ):
          raise SamplerError(
              f"Input spatial dataset {label} already defines CRS '{gdf.crs}',"
              f' which conflicts with `--crs {crs}` (observed raw range:'
              f' x=[{raw_min_x:.4f}, {raw_max_x:.4f}],'
              f' y=[{raw_min_y:.4f}, {raw_max_y:.4f}]). Omit `--crs` to use'
              ' the embedded CRS or confirm the intended projection with the'
              ' user.'
          )
    else:
      gdf = gdf.set_crs(crs or 'EPSG:4326')

  if gdf.crs.to_epsg() != 4326:
    print(f'Reprojecting local dataset from {gdf.crs} to EPSG:4326...')
    gdf = gdf.to_crs(epsg=4326)

  if (
      gdf.geometry.isna().any()
      or gdf.geometry.is_empty.any()
      or not np.isfinite(gdf.bounds.to_numpy(dtype=float)).all()
  ):
    raise SamplerError(
        f'Coordinates in {label} produced empty or non-finite (NaN/Inf)'
        ' geometries after CRS resolution/reprojection. Verify the coordinate'
        ' values and `--crs` before re-running.'
    )

  min_x, min_y, max_x, max_y = gdf.total_bounds
  validate_wgs84_bounds(
      float(min_x),
      float(min_y),
      float(max_x),
      float(max_y),
      label,
      hint='Pass `--crs <EPSG_CODE>` for projected coordinates.',
  )

  gdf.geometry = shapely.force_2d(gdf.geometry)
  return gdf.reset_index(drop=True)


def _iso_to_ms(iso_str: str) -> int:
  """Converts a YYYY-MM-DD ISO date string into UTC epoch milliseconds."""
  return int(
      datetime.datetime.fromisoformat(iso_str)
      .replace(tzinfo=datetime.timezone.utc)
      .timestamp()
      * 1000
  )


def to_timestamp_ms(val: Any) -> int:
  """Parses a 4-digit year, 8-digit YYYYMMDD, ISO-8601 date/timestamp, or 13-digit epoch ms into UTC epoch ms."""
  if (
      val is None
      or isinstance(val, bool)
      or (isinstance(val, float) and (math.isnan(val) or math.isinf(val)))
  ):
    raise ValueError(f'Missing or non-finite timestamp value: {val!r}')

  v_str = (
      str(int(val))
      if isinstance(val, (int, float)) and float(val).is_integer()
      else str(val).strip()
  )
  if not v_str or v_str.lower() in ('nan', 'none', 'null', 'na', 'nat'):
    raise ValueError(f'Empty or null timestamp value: {val!r}')

  if v_str.lstrip('-').isdigit():
    int_val = int(v_str)
    if 1000 <= int_val <= 9999:
      return int(
          datetime.datetime(
              int_val, 1, 1, tzinfo=datetime.timezone.utc
          ).timestamp()
          * 1000
      )
    if len(v_str) == 8 and v_str.isdigit():
      dt = datetime.datetime.strptime(v_str, '%Y%m%d').replace(
          tzinfo=datetime.timezone.utc
      )
      return int(dt.timestamp() * 1000)
    if len(v_str.lstrip('-')) == 13:
      return int_val
    raise ValueError(f'Invalid numeric timestamp value: {val!r}')

  try:
    iso_norm = v_str[:-1] + '+00:00' if v_str.endswith('Z') else v_str
    dt = datetime.datetime.fromisoformat(iso_norm)
    if dt.tzinfo is None:
      dt = dt.replace(tzinfo=datetime.timezone.utc)
    return int(dt.timestamp() * 1000)
  except ValueError as exc:
    raise ValueError(
        f'Invalid timestamp {val!r}; expected ISO-8601 date (YYYY-MM-DD),'
        ' compact date (YYYYMMDD), 4-digit year (YYYY), or UTC epoch'
        ' milliseconds.'
    ) from exc


def match_epochs_in_window(
    start_date_str: str,
    end_date_str: str | None,
    available_epochs: Sequence[tuple[str, str]],
) -> list[tuple[str, str]]:
  """Matches [start_date, end_date) against available collection (start_iso, end_iso) epochs."""
  try:
    d_start = datetime.date.fromisoformat(start_date_str.strip())
  except ValueError as e:
    raise SamplerError(
        f"Invalid --start_date '{start_date_str}'; expected ISO date"
        ' YYYY-MM-DD.'
    ) from e

  if end_date_str is None or not str(end_date_str).strip():
    d_end = d_start + datetime.timedelta(days=1)
  else:
    try:
      d_end_raw = datetime.date.fromisoformat(str(end_date_str).strip())
    except ValueError as e:
      raise SamplerError(
          f"Invalid --end_date '{end_date_str}'; expected ISO date YYYY-MM-DD."
      ) from e
    if d_end_raw < d_start:
      raise SamplerError(
          f'Invalid inverted date range: --start_date ({d_start.isoformat()})'
          f' must be <= --end_date ({d_end_raw.isoformat()}).'
      )
    d_end = (
        d_start + datetime.timedelta(days=1)
        if d_end_raw == d_start
        else d_end_raw
    )

  overlaps: list[tuple[str, str]] = []
  for ep_s_str, ep_e_str in available_epochs:
    ep_s = datetime.date.fromisoformat(ep_s_str)
    ep_e = datetime.date.fromisoformat(ep_e_str)
    if ep_s < d_end and ep_e > d_start:
      overlaps.append((ep_s_str, ep_e_str))

  if overlaps:
    if (d_start.isoformat(), d_end.isoformat()) != (
        overlaps[0][0],
        overlaps[-1][1],
    ):
      matched_str = format_epochs_summary(overlaps)
      print(
          f'[Temporal Alignment]: Requested window [{d_start.isoformat()},'
          f' {d_end.isoformat()}) matched enclosing collection epoch(s):'
          f' {matched_str}.'
      )
    return overlaps

  avail_str = format_epochs_summary(available_epochs)
  raise SamplerError(
      f'Requested window [{d_start.isoformat()}, {d_end.isoformat()}) does not'
      f' overlap available collection epochs ({avail_str}).'
  )


def match_row_timestamps_to_epochs(
    values: Sequence[Any],
    available_epochs: Sequence[tuple[str, str]],
    date_property: str,
) -> list[tuple[str, str]]:
  """Matches per-row timestamps against available half-open [epoch_start, epoch_end) intervals."""
  epoch_intervals = [
      (_iso_to_ms(ep_s), _iso_to_ms(ep_e), ep_s, ep_e)
      for ep_s, ep_e in available_epochs
  ]
  matched_epochs: list[tuple[str, str]] = []
  invalid_count = 0
  oob_count = 0
  first_err: str | None = None

  for val in values:
    try:
      ms = to_timestamp_ms(val)
    except ValueError as e:
      invalid_count += 1
      if first_err is None:
        first_err = str(e)
      continue

    hit: tuple[str, str] | None = None
    for ep_s_ms, ep_e_ms, ep_s, ep_e in epoch_intervals:
      if ep_s_ms <= ms < ep_e_ms:
        hit = (ep_s, ep_e)
        break
    if hit is None:
      oob_count += 1
    else:
      matched_epochs.append(hit)

  total = len(values)
  if invalid_count > 0:
    detail = f' ({first_err})' if first_err else ''
    raise SamplerError(
        f"{invalid_count} of {total} features in column '{date_property}' have"
        f' missing or invalid timestamps{detail}.'
    )
  if oob_count > 0:
    bounds_str = format_epochs_summary(available_epochs)
    raise SamplerError(
        f'{oob_count} of {total} features have timestamps outside available'
        f' collection epochs ({bounds_str}).'
    )
  return matched_epochs


def resolve_temporal_work_table(
    gdf: gpd.GeoDataFrame,
    collection_id: str,
    start_date: str | None = None,
    end_date: str | None = None,
    date_property: str | None = None,
) -> tuple[gpd.GeoDataFrame, list[tuple[str, str]], str | None]:
  """Resolves temporal alignment locally and returns (work_gdf, unique_epochs, resolved_date_prop)."""
  if end_date and not start_date:
    raise SamplerError(
        '`--start_date` is required when `--end_date` is specified.'
    )

  has_explicit_window = bool(start_date and str(start_date).strip())
  has_date_prop = bool(date_property and str(date_property).strip())
  if has_explicit_window and has_date_prop:
    raise SamplerError(
        'Cannot combine `--start_date` with `--date_property`. Specify either'
        ' an explicit date window (`--start_date` / `--end_date`) or a'
        ' per-feature timestamp column (`--date_property`), not both.'
    )

  user_cols = [
      str(c)
      for c in gdf.columns
      if str(c) not in ('geometry', '.geo')
      and str(c) not in INTERNAL_PROPERTIES
  ]

  resolved_prop: str | None = None
  if has_date_prop:
    assert date_property is not None
    prop_trim = date_property.strip()
    if prop_trim not in user_cols:
      raise SamplerError(
          f"Specified date property '{date_property}' was not found in the"
          f' dataset. Available columns: {user_cols}.'
      )
    resolved_prop = prop_trim

  col_info = inspect_collection_epochs(collection_id)
  avail_epochs: list[tuple[str, str]] = col_info.get('epochs', [])

  if has_explicit_window:
    assert start_date is not None
    matched_epochs = match_epochs_in_window(start_date, end_date, avail_epochs)
    frames: list[gpd.GeoDataFrame] = []
    for ep_s, ep_e in matched_epochs:
      slice_gdf = gdf.copy()
      slice_gdf['aef_time_start'] = ep_s
      slice_gdf['aef_time_end'] = ep_e
      frames.append(slice_gdf)
    work_gdf = gpd.GeoDataFrame(
        pd.concat(frames, ignore_index=True), geometry='geometry', crs=gdf.crs
    )
    work_gdf['_aef_sample_id'] = np.arange(len(work_gdf), dtype=int)
    return work_gdf, matched_epochs, None

  if resolved_prop is None:
    avail_str = format_epochs_summary(avail_epochs)
    raise SamplerError(
        'No observation date was specified (`--start_date` and'
        ' `--date_property` were both omitted).\n'
        f'Available dataset columns: {user_cols}.\n'
        f"Collection '{collection_id}' available epochs: {avail_str}.\n"
        'Specify `--start_date YYYY-MM-DD [--end_date YYYY-MM-DD]` or'
        ' `--date_property <col>`.'
    )

  row_epochs = match_row_timestamps_to_epochs(
      list(gdf[resolved_prop]), avail_epochs, resolved_prop
  )
  work_gdf = gdf.copy()
  work_gdf['aef_time_start'] = [ep[0] for ep in row_epochs]
  work_gdf['aef_time_end'] = [ep[1] for ep in row_epochs]
  work_gdf['_aef_sample_id'] = np.arange(len(work_gdf), dtype=int)
  unique_epochs = sorted(set(row_epochs))
  return work_gdf, unique_epochs, resolved_prop


def _filter_epoch(
    col: ee.ImageCollection,
    start_iso: str,
    end_iso: str,
) -> ee.ImageCollection:
  """Filters a collection to tiles belonging to the exact [start_iso, end_iso) epoch."""
  start_ms = _iso_to_ms(start_iso)
  end_ms = _iso_to_ms(end_iso)
  filtered = col.filterDate(start_ms, start_ms + MS_PER_DAY)
  if end_ms > start_ms:
    filtered = filtered.filter(
        ee.Filter.And(
            ee.Filter.gte('system:time_end', end_ms),
            ee.Filter.lt('system:time_end', end_ms + MS_PER_DAY),
        )
    )
  return filtered


def build_batch_expression(
    batch_features: Sequence[dict[str, Any]],
    base_collection: ee.ImageCollection,
    start_iso: str,
    end_iso: str,
    is_point: bool,
    scale: int = 10,
    dequantize: bool = False,
    band_names: Sequence[str] = DEFAULT_BAND_NAMES,
) -> ee.FeatureCollection:
  """Builds a server-side FeatureCollection expression for a single-epoch micro-batch."""
  primary_band = band_names[0]
  batch_fc = ee.FeatureCollection(list(batch_features))
  col = _filter_epoch(base_collection, start_iso, end_iso).filterBounds(
      batch_fc
  )

  if is_point:

    def sample_tile(img: ee.Image) -> ee.FeatureCollection:
      pts = batch_fc.filterBounds(img.geometry())
      crs_code = img.select([primary_band]).projection().crs()
      img_to_sample = img.select(list(band_names))
      if dequantize:
        img_to_sample = dequantize_aef_image(img_to_sample)
      sampled = img_to_sample.reduceRegions(
          collection=pts,
          reducer=ee.Reducer.first(),
          scale=scale,
          crs=crs_code,
      ).filter(ee.Filter.notNull([primary_band]))
      return sampled.map(lambda f: ee.Feature(None, f.toDictionary()))

    sampled_nested = col.map(sample_tile)
    return (
        ee.FeatureCollection(sampled_nested)
        .flatten()
        .distinct(['_aef_sample_id'])
    )

  mosaic_col = col.select(list(band_names))
  if dequantize:
    mosaic_col = mosaic_col.map(dequantize_aef_image)
  image = mosaic_col.mosaic()
  sampled = image.reduceRegions(
      collection=batch_fc,
      reducer=ee.Reducer.mean(),
      scale=scale,
      tileScale=2,
  ).filter(ee.Filter.notNull([primary_band]))
  mapped = sampled.map(lambda f: ee.Feature(None, f.toDictionary()))
  return ee.FeatureCollection(
      ee.Algorithms.If(col.size().gt(0), mapped, ee.FeatureCollection([]))
  )


def build_micro_batches(
    work_gdf: gpd.GeoDataFrame,
    point_batch_size: int = POINT_BATCH_SIZE,
    polygon_batch_size: int = POLYGON_BATCH_SIZE,
) -> list[tuple[str, str, bool, list[dict[str, Any]]]]:
  """Partitions work_gdf by (epoch, is_point), sorts by Hilbert distance, and slices micro-batches."""
  is_point_series = work_gdf.geometry.geom_type == 'Point'
  batches: list[tuple[str, str, bool, list[dict[str, Any]]]] = []

  grouped = work_gdf.groupby(
      ['aef_time_start', 'aef_time_end', is_point_series], sort=False
  )
  for (start_iso, end_iso, is_pt), part_gdf in grouped:
    if len(part_gdf) > 1:
      try:
        order = part_gdf.hilbert_distance().argsort(kind='mergesort')
        part_gdf = part_gdf.iloc[order]
      except Exception:
        pass

    batch_size = point_batch_size if is_pt else polygon_batch_size
    features: list[dict[str, Any]] = [
        {
            'type': 'Feature',
            'geometry': shapely.geometry.mapping(geom),
            'properties': {'_aef_sample_id': int(sid)},
        }
        for sid, geom in zip(part_gdf['_aef_sample_id'], part_gdf.geometry)
    ]
    for idx in range(0, len(features), batch_size):
      batches.append((
          str(start_iso),
          str(end_iso),
          bool(is_pt),
          features[idx : idx + batch_size],
      ))
  return batches


def _fetch_batch_df(
    batch_expr: ee.FeatureCollection,
    max_retries: int = 4,
) -> pd.DataFrame:
  """Evaluates a micro-batch expression via ee.data.computeFeatures with exponential backoff."""
  delay = 1.0
  for attempt in range(max_retries + 1):
    try:
      res = ee.data.computeFeatures({
          'expression': batch_expr,
          'fileFormat': 'PANDAS_DATAFRAME',
      })
      return res if isinstance(res, pd.DataFrame) else pd.DataFrame(res)
    except TimeoutError as e:
      raise SamplerError(
          f'Earth Engine sampling request timed out: {e}. Check your network'
          ' connection and retry, or if the computation is very large try a'
          ' coarser `--scale` (e.g., 100 or 500) or smaller spatial units.'
      ) from e
    except ConnectionError as e:
      raise SamplerError(
          'Earth Engine sampling request lost network connectivity after'
          f' retries: {e}. Check your network connection and retry.'
      ) from e
    except Exception as e:
      err_str = str(e).lower()
      if any(tok in err_str for tok in ('timed out', 'deadline')):
        raise SamplerError(
            f'Earth Engine computation timed out: {e}. Ask the user whether to'
            ' sample at a coarser `--scale` (e.g., 100 or 500) or use smaller'
            ' spatial units before re-running.'
        ) from e
      is_transient = any(
          tok in err_str
          for tok in (
              'too many concurrent',
              '429',
              '503',
              '502',
              'connection',
              'reset by peer',
          )
      )
      if not is_transient or attempt >= max_retries:
        raise SamplerError(f'Earth Engine sampling request failed: {e}') from e
      time.sleep(delay * random.uniform(0.5, 1.5))
      delay *= 2.0
  return pd.DataFrame()


def normalize_vectors_l2(
    df: pd.DataFrame,
    band_names: Sequence[str] = DEFAULT_BAND_NAMES,
    mask: pd.Series | np.ndarray | None = None,
) -> pd.DataFrame:
  """Applies vectorized local L2 unit-normalization across embedding band columns."""
  present_bands = [b for b in band_names if b in df.columns]
  if len(present_bands) != len(band_names) or df.empty:
    return df

  out = df.copy()
  row_sel = (
      out[present_bands].notna().all(axis=1)
      if mask is None
      else (out[present_bands].notna().all(axis=1) & mask)
  )
  if not row_sel.any():
    return out

  vals = out.loc[row_sel, present_bands].to_numpy(dtype=float)
  norms = np.linalg.norm(vals, axis=1, keepdims=True)
  safe_norms = np.maximum(norms, 1e-9)
  out.loc[row_sel, present_bands] = vals / safe_norms
  return out


def report_omitted_features(
    work_gdf: gpd.GeoDataFrame,
    valid_mask: pd.Series,
) -> None:
  """Emits structured warnings when input features lack satellite coverage."""
  if valid_mask.all():
    return
  total_features = int(work_gdf['_aef_row_idx'].nunique())
  omitted = (
      work_gdf.loc[~valid_mask]
      .drop_duplicates(subset=['_aef_row_idx'])
      .sort_values('_aef_row_idx')
  )
  labels = [
      feature_label(row, int(row['_aef_row_idx']))
      for _, row in omitted.head(10).iterrows()
  ]
  suffix = f' ... (+{len(omitted) - 10} more)' if len(omitted) > 10 else ''
  print(
      f'\nWarning: Omitted {len(omitted)} of {total_features} input'
      ' feature(s) with no coverage (AEF covers terrestrial land and'
      ' near-shore coastal zones only; NoData also occurs for masked pixels or'
      f' polygons smaller than pixel resolution): {labels}{suffix}'
  )


def _unique_column_name(base: str, existing_cols: Sequence[Any]) -> str:
  """Returns `base` or a collision-safe `<base>_<k>` suffix."""
  existing = set(existing_cols)
  if base not in existing:
    return base
  idx = 1
  while f'{base}_{idx}' in existing:
    idx += 1
  return f'{base}_{idx}'


def assemble_output_dataframe(
    work_gdf: gpd.GeoDataFrame,
    batch_dfs: Sequence[pd.DataFrame],
    band_names: Sequence[str] = DEFAULT_BAND_NAMES,
    include_geojson: bool = False,
) -> pd.DataFrame:
  """Aligns sampled micro-batch embeddings by sample index, normalizes polygons, and formats columns."""
  primary_band = band_names[0]
  non_empty = [d for d in batch_dfs if d is not None and not d.empty]

  if non_empty:
    emb_df = pd.concat(non_empty, ignore_index=True)
    if '_aef_sample_id' in emb_df.columns:
      emb_df['_aef_sample_id'] = pd.to_numeric(
          emb_df['_aef_sample_id'], errors='coerce'
      )
      emb_df = emb_df.dropna(subset=['_aef_sample_id']).copy()
      emb_df['_aef_sample_id'] = emb_df['_aef_sample_id'].astype(int)
      emb_df = emb_df.drop_duplicates(subset=['_aef_sample_id'], keep='first')
      emb_df = (
          emb_df.set_index('_aef_sample_id')
          .reindex(work_gdf['_aef_sample_id'].to_numpy(dtype=int))
          .reset_index(drop=True)
      )
    else:
      emb_df = pd.DataFrame(index=range(len(work_gdf)))
  else:
    emb_df = pd.DataFrame(index=range(len(work_gdf)))

  for b in band_names:
    if b not in emb_df.columns:
      emb_df[b] = np.nan
  emb_df = emb_df[list(band_names)]

  is_non_point = work_gdf.geometry.geom_type != 'Point'
  if is_non_point.any():
    emb_df = normalize_vectors_l2(
        emb_df, band_names=band_names, mask=is_non_point.to_numpy()
    )

  merged = pd.DataFrame(work_gdf.drop(columns=['geometry'])).reset_index(
      drop=True
  )
  merged[list(band_names)] = emb_df

  rep_pts = work_gdf.geometry.representative_point()
  rep_lats = rep_pts.y.to_numpy(dtype=float)
  rep_lons = rep_pts.x.to_numpy(dtype=float)
  has_non_point = bool(is_non_point.any())

  if include_geojson or has_non_point:
    merged['.geo'] = [shapely.to_geojson(g) for g in work_gdf.geometry]

  inserted_coord_cols: list[str] = []
  preserved_coord_cols: list[tuple[str, str]] = []
  for col_name, coord_vals in (('latitude', rep_lats), ('longitude', rep_lons)):
    if col_name not in merged.columns:
      merged[col_name] = coord_vals
      inserted_coord_cols.append(col_name)
    else:
      old_num = pd.to_numeric(merged[col_name], errors='coerce').to_numpy(
          dtype=float
      )
      matches_canonical = np.isfinite(old_num).all() and np.allclose(
          old_num, coord_vals, rtol=0.0, atol=1e-6
      )
      if matches_canonical:
        merged[col_name] = coord_vals
      else:
        backup_col = _unique_column_name(
            f'source_{col_name}', list(merged.columns)
        )
        merged = merged.rename(columns={col_name: backup_col})
        merged[col_name] = coord_vals
        inserted_coord_cols.append(col_name)
        preserved_coord_cols.append((col_name, backup_col))

  if 'Geometry_ID' not in merged.columns:
    merged['Geometry_ID'] = merged['_aef_row_idx'].astype(int)

  valid_mask = merged[primary_band].notna()
  if not valid_mask.any():
    raise SamplerError(
        'All sampled features returned NoData/null embeddings. AlphaEarth'
        ' Foundations embeddings cover terrestrial land surfaces and near-shore'
        ' coastal zones only; NoData also occurs for masked pixels or polygons'
        ' smaller than the sampling resolution.'
    )
  if preserved_coord_cols:
    orig_fmt = '/'.join(f"'{orig}'" for orig, _ in preserved_coord_cols)
    backup_fmt = '/'.join(f"'{bak}'" for _, bak in preserved_coord_cols)
    print(
        f'Note: Preserved existing {orig_fmt} input column(s) as'
        f' {backup_fmt} and wrote canonical WGS84 (EPSG:4326) coordinates to'
        f' {orig_fmt}.'
    )
  report_omitted_features(work_gdf, valid_mask)
  merged = merged[valid_mask].reset_index(drop=True)

  merged = merged.drop(columns=list(INTERNAL_PROPERTIES), errors='ignore')

  fixed_prefix = ['Geometry_ID']
  if '.geo' in merged.columns:
    fixed_prefix.append('.geo')
  for tc in ('aef_time_start', 'aef_time_end'):
    if tc in merged.columns:
      fixed_prefix.append(tc)
  fixed_prefix.extend(inserted_coord_cols)

  band_set = set(band_names)
  prefix_set = set(fixed_prefix)
  user_cols = [
      c for c in merged.columns if c not in prefix_set and c not in band_set
  ]
  ordered_cols = fixed_prefix + user_cols + list(band_names)
  return merged[ordered_cols]


def validate_output_path(output_path: str) -> str:
  """Validates that output_path is a supported local .csv file path."""
  out_trim = (output_path or 'aef_samples.csv').strip()
  if out_trim.startswith(('projects/', 'users/', 'gs://')):
    raise SamplerError(
        f"Remote export destination '{out_trim}' is not supported."
        ' Specify a local CSV file path (.csv) for `--output`.'
    )
  out_expanded = os.path.expanduser(out_trim)
  if not out_expanded.lower().endswith('.csv'):
    raise SamplerError(
        f"Unsupported output file format '{out_trim}'. Expected .csv."
    )
  return out_expanded


def validate_scale(scale: int | None) -> int:
  """Validates sampling scale in meters (positive integer)."""
  if scale is None:
    return 10
  if (
      isinstance(scale, bool)
      or not isinstance(scale, (int, np.integer))
      or int(scale) <= 0
  ):
    raise SamplerError(
        '`--scale` must be a positive integer in meters (native AEF resolution'
        f' is 10m); got {scale!r}.'
    )
  return int(scale)


def run_local_sampling(
    gdf: gpd.GeoDataFrame,
    output_path: str = 'aef_samples.csv',
    collection_id: str = DEFAULT_COLLECTION_ID,
    start_date: str | None = None,
    end_date: str | None = None,
    date_property: str | None = None,
    scale: int = 10,
    include_geojson: bool = False,
    project_id: str | None = None,
    max_workers: int = DEFAULT_MAX_WORKERS,
    point_batch_size: int = POINT_BATCH_SIZE,
    polygon_batch_size: int = POLYGON_BATCH_SIZE,
) -> pd.DataFrame:
  """Executes parallel micro-batched AEF sampling and writes the assembled CSV locally."""
  output_path = validate_output_path(output_path)
  effective_scale = validate_scale(scale)
  collection_id = (collection_id or DEFAULT_COLLECTION_ID).strip()

  if collection_id == DEFAULT_COLLECTION_ID and effective_scale < 10:
    print(
        f'Note: Requested --scale {effective_scale}m is finer than native 10m'
        ' AEF resolution and will oversample 10m pixels.'
    )

  initialize_earth_engine(project_id=project_id)

  work_gdf, resolved_epochs, detected_prop = resolve_temporal_work_table(
      gdf=gdf,
      collection_id=collection_id,
      start_date=start_date,
      end_date=end_date,
      date_property=date_property,
  )

  base_collection = ee.ImageCollection(collection_id)
  dequantize = (
      collection_id != DEFAULT_COLLECTION_ID
      and is_collection_quantized(base_collection)
  )
  band_names = DEFAULT_BAND_NAMES

  batches = build_micro_batches(
      work_gdf,
      point_batch_size=point_batch_size,
      polygon_batch_size=polygon_batch_size,
  )
  if detected_prop:
    temporal_desc = (
        f"Dynamic Multi-Epoch (driven by '{detected_prop}':"
        f' {format_epochs_summary(resolved_epochs)})'
    )
  elif len(resolved_epochs) == 1:
    temporal_desc = f'Epoch: {resolved_epochs[0][0]} to {resolved_epochs[0][1]}'
  else:
    temporal_desc = (
        f'{len(resolved_epochs)} epochs'
        f' ({format_epochs_summary(resolved_epochs)})'
    )

  print(
      f'[Streaming Vector Sampler] Sampling {len(work_gdf)} feature-epoch'
      f' record(s) across {len(batches)} micro-batch(es) using'
      f' {collection_id} ({temporal_desc}, Scale: {effective_scale}m)'
  )
  t0 = time.time()

  def _run_one_batch(
      batch_spec: tuple[str, str, bool, list[dict[str, Any]]],
  ) -> pd.DataFrame:
    s_iso, e_iso, is_pt, feats = batch_spec
    expr = build_batch_expression(
        batch_features=feats,
        base_collection=base_collection,
        start_iso=s_iso,
        end_iso=e_iso,
        is_point=is_pt,
        scale=effective_scale,
        dequantize=dequantize,
        band_names=band_names,
    )
    return _fetch_batch_df(expr)

  batch_dfs: list[pd.DataFrame] = [pd.DataFrame()] * len(batches)
  if len(batches) == 1 or max_workers <= 1:
    for idx, b_spec in enumerate(batches):
      batch_dfs[idx] = _run_one_batch(b_spec)
  else:
    pool = futures.ThreadPoolExecutor(
        max_workers=min(max_workers, len(batches))
    )
    future_to_idx = {
        pool.submit(_run_one_batch, b_spec): idx
        for idx, b_spec in enumerate(batches)
    }
    try:
      for fut in futures.as_completed(future_to_idx):
        batch_dfs[future_to_idx[fut]] = fut.result()
    except Exception:
      pool.shutdown(wait=False, cancel_futures=True)
      raise
    else:
      pool.shutdown(wait=True)

  elapsed = time.time() - t0
  print(f'  Completed {len(batches)} micro-batch(es) in {elapsed:.1f}s')

  df = assemble_output_dataframe(
      work_gdf=work_gdf,
      batch_dfs=batch_dfs,
      band_names=band_names,
      include_geojson=include_geojson,
  )

  parent_dir = os.path.dirname(os.path.abspath(output_path))
  if parent_dir:
    os.makedirs(parent_dir, exist_ok=True)
  df.to_csv(output_path, index=False)

  effective_epoch_count = int(df['aef_time_start'].nunique())
  band_set = set(band_names)
  user_cols = [c for c in df.columns if c not in band_set]
  preview_cols = ', '.join(user_cols[:6])
  if len(user_cols) > 6:
    preview_cols += f' ... (+{len(user_cols) - 6} more)'
  print(
      f'\nExtracted {len(df)} vector(s) across {effective_epoch_count}'
      f' observation epoch(s) to: {output_path}\nEmbedding bands: A00..A63'
      f' (64D)\nTable columns: {preview_cols}, A00..A63'
  )
  return df


def normalize_cli_argv(argv: list[str]) -> list[str]:
  """Normalizes negative coordinate CLI arguments so argparse does not treat them as flags."""
  clean_argv, i = [], 0
  while i < len(argv):
    arg = argv[i]
    if arg == '--fc' and i + 1 < len(argv) and not argv[i + 1].startswith('--'):
      clean_argv.append(f'{arg}={argv[i + 1]}')
      i += 2
    else:
      clean_argv.append(arg)
      i += 1
  return clean_argv


def main() -> None:
  parser = argparse.ArgumentParser(
      description=(
          'AEF Vector Sampler: Stream L2-Normalized AlphaEarth embeddings via'
          ' Google Earth Engine.'
      )
  )
  parser.add_argument(
      '--fc',
      type=str,
      required=True,
      help=(
          'Input local spatial/tabular path (.csv, .geojson, .shp, .zip) or'
          ' inline coordinates/WKT/GeoJSON.'
      ),
  )
  parser.add_argument(
      '--start_date',
      type=str,
      default=None,
      help=(
          'Observation window start date in YYYY-MM-DD format (e.g.,'
          ' "2025-01-01" for the 2025 annual epoch, or "2025-05-01" for a'
          ' single date). Omit when passing `--date_property`.'
      ),
  )
  parser.add_argument(
      '--end_date',
      type=str,
      default=None,
      help=(
          'Optional observation window end date in YYYY-MM-DD format (e.g.,'
          ' "2026-01-01" for the 2025 annual epoch, or "2022-01-01" for a'
          ' multi-year window starting 2019-01-01). Defaults to start_date +'
          ' 1 day when omitted.'
      ),
  )
  parser.add_argument(
      '--date_property',
      type=str,
      default=None,
      help=(
          'Feature property containing observation timestamps for per-feature'
          ' multi-epoch matching.'
      ),
  )
  parser.add_argument(
      '--scale',
      type=int,
      default=10,
      help='Spatial resolution in meters (default: 10).',
  )
  parser.add_argument(
      '--collection',
      type=str,
      default=DEFAULT_COLLECTION_ID,
      help='Custom AEF ImageCollection ID.',
  )
  parser.add_argument(
      '--output',
      type=str,
      default='aef_samples.csv',
      help='Output local CSV file path (.csv; default: ./aef_samples.csv).',
  )
  parser.add_argument(
      '--project',
      type=str,
      default=None,
      help='Google Cloud Project ID override.',
  )
  parser.add_argument(
      '--lat_column',
      type=str,
      default=None,
      help='Geographic latitude column name for CSV point tables.',
  )
  parser.add_argument(
      '--lon_column',
      type=str,
      default=None,
      help='Geographic longitude column name for CSV point tables.',
  )
  parser.add_argument(
      '--x_column',
      type=str,
      default=None,
      help='Planar/generic X coordinate column name for CSV point tables.',
  )
  parser.add_argument(
      '--y_column',
      type=str,
      default=None,
      help='Planar/generic Y coordinate column name for CSV point tables.',
  )
  parser.add_argument(
      '--geometry_column',
      type=str,
      default=None,
      help='WKT/GeoJSON geometry column name for CSV tables.',
  )
  parser.add_argument(
      '--crs',
      type=str,
      default=None,
      help='Input coordinate reference system (e.g. EPSG:3857).',
  )
  parser.add_argument(
      '--include_geojson',
      '--include-geojson',
      action='store_true',
      default=False,
      help='Retain raw .geo GeoJSON geometry string column for point tables.',
  )
  args = parser.parse_args(normalize_cli_argv(sys.argv[1:]))

  try:
    output_path = validate_output_path(args.output)
    effective_scale = validate_scale(args.scale)

    gdf = load_geodataframe(
        args.fc,
        lat_column=args.lat_column,
        lon_column=args.lon_column,
        x_column=args.x_column,
        y_column=args.y_column,
        geometry_column=args.geometry_column,
        crs=args.crs,
    )

    run_local_sampling(
        gdf=gdf,
        output_path=output_path,
        collection_id=args.collection,
        start_date=args.start_date,
        end_date=args.end_date,
        date_property=args.date_property,
        scale=effective_scale,
        include_geojson=args.include_geojson,
        project_id=args.project,
    )
  except (
      SamplerError,
      OSError,
      ValueError,
      KeyError,
      RuntimeError,
      ee.EEException,
      google.auth.exceptions.GoogleAuthError,
      shapely.errors.ShapelyError,
  ) as exc:
    fail(str(exc))


if __name__ == '__main__':
  main()
