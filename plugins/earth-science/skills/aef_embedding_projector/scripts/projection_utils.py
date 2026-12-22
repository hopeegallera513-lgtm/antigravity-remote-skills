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

"""Core utilities and mathematical engines for aef-embedding-projector."""

import collections
from collections.abc import Sequence
import colorsys
import csv
import dataclasses
import math
import os
import re
from typing import Any
import warnings
import numpy as np

EMBEDDING_DIM = 64
GEOMETRY_COLUMNS = frozenset({".geo", "geometry", "wkt", "the_geom"})
_SAMPLER_SYSTEM_COLS = GEOMETRY_COLUMNS | frozenset({
    "geometry_id",
    "id",
    "index",
    "system:index",
    "latitude",
    "longitude",
    "source_latitude",
    "source_longitude",
    "lat",
    "lon",
    "x",
    "y",
})
_DEFAULT_LABEL_SKIP_COLS = _SAMPLER_SYSTEM_COLS | frozenset({
    "aef_time_start",
    "aef_time_end",
    "obs_year",
    "year",
    "date",
    "split",
    "fold",
    "is_test",
})
MAX_CATEGORICAL_SPEC_CARDINALITY = 256
_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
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
_GOLDEN_RATIO_CONJUGATE = 0.618033988749895


def default_classification_palette(n_classes: int) -> list[str]:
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


def parse_palette(palette: str | Sequence[str] | None) -> list[str] | None:
  """Parses comma-separated or list-formatted 6-digit hex colors (#RRGGBB)."""
  if palette is None:
    return None
  raw_tokens = palette.split(",") if isinstance(palette, str) else list(palette)
  colors: list[str] = []
  for raw in raw_tokens:
    tok = str(raw).strip()
    if not tok:
      continue
    hex_str = tok if tok.startswith("#") else f"#{tok}"
    if not _HEX_COLOR_RE.match(hex_str):
      raise ValueError(
          f"Invalid `--palette` entry '{tok}'; expected 6-digit hex colors"
          " (#RRGGBB, see references/palettes.md)."
      )
    colors.append(hex_str)
  return colors or None


def validate_vis_bounds(
    task: str, vis_min: float | None, vis_max: float | None
) -> None:
  """Validates optional `--vis_min` and `--vis_max` continuous display bounds."""
  if (vis_min is not None or vis_max is not None) and task != "regression":
    raise ValueError(
        "`--vis_min` and `--vis_max` only apply to continuous targets"
        " (`--target_type continuous`)."
    )
  if vis_min is not None and not math.isfinite(float(vis_min)):
    raise ValueError(f"`--vis_min` must be finite; got {vis_min}.")
  if vis_max is not None and not math.isfinite(float(vis_max)):
    raise ValueError(f"`--vis_max` must be finite; got {vis_max}.")
  if (
      vis_min is not None
      and vis_max is not None
      and float(vis_min) >= float(vis_max)
  ):
    raise ValueError(
        f"`--vis_min` ({vis_min}) must be < `--vis_max` ({vis_max})."
    )


def _scale_relative_pad(anchor: float) -> float:
  """Returns a positive scale-relative epsilon guaranteed to perturb `anchor`."""
  mag = abs(float(anchor))
  return 1e-6 if mag == 0.0 else max(mag * 1e-6, math.ulp(mag) * 4.0)


def compute_continuous_vis_bounds(
    values: np.ndarray,
    vis_min: float | None = None,
    vis_max: float | None = None,
) -> tuple[float, float]:
  """Computes continuous `[min, max]` stretch bounds across arbitrary scales."""
  vmin = (
      float(vis_min) if vis_min is not None else float(np.percentile(values, 2))
  )
  vmax = (
      float(vis_max)
      if vis_max is not None
      else float(np.percentile(values, 98))
  )
  if vmax <= vmin:
    if vis_min is not None:
      data_max = float(np.max(values))
      vmax = data_max if data_max > vmin else vmin + _scale_relative_pad(vmin)
    elif vis_max is not None:
      data_min = float(np.min(values))
      vmin = data_min if data_min < vmax else vmax - _scale_relative_pad(vmax)
    else:
      data_min, data_max = float(np.min(values)), float(np.max(values))
      if data_max > data_min:
        vmin, vmax = data_min, data_max
      else:
        vmin, vmax = data_min, data_min + _scale_relative_pad(data_min)
  return vmin, vmax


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


def is_system_or_id_col(col: str, exclude_time_and_split: bool = True) -> bool:
  """Returns True if `col` is an aef-vector-sampler system or coordinate column."""
  c = col.lower()
  base = (
      _DEFAULT_LABEL_SKIP_COLS
      if exclude_time_and_split
      else _SAMPLER_SYSTEM_COLS
  )
  return c in base or col.startswith("_")


def get_axis_names(method: str, dims: int) -> list[str]:
  """Returns canonical coordinate axis names for a given method and dimension."""
  prefix = (
      "PC" if method == "pca" else ("UMAP_" if method == "umap" else "t-SNE_")
  )
  return [f"{prefix}{i + 1}" for i in range(dims)]


def resolve_column_name(
    col: str | None,
    sample_meta: dict[str, Any],
    role: str = "Column",
) -> str | None:
  """Resolves a metadata column name with case-insensitive matching."""
  if not col or not sample_meta:
    return col
  if col in sample_meta:
    return col
  lower_map = {k.lower(): k for k in sample_meta.keys()}
  if col.lower() in lower_map:
    return lower_map[col.lower()]
  raise ValueError(
      f"{role} '{col}' not found in metadata. Available columns:"
      f" {list(sample_meta.keys())}"
  )


def sanitize_for_json(obj: Any) -> Any:
  """Recursively converts numpy scalars and replaces NaN/Inf floats with None."""
  if isinstance(obj, dict):
    return {str(k): sanitize_for_json(v) for k, v in obj.items()}
  if isinstance(obj, (list, tuple)):
    return [sanitize_for_json(v) for v in obj]
  if isinstance(obj, np.ndarray):
    return sanitize_for_json(obj.tolist())
  if isinstance(obj, (bool, np.bool_)):
    return bool(obj)
  if isinstance(obj, (int, np.integer)):
    return int(obj)
  if isinstance(obj, (float, np.floating)):
    return float(obj) if np.isfinite(obj) else None
  return obj


def resolve_entity_groups(
    metadata: list[dict[str, Any]] | None,
) -> tuple[str | None, np.ndarray | None, bool]:
  """Resolves canonical spatial entity group IDs from Geometry_ID.

  Args:
    metadata: Per-row metadata dictionaries from aef-vector-sampler.

  Returns:
    resolved_col: Resolved Geometry_ID column name, or None if not present.
    groups: 1D object array of entity IDs per row, or None.
    has_repeats: True if at least one entity ID repeats across rows
      (1 < n_unique_groups < n_rows).
  """
  if not metadata:
    return None, None, False
  sample_meta = metadata[0]
  resolved_col = next(
      (k for k in sample_meta.keys() if k.lower() == "geometry_id"), None
  )
  if not resolved_col:
    # Normal ungrouped fallback for custom tables without Geometry_ID.
    return None, None, False

  group_list = [
      f"__row_{i}__"
      if _is_missing_label(m.get(resolved_col))
      else str(m.get(resolved_col)).strip()
      for i, m in enumerate(metadata)
  ]
  n_unique = len(set(group_list))
  has_repeats = 1 < n_unique < len(metadata)
  return resolved_col, np.asarray(group_list, dtype=object), has_repeats


def subsample_preserving_groups(
    n_samples: int,
    max_samples: int,
    metadata: list[dict[str, Any]] | None,
    random_state: int = 42,
) -> np.ndarray:
  """Selects up to max_samples row indices, preserving whole entity groups."""
  rng = np.random.default_rng(random_state)
  _, entity_groups, has_repeats = resolve_entity_groups(metadata)
  if has_repeats and entity_groups is not None:
    unique_grps = list(dict.fromkeys(entity_groups.tolist()))
    perm_grps = rng.permutation(len(unique_grps))
    grp_to_indices: dict[Any, list[int]] = collections.defaultdict(list)
    for idx, g in enumerate(entity_groups.tolist()):
      grp_to_indices[g].append(idx)
    selected_indices: list[int] = []
    for g_idx in perm_grps:
      g_rows = grp_to_indices[unique_grps[int(g_idx)]]
      if len(selected_indices) + len(g_rows) > max_samples and selected_indices:
        break
      selected_indices.extend(g_rows)
    return np.sort(np.asarray(selected_indices[:max_samples], dtype=int))
  return np.sort(rng.choice(n_samples, size=max_samples, replace=False))


