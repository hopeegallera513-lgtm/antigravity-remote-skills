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
#     "numba>=0.64",
#     "numpy",
#     "pandas",
#     "pyarrow",
#     "scikit-learn",
#     "umap-learn",
# ]
# ///

"""AEF Embedding Projector: Dimensionality Reduction & Diagnostics.

Projects 64-dimensional AlphaEarth Foundations (AEF) satellite embeddings down
into human-interpretable 2D/3D scatter plots and separability diagnostics.
"""

import argparse
from collections.abc import Sequence
import json
import os
import sys
from typing import Any
import numpy as np

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_projection_utils():
  """Lazily imports sibling `projection_utils` module."""
  if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
  import projection_utils

  return projection_utils


def project_embeddings(
    data: str | Any,
    method: str = "pca",
    dims: int = 3,
    color_by: str | None = None,
    target_type: str = "auto",
    palette: str | Sequence[str] | None = None,
    vis_min: float | None = None,
    vis_max: float | None = None,
    output: str | None = None,
    max_samples: int = 25000,
    random_state: int = 42,
    diagnostics: bool = True,
    split_column: str | None = None,
    title: str = "AEF Embedding Projection",
) -> dict[str, Any]:
  """Programmatic entrypoint to project AEF embeddings down into 2D/3D space."""
  if data is None:
    raise ValueError("Missing required input `data`.")

  method = method.lower().strip()
  if method not in ("pca", "umap", "tsne", "all"):
    raise ValueError(
        f"Invalid projection method '{method}'. Expected 'pca', 'umap', 'tsne',"
        " or 'all'."
    )
  primary_method = "pca" if method == "all" else method
  if dims not in (2, 3):
    raise ValueError(f"Invalid dimensions '{dims}'. Expected 2 or 3.")
  if max_samples < dims:
    raise ValueError(
        f"Invalid `max_samples` ({max_samples}); must be >= `dims` ({dims})."
    )

  projection_utils = _load_projection_utils()
  target_type = projection_utils._normalize_target_type(target_type)
  parsed_palette = projection_utils.parse_palette(palette)
  color_by_explicit = bool(color_by and str(color_by).strip())

  print("=== AEF Embedding Projector ===")
  x_mat, metadata, emb_cols = projection_utils.load_tabular_embeddings(data)
  n_samples = len(x_mat)
  if n_samples < dims:
    raise ValueError(
        f"Loaded {n_samples} valid sample(s), which is fewer than the"
        f" requested `dims={dims}`."
    )
  print(
      f"Loaded {n_samples} samples with {len(emb_cols)} embedding dimensions."
  )

  if metadata:
    if color_by:
      color_by = projection_utils.resolve_column_name(
          color_by, metadata[0], "Color/target column"
      )
    if split_column:
      split_column = projection_utils.resolve_column_name(
          split_column, metadata[0], "Split column"
      )

  diag_col = color_by or projection_utils.find_default_label_column(metadata)
  if not diag_col and (
      parsed_palette is not None or vis_min is not None or vis_max is not None
  ):
    raise ValueError(
        "`--palette`, `--vis_min`, and `--vis_max` require a target column"
        " (`--color_by`)."
    )
  column_specs = projection_utils.build_column_specs(
      metadata,
      active_col=diag_col,
      target_type=target_type,
      palette=parsed_palette if diag_col else None,
      vis_min=vis_min if diag_col else None,
      vis_max=vis_max if diag_col else None,
  )

  if not color_by and diag_col and metadata:
    other_cols = [
        k
        for k in metadata[0].keys()
        if k != diag_col and not projection_utils.is_system_or_id_col(k)
    ]
    if other_cols:
      print(
          f"Auto-selected target column '{diag_col}' (other candidate columns:"
          f" {other_cols}; pass --color_by to override)."
      )
  # Run the intrinsic 64D linear/Ridge probe on the full valid cohort prior to
  # `--max_samples` 2D/3D manifold subsampling so probe metrics remain
  # invariant across `--method` (`pca`, `umap`, `tsne`, `all`).
  diag_results = None
  if diagnostics and metadata and diag_col and diag_col in metadata[0]:
    print(f"\nComputing objective separability diagnostics on '{diag_col}'...")
    diag_results = projection_utils.compute_separability_diagnostics(
        x_mat,
        [m.get(diag_col) for m in metadata],
        random_state=random_state,
        metadata=metadata,
        split_column=split_column,
        target_type=target_type,
        target_column=diag_col,
    )
    if diag_results.get("has_diagnostics"):
      print(diag_results.get("summary_text", ""))
    elif "message" in diag_results:
      print(f"Diagnostics: {diag_results['message']}")

  if n_samples > max_samples and method in ("umap", "tsne", "all"):
    print(
        f"Applying subsampling safety cap: {n_samples} -> {max_samples} samples"
        f" for {method.upper()}..."
    )
    sub_idx = projection_utils.subsample_preserving_groups(
        n_samples,
        max_samples,
        metadata,
        random_state=random_state,
    )
    x_mat, metadata, n_samples = (
        x_mat[sub_idx],
        [metadata[i] for i in sub_idx],
        len(sub_idx),
    )
    if n_samples < dims:
      raise ValueError(
          f"Subsampling retained {n_samples} sample(s), which is fewer than"
          f" the requested `dims={dims}`."
      )
    if diag_results is not None:
      diag_results["n_projected"] = n_samples

  evr = None
  coords_map: dict[str, np.ndarray] = {}
  methods_to_run = ["pca", "umap", "tsne"] if method == "all" else [method]
  for m_name in methods_to_run:
    if m_name == "pca":
      print(f"Computing PCA ({dims}D)...")
      c_pca, evr, _ = projection_utils.compute_pca(x_mat, n_components=dims)
      evr_str = ", ".join(f"PC{i+1}: {v*100:.1f}%" for i, v in enumerate(evr))
      print(
          f"PCA complete. Explained Variance: {evr_str} (Cumulative:"
          f" {np.sum(evr)*100:.1f}%)"
      )
      coords_map["pca"] = c_pca
    elif m_name == "umap":
      print(f"Computing UMAP ({dims}D)...")
      coords_map["umap"] = projection_utils.compute_umap(
          x_mat, n_components=dims, random_state=random_state
      )
      print("UMAP projection complete.")
    else:
      print(f"Computing t-SNE ({dims}D)...")
      coords_map["tsne"] = projection_utils.compute_tsne(
          x_mat, n_components=dims, random_state=random_state
      )
      print("t-SNE projection complete.")
  coords = coords_map[primary_method]

  res: dict[str, Any] = {
      "method": method,
      "dimensions": dims,
      "n_samples": n_samples,
      "coordinates": coords,
      "metadata": metadata,
  }
  if len(coords_map) > 1:
    res["all_coordinates"] = coords_map
  if evr is not None:
    res["explained_variance_ratio"] = evr
    res["cumulative_variance"] = float(np.sum(evr))
  if diag_results:
    res["diagnostics"] = diag_results

  manifest = projection_utils.generate_sidecar_manifest(
      coords,
      metadata,
      method=method,
      dims=dims,
      evr=evr,
      all_coordinates=coords_map,
      color_by=diag_col,
      color_by_explicit=color_by_explicit,
      column_specs=column_specs,
      diagnostics=diag_results,
      title=title,
  )
  res["manifest"] = manifest
  if output:
    output_path = os.path.expanduser(os.fspath(output))
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
      json.dump(manifest, f, indent=2, allow_nan=False)
    res["manifest_path"] = output_path
    print(f"Generated Sidecar Projection JSON manifest to {output_path}")
  return res