def _is_missing_label(val: Any) -> bool:
  """Returns True if a target value is None, NaN, or an empty/null string."""
  if val is None:
    return True
  if isinstance(val, (float, np.floating)) and np.isnan(val):
    return True
  s = str(val).strip()
  return not s or s.lower() in {"nan", "null", "none", "na", "n/a", "#n/a"}


def _try_parse_float(val: Any) -> float:
  """Parses a value as float, returning np.nan if missing or non-numeric."""
  if _is_missing_label(val):
    return np.nan
  try:
    return float(val)
  except (ValueError, TypeError):
    return np.nan


def _normalize_target_type(target_type: str | None) -> str:
  """Normalizes user/CLI target_type to 'auto', 'categorical', or 'continuous'."""
  t = (target_type or "auto").lower().strip()
  if t in ("categorical", "classification"):
    return "categorical"
  if t in ("continuous", "regression"):
    return "continuous"
  if t == "auto":
    return "auto"
  raise ValueError(
      f"Invalid target_type '{target_type}'. Expected 'auto', 'categorical',"
      " or 'continuous'."
  )


def _classify_column_values(
    vals: list[Any],
    target_type: str = "auto",
) -> tuple[str, list[float], set[str]]:
  """Classifies column values as 'continuous', 'categorical', or 'invalid'.

  Args:
    vals: Raw column values across samples.
    target_type: 'auto', 'categorical', or 'continuous'.

  Returns:
    col_type: 'continuous', 'categorical', or 'invalid' (<=1 unique value).
    parsed_floats: List of parsed float values (with np.nan for missing or
      unparseable entries) when numeric; empty list otherwise.
    unique_non_empty: Set of unique non-empty string representations.
  """
  mode = _normalize_target_type(target_type)
  non_empty_strs = [str(v).strip() for v in vals if not _is_missing_label(v)]
  unique_non_empty = set(non_empty_strs)
  if len(unique_non_empty) <= 1:
    return "invalid", [], unique_non_empty

  parsed_floats = [_try_parse_float(v) for v in vals]
  valid_floats = [f for f in parsed_floats if np.isfinite(f)]
  all_numeric = len(valid_floats) >= 2 and len(valid_floats) == len(
      non_empty_strs
  )

  if mode == "categorical":
    return (
        "categorical",
        parsed_floats if all_numeric else [],
        unique_non_empty,
    )
  if mode == "continuous":
    if len(set(valid_floats)) <= 1:
      return "invalid", [], unique_non_empty
    return "continuous", parsed_floats, unique_non_empty

  if all_numeric:
    unique_floats = set(valid_floats)
    if len(unique_floats) <= 1:
      return "invalid", [], unique_non_empty
    has_non_int = any(not float(f).is_integer() for f in valid_floats)
    if has_non_int or len(unique_floats) > 15:
      return "continuous", parsed_floats, unique_non_empty
    return "categorical", parsed_floats, unique_non_empty

  return "categorical", [], unique_non_empty


def find_default_label_column(
    metadata: list[dict[str, Any]],
) -> str | None:
  """Finds the first non-system user domain column with >1 unique value."""
  if not metadata:
    return None
  for k in metadata[0].keys():
    if is_system_or_id_col(k, exclude_time_and_split=True):
      continue
    vals = [m.get(k) for m in metadata]
    col_type, parsed_floats, unique_vals = _classify_column_values(vals)
    if col_type == "invalid":
      continue
    non_empty_count = sum(1 for v in vals if not _is_missing_label(v))
    if not parsed_floats and (
        (non_empty_count > 2 and len(unique_vals) == non_empty_count)
        or len(unique_vals) > 60
    ):
      continue
    return k
  return None


def find_embedding_columns(fieldnames: list[str]) -> list[str]:
  """Identifies 64-dimensional embedding columns (A00-A63)."""
  pattern = re.compile(r"^A(0[0-9]|[1-5][0-9]|6[0-3])$")
  return sorted(f for f in fieldnames if pattern.match(f))


def _validate_embedding_columns(
    fieldnames: list[str], source_desc: str
) -> tuple[list[str], list[str]]:
  """Validates that all 64 AEF embedding columns (A00-A63) are present."""
  emb_cols = find_embedding_columns(fieldnames)
  if len(emb_cols) != EMBEDDING_DIM:
    raise ValueError(
        f"Expected {EMBEDDING_DIM} embedding columns (A00-A63), found"
        f" {len(emb_cols)} in {source_desc}. Action Required: Run"
        " aef-vector-sampler (scripts/aef_vector_sampler.py) first to"
        " extract 64D embeddings before running aef-embedding-projector."
    )
  meta_cols = [c for c in fieldnames if c not in emb_cols]
  return emb_cols, meta_cols


def _finalize_loaded_embeddings(
    x_mat: np.ndarray,
    metadata: list[dict[str, Any]],
    emb_cols: list[str],
    skipped_null_rows: int,
    source_desc: str,
) -> tuple[np.ndarray, list[dict[str, Any]], list[str]]:
  """Logs skipped null rows and verifies at least one valid row remains."""
  if skipped_null_rows > 0:
    print(
        f"Note: Skipped {skipped_null_rows} rows with null/un-sampled"
        " embedding values."
    )
  if len(x_mat) == 0:
    raise ValueError(
        f"Input {source_desc} contains no valid embedding data rows (all"
        f" {skipped_null_rows} rows had null/empty embeddings)."
    )
  return x_mat, metadata, emb_cols


def load_tabular_embeddings(
    input_path_or_df: str | os.PathLike[str] | Any,
) -> tuple[np.ndarray, list[dict[str, Any]], list[str]]:
  """Loads embedding matrix (N, 64) and associated metadata records."""
  if isinstance(input_path_or_df, (str, os.PathLike)):
    input_path = os.path.expanduser(os.fspath(input_path_or_df))
    if not os.path.exists(input_path):
      raise FileNotFoundError(f"Input file not found: {input_path}")

    if input_path.lower().endswith(
        (".geojson", ".shp", ".gpkg", ".kml", ".zip")
    ):
      raise ValueError(
          f"Input '{input_path}' is a raw spatial vector file without"
          " extracted AEF embeddings. Action Required: Run aef-vector-sampler"
          " (scripts/aef_vector_sampler.py) first to extract 64D embeddings"
          " (A00-A63) to CSV before running aef-embedding-projector."
      )

    if input_path.lower().endswith((".parquet", ".pq")):
      import pandas as pd

      df = pd.read_parquet(input_path)
      return _load_from_dataframe(df)

    with open(input_path, "r", encoding="utf-8") as f:
      reader = csv.DictReader(f)
      emb_cols, meta_cols = _validate_embedding_columns(
          reader.fieldnames or [], input_path
      )
      rows = list(reader)
      if not rows:
        raise ValueError(f"Input file {input_path} contains no data rows.")

      valid_vecs = []
      metadata = []
      skipped_null_rows = 0
      for r in rows:
        try:
          vec = [float(r[col]) for col in emb_cols]
          if not np.all(np.isfinite(vec)):
            skipped_null_rows += 1
            continue
        except (ValueError, TypeError, KeyError):
          skipped_null_rows += 1
          continue
        valid_vecs.append(vec)
        metadata.append({k: r[k] for k in meta_cols})

      x_mat = np.asarray(valid_vecs, dtype=np.float32)
      return _finalize_loaded_embeddings(
          x_mat,
          metadata,
          emb_cols,
          skipped_null_rows,
          f"file {input_path}",
      )

  # In-memory DataFrame support
  return _load_from_dataframe(input_path_or_df)


def _load_from_dataframe(
    df: Any,
) -> tuple[np.ndarray, list[dict[str, Any]], list[str]]:
  """Loads 64D embedding matrix and metadata records from a DataFrame."""
  emb_cols, meta_cols = _validate_embedding_columns(
      list(df.columns), "DataFrame"
  )
  if df.empty:
    raise ValueError("Input DataFrame contains no data rows.")
  import pandas as pd

  raw_x = (
      df[emb_cols]
      .apply(pd.to_numeric, errors="coerce")
      .to_numpy(dtype=np.float32)
  )
  valid_mask = np.isfinite(raw_x).all(axis=1)
  skipped_null_rows = len(df) - int(valid_mask.sum())
  x_mat = raw_x[valid_mask]
  metadata = df.loc[valid_mask, meta_cols].to_dict(orient="records")
  return _finalize_loaded_embeddings(
      x_mat, metadata, emb_cols, skipped_null_rows, "DataFrame"
  )


def compute_pca(
    x_mat: np.ndarray,
    n_components: int = 2,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
  """Computes deterministic PCA via SVD on centered embeddings.

  Args:
    x_mat: (N, 64) input embedding matrix.
    n_components: Number of principal components to retain (2 or 3).

  Returns:
    coords: (N, n_components) projected coordinates.
    evr: (n_components,) explained variance ratios.
    components: (n_components, 64) principal axes.
  """
  if n_components < 1 or len(x_mat) < n_components:
    raise ValueError(
        f"Cannot compute {n_components}D PCA from {len(x_mat)} sample(s)."
    )
  mean = np.mean(x_mat, axis=0)
  x_centered = x_mat - mean
  _, s_vals, vt_mat = np.linalg.svd(x_centered, full_matrices=False)
  # Match sklearn.utils.extmath.svd_flip(..., u_based_decision=False) without
  # pulling in scipy/scikit-learn for pure-PCA paths.
  max_abs_rows = np.argmax(np.abs(vt_mat), axis=1)
  signs = np.sign(vt_mat[np.arange(vt_mat.shape[0]), max_abs_rows])
  vt_mat *= signs[:, np.newaxis]
  explained_variance = (s_vals**2) / max(1, x_mat.shape[0] - 1)
  total_var = np.sum(explained_variance)
  evr = explained_variance[:n_components] / (
      total_var if total_var > 0 else 1.0
  )

  components = vt_mat[:n_components]
  coords = np.dot(x_centered, components.T)
  return coords, evr, components


def compute_umap(
    x_mat: np.ndarray,
    n_components: int = 2,
    n_neighbors: int = 15,
    min_dist: float = 0.1,
    metric: str = "cosine",
    random_state: int = 42,
) -> np.ndarray:
  """Computes UMAP non-linear manifold projection."""
  import umap

  reducer = umap.UMAP(
      n_components=n_components,
      n_neighbors=max(2, min(n_neighbors, len(x_mat) - 1)),
      min_dist=min_dist,
      metric=metric,
      random_state=random_state,
  )
  return reducer.fit_transform(x_mat)


def compute_tsne(
    x_mat: np.ndarray,
    n_components: int = 2,
    perplexity: float = 30.0,
    random_state: int = 42,
) -> np.ndarray:
  """Computes t-SNE non-linear projection using sklearn."""
  from sklearn import manifold

  safe_perp = min(perplexity, max(1.0, (len(x_mat) - 1) / 3.0))
  tsne = manifold.TSNE(
      n_components=n_components,
      perplexity=safe_perp,
      init="pca",
      learning_rate="auto",
      random_state=random_state,
  )
  return tsne.fit_transform(x_mat)


def _has_nontrivial_spread(arr: np.ndarray, centered: np.ndarray) -> bool:
  """Returns True when `arr` varies beyond float64 rounding noise."""
  if arr.size < 2 or float(np.ptp(arr)) <= 0.0:
    return False
  max_abs = float(np.max(np.abs(arr)))
  return float(np.std(centered)) > np.finfo(float).eps * max_abs * 16.0


def _eval_regression_predictions(
    y_true: np.ndarray, y_pred: np.ndarray
) -> tuple[float | None, float | None, float, float]:
  """Computes R2, Pearson r, RMSE, and MAE for continuous regression predictions."""
  yt = np.asarray(y_true, dtype=np.float64).ravel()
  yp = np.asarray(y_pred, dtype=np.float64).ravel()
  mask = np.isfinite(yt) & np.isfinite(yp)
  yt, yp = yt[mask], yp[mask]
  if yt.size == 0:
    return None, None, float("nan"), float("nan")
  diff = yp - yt
  rmse = float(np.sqrt(np.mean(diff * diff)))
  mae = float(np.mean(np.abs(diff)))
  dt = yt - np.mean(yt)
  if not _has_nontrivial_spread(yt, dt):
    return None, None, rmse, mae
  ss_tot = float(np.dot(dt, dt))
  if ss_tot <= 0.0:
    return None, None, rmse, mae
  r2_val = float(1.0 - float(np.dot(diff, diff)) / ss_tot)
  r2 = r2_val if np.isfinite(r2_val) else None
  dp = yp - np.mean(yp)
  if not _has_nontrivial_spread(yp, dp):
    return r2, None, rmse, mae
  ss_pred = float(np.dot(dp, dp))
  if ss_pred <= 0.0:
    return r2, None, rmse, mae
  denom = math.sqrt(ss_tot) * math.sqrt(ss_pred)
  if not math.isfinite(denom) or denom <= 0.0:
    return r2, None, rmse, mae
  r_val = float(np.dot(dt, dp) / denom)
  pearson_r = float(np.clip(r_val, -1.0, 1.0)) if np.isfinite(r_val) else None
  return r2, pearson_r, rmse, mae


def _round_metric_value(
    val: float, decimals: int = 4, sig_figs: int = 4
) -> float:
  """Rounds target-unit metrics while preserving significant digits below 1e-3."""
  f = float(val)
  if not math.isfinite(f):
    return f
  if f == 0.0:
    return 0.0
  if abs(f) >= 1e-3:
    rounded = round(f, decimals)
    return 0.0 if rounded == 0.0 else rounded
  return float(f"{f:.{sig_figs}g}")


def _format_scale_value(val: float, decimals: int = 4) -> str:
  """Formats target-unit summary values in fixed or scientific notation."""
  f = float(val)
  if not math.isfinite(f):
    return str(f)
  if f == 0.0:
    return f"{0.0:.{decimals}f}"
  if 1e-3 <= abs(f) < 1e6:
    return f"{f:.{decimals}f}"
  return f"{f:.3e}"


def _make_balanced_logreg(random_state: int) -> Any:
  from sklearn import linear_model

  return linear_model.LogisticRegression(
      C=1.0,
      max_iter=1000,
      class_weight="balanced",
      random_state=random_state,
  )


def _mean_std_stats(values: list[float], prefix: str) -> dict[str, float]:
  """Returns rounded mean and std dictionary entries for CV fold metrics."""
  finite_vals = [float(v) for v in values if np.isfinite(v)]
  if not finite_vals:
    return {f"{prefix}_mean": 0.0, f"{prefix}_std": 0.0}
  return {
      f"{prefix}_mean": round(float(np.mean(finite_vals)), 4),
      f"{prefix}_std": round(float(np.std(finite_vals)), 4),
  }


def _safe_balanced_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
  """Computes balanced accuracy without noisy warnings on partial-class folds."""
  from sklearn import metrics

  with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    return float(metrics.balanced_accuracy_score(y_true, y_pred))


def _safe_roc_auc(
    y_true: np.ndarray,
    probs: np.ndarray,
    is_binary: bool,
    labels: np.ndarray | None = None,
) -> float | None:
  """Safely computes binary or multi-class macro OvR ROC-AUC."""
  if len(np.unique(y_true)) < 2:
    return None
  from sklearn import metrics

  try:
    with warnings.catch_warnings():
      warnings.simplefilter("ignore")
      if is_binary and probs.shape[1] == 2:
        val = float(metrics.roc_auc_score(y_true, probs[:, 1]))
      else:
        val = float(
            metrics.roc_auc_score(
                y_true, probs, labels=labels, multi_class="ovr", average="macro"
            )
        )
    return val if np.isfinite(val) else None
  except ValueError:
    return None


def _compute_pairwise_roc_auc(
    x_valid: np.ndarray,
    y_enc: np.ndarray,
    unique_classes: list[str],
    random_state: int,
    groups: np.ndarray | None = None,
) -> dict[str, dict[str, Any]]:
  """Computes 1-vs-1 binary ROC-AUC for each class pair (when 2 < K <= 6)."""
  k_classes = len(unique_classes)
  if not 2 < k_classes <= 6:
    return {}
  from sklearn import model_selection

  pairwise_matrix: dict[str, dict[str, Any]] = {}
  for i in range(k_classes):
    for j in range(i + 1, k_classes):
      c1, c2 = unique_classes[i], unique_classes[j]
      pair_mask = (y_enc == i) | (y_enc == j)
      x_pair = x_valid[pair_mask]
      y_pair = (y_enc[pair_mask] == j).astype(int)
      g_pair = groups[pair_mask] if groups is not None else None
      if g_pair is not None and 1 < len(set(g_pair.tolist())) < len(g_pair):
        g0 = len(set(g_pair[y_pair == 0].tolist()))
        g1 = len(set(g_pair[y_pair == 1].tolist()))
        pair_min = int(min(g0, g1))
      else:
        g_pair = None
        pair_min = int(min(np.sum(y_pair == 0), np.sum(y_pair == 1)))
      if pair_min >= 2:
        pair_splits = max(2, min(5, pair_min))
        if g_pair is not None:
          pair_cv = model_selection.StratifiedGroupKFold(
              n_splits=pair_splits, shuffle=True, random_state=random_state
          )
          pair_iter = pair_cv.split(x_pair, y_pair, groups=g_pair)
        else:
          pair_cv = model_selection.StratifiedKFold(
              n_splits=pair_splits, shuffle=True, random_state=random_state
          )
          pair_iter = pair_cv.split(x_pair, y_pair)
        p_aucs = []
        for p_tr, p_te in pair_iter:
          if len(np.unique(y_pair[p_tr])) < 2:
            continue
          p_clf = _make_balanced_logreg(random_state)
          p_clf.fit(x_pair[p_tr], y_pair[p_tr])
          p_prob = p_clf.predict_proba(x_pair[p_te])
          p_auc = _safe_roc_auc(
              y_pair[p_te], p_prob, is_binary=True, labels=p_clf.classes_
          )
          if p_auc is not None:
            p_aucs.append(p_auc)
        if p_aucs:
          pairwise_matrix[f"{c1}_vs_{c2}"] = {
              "class_a": c1,
              "class_b": c2,
              **_mean_std_stats(p_aucs, "roc_auc"),
          }
  return pairwise_matrix


def _attach_split_group_overlap_warning(
    split_res: dict[str, Any],
    split_col: str,
    group_col: str | None,
    groups_valid: np.ndarray | None,
    tr_valid: np.ndarray,
    te_valid: np.ndarray,
) -> None:
  """Checks whether train and test splits share entity groups and attaches a warning."""
  if group_col is None or groups_valid is None:
    return
  train_groups = set(groups_valid[tr_valid].tolist())
  test_groups = set(groups_valid[te_valid].tolist())
  shared = sorted(train_groups & test_groups)
  if shared:
    split_res["n_shared_groups"] = len(shared)
    split_res["shared_groups_warning"] = (
        f"Warning: Split column '{split_col}' shares {len(shared)}"
        f" '{group_col}' group(s) between train and test sets; held-out test"
        " metrics may be optimistically biased by temporal/spatial"
        " autocorrelation."
    )


def compute_separability_diagnostics(
    x_mat: np.ndarray,
    labels: Sequence[Any],
    random_state: int = 42,
    metadata: list[dict[str, Any]] | None = None,
    split_column: str | None = None,
    target_type: str = "auto",
    target_column: str | None = None,
) -> dict[str, Any]:
  """Computes intrinsic 64D linear-probe separability diagnostics."""
  label_list = list(labels)
  results: dict[str, Any] = {
      "n_samples": len(x_mat),
      "has_diagnostics": False,
  }
  resolved_target_col: str | None = None
  if target_column is not None and str(target_column).strip():
    resolved_target_col = str(target_column).strip()
    if metadata and resolved_target_col not in metadata[0]:
      lower_map = {k.lower(): k for k in metadata[0].keys()}
      resolved_target_col = lower_map.get(
          resolved_target_col.lower(), resolved_target_col
      )
    results["target_column"] = resolved_target_col
  if not label_list:
    return results

  norms = np.linalg.norm(x_mat, axis=1, keepdims=True)
  norms[norms == 0] = 1.0
  x_norm = x_mat / norms

  resolved_group_col = None
  all_groups = None
  if metadata and len(metadata) == len(x_mat):
    resolved_group_col, all_groups, _ = resolve_entity_groups(metadata)

  split_info = None
  if metadata and len(metadata) == len(x_mat):
    target_split_lower = (split_column or "split").lower()
    split_col = next(
        (k for k in metadata[0].keys() if k.lower() == target_split_lower),
        None,
    )
    if split_col:
      raw_splits = [str(m.get(split_col, "")).strip().lower() for m in metadata]
      train_mask = np.array([s in {"train", "training"} for s in raw_splits])
      test_mask = np.array([
          s in {"test", "testing", "val", "validation", "eval", "evaluation"}
          for s in raw_splits
      ])
      if np.sum(train_mask) >= 5 and np.sum(test_mask) >= 5:
        split_info = {
            "col": split_col,
            "train_mask": train_mask,
            "test_mask": test_mask,
            "n_train": int(np.sum(train_mask)),
            "n_test": int(np.sum(test_mask)),
        }

  # Determine target type (continuous regression vs discrete classification)
  norm_target_type = _normalize_target_type(target_type)
  aligned_meta = (
      metadata if (metadata and len(metadata) == len(x_mat)) else None
  )
  resolved = _resolve_column_type_and_companion(
      aligned_meta,
      resolved_target_col,
      label_list,
      target_type=norm_target_type,
  )
  if resolved.companion_col and resolved.col_type == "categorical":
    results["companion_column"] = resolved.companion_col
  valid_f = [f for f in resolved.parsed_floats if np.isfinite(f)]
  is_all_int_numeric = bool(
      valid_f and all(float(f).is_integer() for f in valid_f)
  )
  if (
      norm_target_type == "auto"
      and is_all_int_numeric
      and resolved.col_type != "invalid"
      and not (resolved.companion_col and not resolved.is_name_col)
  ):
    n_uniq_int = len(set(int(f) for f in valid_f))
    alt_flag = (
        "continuous" if resolved.col_type == "categorical" else "categorical"
    )
    results["auto_integer_target_note"] = (
        f"Note: Auto-detected integer target as {resolved.col_type}"
        f" ({n_uniq_int} unique integer values; pass --target_type {alt_flag}"
        " to override)."
    )

  # Continuous physical regression probe (excluding missing/NaN targets)
  if resolved.col_type == "continuous":
    parsed_arr = np.asarray(resolved.parsed_floats, dtype=np.float64)
    valid_mask = np.isfinite(parsed_arr)
    x_valid = x_norm[valid_mask].astype(np.float64, copy=False)
    continuous_vals = parsed_arr[valid_mask]
    groups_valid = all_groups[valid_mask] if all_groups is not None else None
    n_evaluated = int(len(continuous_vals))
    n_missing = int(len(x_mat) - n_evaluated)

    results["target_type"] = "regression"
    results["n_evaluated"] = n_evaluated
    results["n_missing_target"] = n_missing
    if n_evaluated < 5:
      results["message"] = (
          "At least 5 valid numeric samples required for regression"
          " diagnostics."
      )
      return results
    results["target_mean"] = _round_metric_value(
        float(np.mean(continuous_vals))
    )
    results["target_std"] = _round_metric_value(float(np.std(continuous_vals)))
    results["target_min"] = _round_metric_value(float(np.min(continuous_vals)))
    results["target_max"] = _round_metric_value(float(np.max(continuous_vals)))

    from sklearn import linear_model
    from sklearn import model_selection

    ridge_alphas = [0.001, 0.01, 0.1, 1.0, 10.0, 100.0, 1000.0]
    n_unique_groups = (
        len(set(groups_valid.tolist())) if groups_valid is not None else 0
    )
    use_group_cv = (
        groups_valid is not None and 1 < n_unique_groups < n_evaluated
    )
    if use_group_cv:
      n_splits = max(2, min(5, n_unique_groups))
      cv_splitter = model_selection.GroupKFold(n_splits=n_splits)
      split_iter = cv_splitter.split(
          x_valid, continuous_vals, groups=groups_valid
      )
      results["cv_group_column"] = resolved_group_col
      results["n_unique_groups"] = n_unique_groups
    else:
      n_splits = min(5, n_evaluated)
      cv_splitter = model_selection.KFold(
          n_splits=n_splits, shuffle=True, random_state=random_state
      )
      split_iter = cv_splitter.split(x_valid)

    r2_list, pearson_list, rmse_list, mae_list, best_alphas = (
        [],
        [],
        [],
        [],
        [],
    )
    oof_preds = np.zeros(n_evaluated, dtype=float)

    for tr, te in split_iter:
      reg = linear_model.RidgeCV(alphas=ridge_alphas)
      reg.fit(x_valid[tr], continuous_vals[tr])
      p_te = reg.predict(x_valid[te])
      oof_preds[te] = p_te
      best_alphas.append(float(reg.alpha_))
      r2_val, r_val, rmse_val, mae_val = _eval_regression_predictions(
          continuous_vals[te], p_te
      )
      if r2_val is not None:
        r2_list.append(r2_val)
      if r_val is not None:
        pearson_list.append(r_val)
      if np.isfinite(rmse_val):
        rmse_list.append(rmse_val)
      if np.isfinite(mae_val):
        mae_list.append(mae_val)

    pooled_r2, pooled_r, pooled_rmse, pooled_mae = _eval_regression_predictions(
        continuous_vals, oof_preds
    )

    results["linear_probe_n_splits"] = n_splits
    results["linear_probe_best_alpha"] = float(np.median(best_alphas))
    results["linear_probe_r2_mean"] = round(
        float(pooled_r2) if pooled_r2 is not None else 0.0, 4
    )
    results["linear_probe_r2_std"] = (
        round(float(np.std(r2_list)), 4) if len(r2_list) >= 2 else 0.0
    )
    results["linear_probe_pearson_r_mean"] = round(
        float(pooled_r) if pooled_r is not None else 0.0, 4
    )
    results["linear_probe_pearson_r_std"] = (
        round(float(np.std(pearson_list)), 4) if len(pearson_list) >= 2 else 0.0
    )
    results["linear_probe_rmse_mean"] = _round_metric_value(float(pooled_rmse))
    results["linear_probe_rmse_std"] = (
        _round_metric_value(float(np.std(rmse_list)))
        if len(rmse_list) >= 2
        else 0.0
    )
    results["linear_probe_mae_mean"] = _round_metric_value(float(pooled_mae))
    results["linear_probe_mae_std"] = (
        _round_metric_value(float(np.std(mae_list)))
        if len(mae_list) >= 2
        else 0.0
    )

    # Official Benchmark Split Evaluation for Regression
    if split_info:
      tr_valid = split_info["train_mask"][valid_mask]
      te_valid = split_info["test_mask"][valid_mask]
      if np.sum(tr_valid) >= 5 and np.sum(te_valid) >= 5:
        reg_split = linear_model.RidgeCV(alphas=ridge_alphas)
        reg_split.fit(x_valid[tr_valid], continuous_vals[tr_valid])
        test_preds = reg_split.predict(x_valid[te_valid])
        test_r2, test_corr, test_rmse, test_mae = _eval_regression_predictions(
            continuous_vals[te_valid], test_preds
        )
        split_res: dict[str, Any] = {
            "split_column": split_info["col"],
            "n_train": int(np.sum(tr_valid)),
            "n_test": int(np.sum(te_valid)),
            "test_best_alpha": float(reg_split.alpha_),
            "test_r2": round(0.0 if test_r2 is None else float(test_r2), 4),
            "test_pearson_r": round(
                0.0 if test_corr is None else float(test_corr), 4
            ),
            "test_rmse": _round_metric_value(test_rmse),
            "test_mae": _round_metric_value(test_mae),
        }
        _attach_split_group_overlap_warning(
            split_res,
            split_info["col"],
            resolved_group_col,
            groups_valid,
            tr_valid,
            te_valid,
        )
        results["benchmark_split"] = split_res

    results["has_diagnostics"] = True
    results["summary_text"] = _format_diagnostics_summary(results)
    return results

  # Categorical 64D linear probe & split diagnostics (excluding missing/NaN)
  results["target_type"] = "classification"
  valid_mask = np.array(
      [not _is_missing_label(l) for l in label_list], dtype=bool
  )
  valid_indices = np.where(valid_mask)[0]
  if is_all_int_numeric:
    clean_labels = [str(int(resolved.parsed_floats[i])) for i in valid_indices]
  else:
    clean_labels = [str(label_list[i]).strip() for i in valid_indices]
  n_evaluated = int(len(clean_labels))
  n_missing = int(len(x_mat) - n_evaluated)
  results["n_evaluated"] = n_evaluated
  results["n_missing_target"] = n_missing
  x_valid = x_norm[valid_mask]
  groups_valid = all_groups[valid_mask] if all_groups is not None else None

  counts = collections.Counter(clean_labels)
  results["class_counts"] = dict(counts)
  unique_classes = sorted(list(counts.keys()))
  results["classes"] = unique_classes

  code_display_map: dict[str, str] | None = None
  if (
      resolved.companion_col
      and resolved.companion_map
      and not resolved.is_name_col
  ):
    mapped_names: dict[str, str] = {}
    for cls_key in unique_classes:
      comp_name = _lookup_companion_value(resolved.companion_map, cls_key)
      if comp_name is not None and not _is_missing_label(comp_name):
        mapped_names[cls_key] = str(comp_name).strip()
    if mapped_names:
      code_display_map = mapped_names

  # Statistical baselines to guard against class-imbalance overconfidence
  k_classes = len(unique_classes)
  random_baseline = round(1.0 / k_classes, 4) if k_classes > 0 else 0.0
  majority_count = max(counts.values()) if counts else 0
  majority_baseline = (
      round(float(majority_count) / len(clean_labels), 4)
      if clean_labels
      else 0.0
  )
  majority_class_name = (
      [c for c, cnt in counts.items() if cnt == majority_count][0]
      if counts
      else ""
  )
  results["random_baseline"] = random_baseline
  results["majority_class_baseline"] = majority_baseline
  results["majority_class_name"] = majority_class_name

  if k_classes < 2 or len(clean_labels) < 3 or k_classes >= len(clean_labels):
    results["message"] = (
        "At least 2 distinct classes with repeated samples required for"
        " separability metrics."
    )
    return results

  # 1. Supervised 64D Linear Probe (Stratified / StratifiedGroup K-Fold CV)
  from sklearn import metrics
  from sklearn import model_selection
  from sklearn import preprocessing

  le = preprocessing.LabelEncoder()
  y_enc = le.fit_transform(clean_labels)
  is_binary = k_classes == 2

  n_unique_groups = (
      len(set(groups_valid.tolist())) if groups_valid is not None else 0
  )
  use_group_cv = groups_valid is not None and 1 < n_unique_groups < n_evaluated
  if use_group_cv and groups_valid is not None:
    class_groups: dict[str, set[Any]] = collections.defaultdict(set)
    for lbl, grp in zip(clean_labels, groups_valid.tolist()):
      class_groups[lbl].add(grp)
    class_support = {c: len(grps) for c, grps in class_groups.items()}
  else:
    class_support = dict(counts)

  repeated_classes = sorted([c for c, cnt in class_support.items() if cnt >= 2])
  n_singleton_classes = k_classes - len(repeated_classes)
  if n_singleton_classes > 0:
    results["n_excluded_singleton_classes"] = n_singleton_classes

  if len(repeated_classes) >= 2:
    probe_mask = np.array(
        [class_support[lbl] >= 2 for lbl in clean_labels], dtype=bool
    )
    x_probe = x_valid[probe_mask]
    labels_probe = [
        clean_labels[i] for i in range(len(clean_labels)) if probe_mask[i]
    ]
    groups_probe = (
        groups_valid[probe_mask]
        if use_group_cv and groups_valid is not None
        else None
    )
    y_probe = preprocessing.LabelEncoder().fit_transform(labels_probe)
    min_class_size = min(class_support[c] for c in repeated_classes)
    n_splits = max(2, min(5, min_class_size))
    is_binary_probe = len(repeated_classes) == 2

    if groups_probe is not None and 1 < len(set(groups_probe.tolist())) < len(
        groups_probe
    ):
      skf = model_selection.StratifiedGroupKFold(
          n_splits=n_splits, shuffle=True, random_state=random_state
      )
      split_iter = skf.split(x_probe, y_probe, groups=groups_probe)
      results["cv_group_column"] = resolved_group_col
      results["n_unique_groups"] = n_unique_groups
    else:
      groups_probe = None
      skf = model_selection.StratifiedKFold(
          n_splits=n_splits, shuffle=True, random_state=random_state
      )
      split_iter = skf.split(x_probe, y_probe)

    aucs, f1s, bal_accs = [], [], []

    for tr, te in split_iter:
      if len(np.unique(y_probe[tr])) < 2:
        continue
      clf = _make_balanced_logreg(random_state)
      clf.fit(x_probe[tr], y_probe[tr])
      te_preds = clf.predict(x_probe[te])
      f1s.append(
          float(
              metrics.f1_score(
                  y_probe[te], te_preds, average="macro", zero_division=0
              )
          )
      )
      bal_accs.append(_safe_balanced_accuracy(y_probe[te], te_preds))

      prob_all = clf.predict_proba(x_probe[te])
      fold_auc = _safe_roc_auc(
          y_probe[te], prob_all, is_binary_probe, labels=clf.classes_
      )
      if fold_auc is not None:
        aucs.append(fold_auc)

    results["linear_probe_n_splits"] = n_splits
    results.update(_mean_std_stats(f1s, "linear_probe_f1_macro"))
    results.update(_mean_std_stats(bal_accs, "linear_probe_balanced_accuracy"))
    if aucs:
      results.update(_mean_std_stats(aucs, "linear_probe_auc"))

    # 2. Pairwise One-vs-One Separability Matrix (when 2 < num_classes <= 6)
    pairwise_matrix = _compute_pairwise_roc_auc(
        x_probe,
        y_probe,
        repeated_classes,
        random_state,
        groups=groups_probe,
    )
    if pairwise_matrix:
      results["pairwise_roc_auc"] = pairwise_matrix

  # Official Benchmark Split Evaluation for Classification
  if split_info:
    tr_valid = split_info["train_mask"][valid_mask]
    te_valid = split_info["test_mask"][valid_mask]
    train_y = y_enc[tr_valid]
    test_y = y_enc[te_valid]
    if (
        np.sum(tr_valid) >= 5
        and np.sum(te_valid) >= 5
        and len(np.unique(train_y)) >= 2
    ):
      clf_split = _make_balanced_logreg(random_state)
      clf_split.fit(x_valid[tr_valid], train_y)
      test_preds = clf_split.predict(x_valid[te_valid])
      test_acc = float(metrics.accuracy_score(test_y, test_preds))
      test_bal_acc = _safe_balanced_accuracy(test_y, test_preds)
      test_f1 = float(
          metrics.f1_score(test_y, test_preds, average="macro", zero_division=0)
      )

      test_counts = collections.Counter(test_y)
      test_maj_count = max(test_counts.values()) if test_counts else 0
      test_maj_baseline = (
          round(float(test_maj_count) / len(test_y), 4)
          if test_y.size > 0
          else 0.0
      )

      split_res = {
          "split_column": split_info["col"],
          "n_train": int(np.sum(tr_valid)),
          "n_test": int(np.sum(te_valid)),
          "test_accuracy": round(test_acc, 4),
          "test_balanced_accuracy": round(test_bal_acc, 4),
          "test_majority_baseline": test_maj_baseline,
          "random_baseline": random_baseline,
          "test_macro_f1": round(test_f1, 4),
      }
      try:
        test_probs = clf_split.predict_proba(x_valid[te_valid])
        test_auc = _safe_roc_auc(
            test_y, test_probs, is_binary, labels=clf_split.classes_
        )
        if test_auc is not None:
          split_res["test_roc_auc"] = round(test_auc, 4)
      except ValueError:
        pass
      _attach_split_group_overlap_warning(
          split_res,
          split_info["col"],
          resolved_group_col,
          groups_valid,
          tr_valid,
          te_valid,
      )
      results["benchmark_split"] = split_res

  if (
      "linear_probe_f1_macro_mean" not in results
      and "benchmark_split" not in results
  ):
    results["message"] = (
        "At least 2 classes with >= 2 samples (or entity groups) required for"
        " cross-validated linear probe."
    )
    return results

  results["has_diagnostics"] = True
  results["summary_text"] = _format_diagnostics_summary(
      results, class_names=code_display_map
  )
  return results


def _format_class_display(
    cls_val: str, class_names: dict[str, str] | None = None
) -> str:
  """Formats a class value with its companion display name when available."""
  if class_names and cls_val in class_names:
    comp_name = class_names[cls_val]
    if comp_name and comp_name != cls_val:
      return f"{cls_val} ({comp_name})"
  return cls_val


def _format_diagnostics_summary(
    results: dict[str, Any],
    class_names: dict[str, str] | None = None,
) -> str:
  """Formats a concise plain-text summary table for separability diagnostics."""
  lines = ["--- AEF Embedding Separability Diagnostics ---"]
  target_col = results.get("target_column")
  companion_col = results.get("companion_column")
  if target_col:
    if companion_col:
      lines.append(f"Target: {target_col} (paired with {companion_col})")
    else:
      lines.append(f"Target: {target_col}")
  if "auto_integer_target_note" in results:
    lines.append(results["auto_integer_target_note"])
  n_total = results.get("n_samples", 0)
  n_eval = results.get("n_evaluated", n_total)
  n_missing = results.get("n_missing_target", 0)
  if n_missing > 0:
    lines.append(
        f"Note: Excluded {n_missing} of {n_total} rows with missing target"
        f" values from diagnostics (evaluating N={n_eval} labeled samples;"
        " unlabeled rows not dropped prior to projection)."
    )
  if "cv_group_column" in results:
    lines.append(
        f"Note: Grouped cross-validation by '{results['cv_group_column']}'"
        f" ({results['n_unique_groups']} unique groups across {n_eval}"
        " observations) to prevent multi-epoch data leakage."
    )
  if results.get("n_excluded_singleton_classes", 0) > 0:
    n_sing = results["n_excluded_singleton_classes"]
    lines.append(
        f"Note: Excluded {n_sing} singleton class(es) (<2 samples/groups) from"
        " cross-validated linear probe."
    )
  if results.get("target_type") == "regression":
    k_sp = results.get("linear_probe_n_splits", 5)
    lines.extend([
        (
            f"Target Type: Continuous Regression (N={n_eval},"
            f" Range=[{_format_scale_value(results['target_min'], 3)},"
            f" {_format_scale_value(results['target_max'], 3)}],"
            f" Mean={_format_scale_value(results['target_mean'], 3)})"
        ),
        (
            f"Linear Probe ({k_sp}-Fold CV Ridge R²):"
            f" {results['linear_probe_r2_mean']:.4f} ±"
            f" {results['linear_probe_r2_std']:.4f} (opt"
            f" alpha={results['linear_probe_best_alpha']})"
        ),
        (
            f"Linear Probe ({k_sp}-Fold CV Pearson r):"
            f" {results['linear_probe_pearson_r_mean']:.4f} ±"
            f" {results['linear_probe_pearson_r_std']:.4f}"
        ),
        (
            f"Linear Probe ({k_sp}-Fold CV RMSE / MAE):"
            f" {_format_scale_value(results['linear_probe_rmse_mean'], 4)} /"
            f" {_format_scale_value(results['linear_probe_mae_mean'], 4)}"
        ),
    ])
    if "benchmark_split" in results:
      bs = results["benchmark_split"]
      lines.append(
          f"Benchmark Split ({bs['n_train']} train / {bs['n_test']} test): "
          f"Test R²={bs['test_r2']:.4f}, Pearson r={bs['test_pearson_r']:.4f}, "
          f"RMSE={_format_scale_value(bs['test_rmse'], 4)}, "
          f"MAE={_format_scale_value(bs['test_mae'], 4)}"
      )
      if "shared_groups_warning" in bs:
        lines.append(bs["shared_groups_warning"])
  else:
    n_cls = len(results.get("classes", []))
    maj_display = _format_class_display(
        str(results.get("majority_class_name", "")), class_names
    )
    lines.append(
        f"Cohort: {n_eval} samples across {n_cls} classes"
        f" (Random Base: {results['random_baseline']*100:.1f}% | Majority"
        f" [{maj_display}]: {results['majority_class_baseline']*100:.1f}%)"
    )
    if "linear_probe_f1_macro_mean" in results:
      k_sp = results.get("linear_probe_n_splits", 5)
      cv_parts: list[str] = []
      if "linear_probe_balanced_accuracy_mean" in results:
        cv_parts.append(
            f"Bal Acc={results['linear_probe_balanced_accuracy_mean']:.4f}"
        )
      if "linear_probe_auc_mean" in results:
        cv_parts.append(
            f"ROC-AUC={results['linear_probe_auc_mean']:.4f} ±"
            f" {results['linear_probe_auc_std']:.4f}"
        )
      cv_parts.append(
          f"Macro F1={results['linear_probe_f1_macro_mean']:.4f} ±"
          f" {results['linear_probe_f1_macro_std']:.4f}"
      )
      lines.append(f"Linear Probe ({k_sp}-Fold CV): " + " | ".join(cv_parts))
    if "benchmark_split" in results:
      bs = results["benchmark_split"]
      auc_part = (
          f", ROC-AUC={bs['test_roc_auc']:.4f}" if "test_roc_auc" in bs else ""
      )
      lines.append(
          f"Benchmark Split ({bs['n_train']} train / {bs['n_test']} test): Bal"
          f" Acc={bs['test_balanced_accuracy']:.4f}, Macro"
          f" F1={bs['test_macro_f1']:.4f}{auc_part}"
      )
      if "shared_groups_warning" in bs:
        lines.append(bs["shared_groups_warning"])
    if "pairwise_roc_auc" in results:
      pairs = [
          f"{_format_class_display(str(v['class_a']), class_names)} vs"
          f" {_format_class_display(str(v['class_b']), class_names)}:"
          f" {v['roc_auc_mean']:.4f}"
          for v in results["pairwise_roc_auc"].values()
      ]
      lines.append("Pairwise ROC-AUC: " + " | ".join(pairs))
  lines.append("----------------------------------------------")
  return "\n".join(lines)


def detect_companion_bijection_records(
    metadata: list[dict[str, Any]],
    target_col: str,
) -> tuple[str | None, dict[Any, Any], bool]:
  """Detects a 1-to-1 `<col>`/`<col>_code` <-> `<col>_name` bijection on records."""
  if not metadata or not target_col or target_col not in metadata[0]:
    return None, {}, False
  is_name_col = target_col.lower().endswith("_name") and len(target_col) > 5
  if is_name_col:
    stem = target_col[:-5]
    candidates = [stem, f"{stem}_code"]
  elif target_col.lower().endswith("_code") and len(target_col) > 5:
    candidates = [f"{target_col}_name", f"{target_col[:-5]}_name"]
  else:
    candidates = [f"{target_col}_name"]
  lower_map = {k.lower(): k for k in metadata[0].keys()}
  companion_col = next(
      (
          c if c in metadata[0] else lower_map[c.lower()]
          for c in candidates
          if c in metadata[0] or c.lower() in lower_map
      ),
      None,
  )
  if (
      not companion_col
      or companion_col == target_col
      or is_system_or_id_col(companion_col, exclude_time_and_split=False)
  ):
    return None, {}, is_name_col

  code_to_name: dict[int | str, str] = {}
  name_to_code: dict[str, int | str] = {}
  for row in metadata:
    t_raw = row.get(target_col)
    c_raw = row.get(companion_col)
    t_miss = _is_missing_label(t_raw)
    c_miss = _is_missing_label(c_raw)
    if t_miss != c_miss:
      return None, {}, is_name_col
    if t_miss:
      continue
    raw_code = c_raw if is_name_col else t_raw
    raw_name = t_raw if is_name_col else c_raw
    code_norm = _coerce_code(raw_code)
    name_norm = str(raw_name).strip()
    if code_norm in code_to_name and code_to_name[code_norm] != name_norm:
      return None, {}, is_name_col
    if name_norm in name_to_code and name_to_code[name_norm] != code_norm:
      return None, {}, is_name_col
    code_to_name[code_norm] = name_norm
    name_to_code[name_norm] = code_norm

  if not code_to_name:
    return None, {}, is_name_col
  companion_map: dict[Any, Any] = (
      dict(name_to_code) if is_name_col else dict(code_to_name)
  )
  return companion_col, companion_map, is_name_col


def _lookup_companion_value(companion_map: dict[Any, Any], val: Any) -> Any:
  """Looks up `val` in `companion_map` across int/str representations."""
  if val in companion_map:
    return companion_map[val]
  coerced = _coerce_code(val)
  if coerced in companion_map:
    return companion_map[coerced]
  return companion_map.get(str(val).strip())


@dataclasses.dataclass(frozen=True)
class _ColumnResolution:
  """Resolved target column type and optional 1-to-1 companion bijection."""

  col_type: str
  parsed_floats: list[float]
  unique_non_empty: set[str]
  companion_col: str | None
  companion_map: dict[Any, Any]
  is_name_col: bool


def _resolve_column_type_and_companion(
    metadata: list[dict[str, Any]] | None,
    col: str | None,
    vals: list[Any],
    target_type: str = "auto",
) -> _ColumnResolution:
  """Resolves column target type alongside any 1-to-1 companion bijection."""
  companion_col, companion_map, is_name_col = (
      detect_companion_bijection_records(metadata, col)
      if (metadata and col and len(metadata) == len(vals))
      else (None, {}, False)
  )
  mode = _normalize_target_type(target_type)
  col_type, parsed_floats, unique_non_empty = _classify_column_values(
      vals, target_type=mode
  )
  if (
      mode == "auto"
      and col_type == "continuous"
      and companion_col
      and not is_name_col
      and metadata
  ):
    valid_f = [f for f in parsed_floats if np.isfinite(f)]
    comp_vals = [m.get(companion_col) for m in metadata]
    comp_type, _, _ = _classify_column_values(comp_vals, target_type="auto")
    if (
        valid_f
        and all(float(f).is_integer() for f in valid_f)
        and comp_type == "categorical"
    ):
      col_type = "categorical"
  return _ColumnResolution(
      col_type=col_type,
      parsed_floats=parsed_floats,
      unique_non_empty=unique_non_empty,
      companion_col=companion_col,
      companion_map=companion_map,
      is_name_col=is_name_col,
  )


def encode_column_spec(
    metadata: list[dict[str, Any]],
    col: str,
    target_type: str = "auto",
    palette: Sequence[str] | None = None,
    vis_min: float | None = None,
    vis_max: float | None = None,
    force: bool = False,
) -> dict[str, Any] | None:
  """Computes canonical `TargetColorSpec` metadata for a single column."""
  vals = [m.get(col) for m in metadata]
  mode = _normalize_target_type(target_type)
  resolved = _resolve_column_type_and_companion(
      metadata,
      col,
      vals,
      target_type=mode,
  )
  col_type = resolved.col_type
  parsed_floats = resolved.parsed_floats

  has_explicit_vis = (
      palette is not None or vis_min is not None or vis_max is not None
  )
  if col_type == "invalid":
    if not resolved.unique_non_empty:
      if has_explicit_vis:
        raise ValueError(f"Column '{col}' contains no valid non-empty values.")
      return None
    if not force and not has_explicit_vis:
      return None
    if mode == "continuous" or vis_min is not None or vis_max is not None:
      valid_single = [_try_parse_float(v) for v in vals]
      if any(np.isfinite(f) for f in valid_single):
        col_type = "continuous"
        parsed_floats = valid_single
      else:
        col_type = "categorical"
    else:
      col_type = "categorical"

  if col_type == "continuous":
    validate_vis_bounds("regression", vis_min, vis_max)
    t_arr = np.asarray(
        [f for f in parsed_floats if np.isfinite(f)], dtype=float
    )
    if t_arr.size == 0:
      if has_explicit_vis:
        raise ValueError(
            f"Column '{col}' has no finite numeric values for continuous"
            " visualization."
        )
      return None
    vmin, vmax = compute_continuous_vis_bounds(
        t_arr, vis_min=vis_min, vis_max=vis_max
    )
    vis_params: dict[str, Any] = {"min": vmin, "max": vmax}
    if vis_min is not None:
      vis_params["explicit_min"] = True
    if vis_max is not None:
      vis_params["explicit_max"] = True
    if palette is not None:
      vis_params["palette"] = list(palette)
    return {
        "task": "regression",
        "target_column": col,
        "vis_params": vis_params,
    }

  validate_vis_bounds("classification", vis_min, vis_max)
  valid_f = [f for f in parsed_floats if np.isfinite(f)]
  non_empty_raw = [v for v in vals if not _is_missing_label(v)]
  is_all_int = bool(
      valid_f
      and len(valid_f) == len(non_empty_raw)
      and all(float(f).is_integer() for f in valid_f)
  )
  norm_vals = [
      int(round(float(v))) if is_all_int else str(v).strip()
      for v in non_empty_raw
  ]
  counts = collections.Counter(norm_vals)
  if (
      not force
      and palette is None
      and len(counts) > MAX_CATEGORICAL_SPEC_CARDINALITY
  ):
    return None

  def _sort_key_for_val(v: Any) -> tuple[int, float, str]:
    raw_code = (
        _lookup_companion_value(resolved.companion_map, v)
        if (resolved.companion_map and resolved.is_name_col)
        else v
    )
    return _code_sort_key(_coerce_code(raw_code))

  all_vals = sorted(counts.keys(), key=_sort_key_for_val)
  valid_vals = [v for v in all_vals if counts[v] >= 2]
  singleton_vals = [v for v in all_vals if counts[v] < 2]
  ordered_vals = valid_vals + singleton_vals

  val_to_color: dict[Any, str] = {}
  if palette is not None:
    if len(palette) == len(all_vals):
      val_to_color = {v: palette[i] for i, v in enumerate(all_vals)}
    elif valid_vals and len(palette) == len(valid_vals):
      for i, v in enumerate(valid_vals):
        val_to_color[v] = palette[i]
      used_lower = {c.lower() for c in palette}
      fallback_pool = [
          c
          for c in default_classification_palette(
              len(ordered_vals) + len(palette)
          )
          if c.lower() not in used_lower
      ]
      for j, v in enumerate(singleton_vals):
        val_to_color[v] = fallback_pool[j % len(fallback_pool)]
    else:
      if valid_vals and singleton_vals:
        active_str = ", ".join(f"{i}={v!r}" for i, v in enumerate(valid_vals))
        all_str = ", ".join(f"{i}={v!r}" for i, v in enumerate(all_vals))
        raise ValueError(
            f"`--palette` has {len(palette)} colors for '{col}'. Pass"
            f" {len(valid_vals)} colors for active classes [{active_str}] or"
            f" {len(all_vals)} colors for all classes in sorted order"
            f" [{all_str}], or omit `--palette`."
        )
      expected_vals = valid_vals if valid_vals else all_vals
      active_str = ", ".join(f"{i}={v!r}" for i, v in enumerate(expected_vals))
      raise ValueError(
          f"`--palette` has {len(palette)} colors for {len(expected_vals)}"
          f" classes in '{col}'. Pass {len(expected_vals)} colors matching"
          f" sorted class order: [{active_str}], or omit `--palette`."
      )

  classes_meta: list[dict[str, Any]] = []
  for i, v in enumerate(ordered_vals):
    if resolved.companion_map:
      comp_val = _lookup_companion_value(resolved.companion_map, v)
      code = _coerce_code(comp_val if resolved.is_name_col else v)
      name = str(v if resolved.is_name_col else comp_val).strip()
    else:
      code = _coerce_code(v)
      name = str(code)
    entry: dict[str, Any] = {
        "index": i,
        "code": code,
        "name": name,
        "count": int(counts[v]),
    }
    if v in val_to_color:
      entry["color"] = val_to_color[v]
    classes_meta.append(entry)

  spec: dict[str, Any] = {
      "task": "classification",
      "target_column": col,
      **(
          {"companion_column": resolved.companion_col}
          if resolved.companion_col
          else {}
      ),
      "classes": classes_meta,
  }
  if palette is not None:
    spec["vis_params"] = {
        "min": 0,
        "max": max(0, len(classes_meta) - 1),
        "palette": [c["color"] for c in classes_meta],
    }
  return spec


def build_column_specs(
    metadata: list[dict[str, Any]],
    active_col: str | None = None,
    target_type: str = "auto",
    palette: Sequence[str] | None = None,
    vis_min: float | None = None,
    vis_max: float | None = None,
) -> dict[str, dict[str, Any]]:
  """Builds full-cohort `column_specs` for all retained metadata columns."""
  if not metadata:
    return {}
  specs: dict[str, dict[str, Any]] = {}
  for col in metadata[0].keys():
    if col.lower() in GEOMETRY_COLUMNS:
      continue
    is_active = bool(active_col and col == active_col)
    if not is_active and is_system_or_id_col(col, exclude_time_and_split=False):
      continue
    spec = encode_column_spec(
        metadata,
        col,
        target_type=target_type if is_active else "auto",
        palette=palette if is_active else None,
        vis_min=vis_min if is_active else None,
        vis_max=vis_max if is_active else None,
        force=is_active,
    )
    if spec is not None:
      specs[col] = spec

  if active_col and active_col in specs:
    active_spec = specs[active_col]
    comp_col = active_spec.get("companion_column")
    has_override = (
        _normalize_target_type(target_type) != "auto"
        or palette is not None
        or vis_min is not None
        or vis_max is not None
    )
    if comp_col and has_override and comp_col in metadata[0]:
      comp_spec = encode_column_spec(
          metadata,
          comp_col,
          target_type=(
              "categorical"
              if active_spec.get("task") == "classification"
              else "continuous"
          ),
          palette=palette,
          vis_min=vis_min,
          vis_max=vis_max,
          force=True,
      )
      if comp_spec is not None:
        specs[comp_col] = comp_spec
  return specs


def generate_sidecar_manifest(
    coords: np.ndarray,
    metadata: list[dict[str, Any]],
    method: str = "pca",
    dims: int = 3,
    evr: np.ndarray | None = None,
    all_coordinates: dict[str, np.ndarray] | None = None,
    color_by: str | None = None,
    color_by_explicit: bool | None = None,
    column_specs: dict[str, dict[str, Any]] | None = None,
    diagnostics: dict[str, Any] | None = None,
    title: str = "AEF Embedding Projection",
) -> dict[str, Any]:
  """Generates a structured JSON manifest for downstream dashboards and sidecars."""
  primary_method = "pca" if method == "all" else method
  axis_names = get_axis_names(primary_method, dims)
  clean_meta = [
      {
          k: sanitize_for_json(v)
          for k, v in m.items()
          if k.lower() not in GEOMETRY_COLUMNS
      }
      for m in metadata
  ]
  manifest: dict[str, Any] = {
      "type": "embedding_projection",
      "title": title,
      "method": method,
      "dimensions": dims,
      "axes": axis_names,
      "n_samples": len(coords),
      "coordinates": coords.tolist(),
      "metadata": clean_meta,
  }
  if color_by:
    manifest["color_by"] = color_by
  if color_by_explicit is not None:
    manifest["color_by_explicit"] = bool(color_by_explicit)
  if column_specs:
    manifest["column_specs"] = column_specs
    active_spec = column_specs.get(color_by) if color_by else None
    if active_spec:
      for k in (
          "task",
          "target_column",
          "companion_column",
          "vis_params",
          "classes",
      ):
        if k in active_spec and active_spec[k] is not None:
          manifest[k] = active_spec[k]
  if all_coordinates and len(all_coordinates) > 1:
    manifest["all_coordinates"] = {
        m: c.tolist() for m, c in all_coordinates.items()
    }
  if evr is not None:
    manifest["explained_variance_ratio"] = [float(v) for v in evr]
    manifest["cumulative_variance"] = float(np.sum(evr))
  if diagnostics:
    manifest["diagnostics"] = diagnostics
  return sanitize_for_json(manifest)