def main(argv: Sequence[str] | None = None) -> None:
  parser = argparse.ArgumentParser(
      description=(
          "AEF Embedding Projector: Dimensionality Reduction & Separability"
          " Diagnostics."
      )
  )
  parser.add_argument(
      "--input",
      "-i",
      required=True,
      help="Input .csv or .parquet table containing 64D embeddings (A00-A63).",
  )
  parser.add_argument(
      "--method",
      "-m",
      default="pca",
      choices=["pca", "umap", "tsne", "all"],
      help="Dimensionality reduction method (default: pca).",
  )
  parser.add_argument(
      "--dims",
      "-d",
      type=int,
      default=3,
      choices=[2, 3],
      help="Number of output projection dimensions (default: 3).",
  )
  parser.add_argument(
      "--color_by",
      "--color-by",
      "-c",
      dest="color_by",
      default=None,
      help=(
          "Target or metadata column for coloring and separability diagnostics."
      ),
  )
  parser.add_argument(
      "--target_type",
      "--target-type",
      dest="target_type",
      default="auto",
      choices=["auto", "categorical", "continuous"],
      help=(
          "Target evaluation type for --color_by: auto (default), categorical,"
          " or continuous."
      ),
  )
  parser.add_argument(
      "--palette",
      default=None,
      help=(
          "Comma-separated 6-digit hex color strings (#RRGGBB) for --color_by."
      ),
  )
  parser.add_argument(
      "--vis_min",
      "--vis-min",
      dest="vis_min",
      type=float,
      default=None,
      help="Minimum display bound for continuous --color_by targets.",
  )
  parser.add_argument(
      "--vis_max",
      "--vis-max",
      dest="vis_max",
      type=float,
      default=None,
      help="Maximum display bound for continuous --color_by targets.",
  )
  parser.add_argument(
      "--split_column",
      "--split-column",
      dest="split_column",
      default=None,
      help="Column defining train/test benchmark split (default: split).",
  )
  parser.add_argument(
      "--no-diagnostics",
      "--no_diagnostics",
      dest="diagnostics",
      action="store_false",
      default=True,
      help="Skip separability diagnostics and linear probe evaluation.",
  )
  parser.add_argument(
      "--output",
      "-o",
      required=True,
      help="Destination file path for the generated JSON projection manifest.",
  )
  parser.add_argument(
      "--max_samples",
      "--max-samples",
      dest="max_samples",
      type=int,
      default=25000,
      help="Subsampling cap for UMAP/t-SNE projections (default: 25000).",
  )
  parser.add_argument(
      "--random_state",
      "--random-state",
      dest="random_state",
      type=int,
      default=42,
      help=(
          "Random seed for reproducible projections and CV splits (default:"
          " 42)."
      ),
  )
  parser.add_argument(
      "--title",
      default="AEF Embedding Projection",
      help="Display title for the generated projection manifest.",
  )

  raw_argv = list(sys.argv[1:] if argv is None else argv)
  norm_argv: list[str] = []
  neg_value_flags = ("--vis_min", "--vis-min", "--vis_max", "--vis-max")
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
  args = parser.parse_args(norm_argv)

  try:
    project_embeddings(
        data=args.input,
        method=args.method,
        dims=args.dims,
        color_by=args.color_by,
        target_type=args.target_type,
        palette=args.palette,
        vis_min=args.vis_min,
        vis_max=args.vis_max,
        output=args.output,
        max_samples=args.max_samples,
        random_state=args.random_state,
        diagnostics=args.diagnostics,
        split_column=args.split_column,
        title=args.title,
    )
  except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
  main()
