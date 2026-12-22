# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "rdkit",
#     "numpy",
#     "pandas",
#     "scipy",
#     "scikit-learn",
#     "matplotlib",
#     "joblib",
#     "seaborn>=0.12.0",
# ]
# ///
"""Inference engine for small-N congeneric series QSAR and ML models.

Loads serialized model bundles (.joblib) produced by congeneric_series_ml.py,
extracts matching molecular features using the authoritative feature computation
pipeline, applies the fitted preprocessor, predicts target endpoint values, and
enforces rigorous Applicability Domain (AD) safeguards using maximum Tanimoto
similarity to the training distribution.
"""

import argparse
from collections.abc import Sequence
import os
import sys
from typing import Any, Final

import __main__
import joblib
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit import DataStructs
from rdkit.Chem import AllChem

# Add script directory to sys.path so congeneric_series_ml can be imported.
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir not in sys.path:
  sys.path.insert(0, _script_dir)

from congeneric_series_ml import (
    BoundedRegressor,
    LeakageFreePreprocessor,
    SHAPE_3D_DESCRIPTOR_COLS,
    TaskType,
    compute_molecular_features,
    parse_valid_smiles,
)
from custom_model_api import (
    AdaptiveLogisticClassifier,
    AdaptiveSVCClassifier,
    EnsembleUncertaintyWrapper,
    FeaturizerModelWrapper,
    INPUT_MODES,
    PortableCustomEstimator,
    load_model_bundle,
    model_supports_uncertainty,
    predict_with_uncertainty,
)
from regime_config import (
    DEFAULT_MORGAN_FP_BITS,
    DEFAULT_MORGAN_FP_RADIUS,
)

# Ensure unpickling compatibility for bundles pickled when congeneric_series_ml
# or custom_model_api ran as __main__.
for _compat_cls in (
    BoundedRegressor,
    LeakageFreePreprocessor,
    AdaptiveLogisticClassifier,
    AdaptiveSVCClassifier,
    EnsembleUncertaintyWrapper,
    FeaturizerModelWrapper,
    PortableCustomEstimator,
):
  setattr(__main__, _compat_cls.__name__, _compat_cls)


try:
  from rdkit.Chem import rdFingerprintGenerator

  _mfpgen = rdFingerprintGenerator.GetMorganGenerator(
      radius=DEFAULT_MORGAN_FP_RADIUS, fpSize=DEFAULT_MORGAN_FP_BITS
  )

  def _mol_to_fp(m: Chem.Mol):
    return _mfpgen.GetFingerprint(m)

except (ImportError, AttributeError):

  def _mol_to_fp(m: Chem.Mol):
    return AllChem.GetMorganFingerprintAsBitVect(
        m, DEFAULT_MORGAN_FP_RADIUS, nBits=DEFAULT_MORGAN_FP_BITS
    )


_SMILES_COL_CANDIDATES: Final[tuple[str, ...]] = (
    "Clean_SMILES",
    "SMILES",
    "canonical_smiles",
    "smiles",
    "Smiles",
)
_ID_COL_CANDIDATES: Final[tuple[str, ...]] = (
    "Compound_ID",
    "compound_id",
    "ID",
    "id",
    "Name",
    "name",
    "Molecule_ID",
)
_P_SCALE_KEYWORDS: Final[tuple[str, ...]] = (
    "pki",
    "pic50",
    "pkd",
    "pec50",
    "pchembl",
)
# Physical thermodynamic & aqueous diffusion limits for p-scale affinities.
_P_SCALE_MIN: Final[float] = 0.0
_P_SCALE_MAX: Final[float] = 15.0


def compute_max_tanimoto(
    query_mol: Chem.Mol | None, train_fps: Sequence[Any]
) -> float:
  """Computes maximum Tanimoto similarity of query molecule to training set.

  Args:
    query_mol: Parsed RDKit molecule, or None if the candidate SMILES failed
      parsing.
    train_fps: Precomputed Morgan fingerprint bitvectors for the training set.

  Returns:
    Maximum Tanimoto similarity in [0.0, 1.0] for a valid `query_mol` (`0.0` if
    `train_fps` is empty or shares zero fingerprint bits), or `NaN` when
    `query_mol` is None.
  """
  if query_mol is None:
    return float("nan")
  if not train_fps:
    return 0.0
  q_fp = _mol_to_fp(query_mol)
  sims = DataStructs.BulkTanimotoSimilarity(q_fp, list(train_fps))
  return float(max(sims)) if sims else 0.0


def _resolve_smiles_col(df: pd.DataFrame, smiles_col: str) -> str:
  """Resolves and validates the SMILES column name against `df.columns`."""
  if smiles_col in df.columns:
    return smiles_col
  if not smiles_col or smiles_col in _SMILES_COL_CANDIDATES:
    resolved = next(
        (c for c in _SMILES_COL_CANDIDATES if c in df.columns), None
    )
    if resolved is not None:
      return resolved
    raise ValueError(
        f"SMILES column {smiles_col!r} not found in DataFrame columns"
        f" {list(df.columns)} (also checked {list(_SMILES_COL_CANDIDATES)})."
    )
  raise ValueError(
      f"SMILES column {smiles_col!r} not found in DataFrame columns"
      f" {list(df.columns)}."
  )


def _resolve_id_col(df: pd.DataFrame, id_col: str | None) -> str | None:
  """Resolves an identifier column in `df.columns`, or None if absent."""
  if id_col:
    if id_col in df.columns:
      return id_col
    raise ValueError(
        f"ID column {id_col!r} not found in DataFrame columns"
        f" {list(df.columns)}."
    )
  return next((c for c in _ID_COL_CANDIDATES if c in df.columns), None)


def score_candidate_dataframe(
    df: pd.DataFrame,
    bundle: dict[str, Any],
    smiles_col: str = "SMILES",
    id_col: str | None = None,
    min_tanimoto: float = 0.40,
) -> pd.DataFrame:
  """Scores candidate molecules with applicability-domain safeguards.

  Args:
    df: Candidate molecule table.
    bundle: Serialized QSAR model dictionary produced by
      `congeneric_series_ml.py`.
    smiles_col: Requested SMILES column name. When set to a standard alias (such
      as default `"SMILES"`) and absent from `df`, falls back across
      `Clean_SMILES`, `SMILES`, `canonical_smiles`, `smiles`, and `Smiles`.
    id_col: Optional compound identifier column name. When None, preserves the
      first matching standard identifier column (`Compound_ID`, `compound_id`,
      `ID`, `id`, `Name`, `name`, `Molecule_ID`) if present in `df`, or
      synthesizes `CMPD_0001...` identifiers otherwise.
    min_tanimoto: Minimum nearest-neighbor Morgan Tanimoto similarity required
      for `In_Applicability_Domain=True`.

  Returns:
    Scored DataFrame aligned 1:1 with `df` rows, retaining unparseable SMILES
    rows with `NaN` predictions and `NaN` `Max_Tanimoto_Similarity` under
    `Confidence_Tier="INVALID_SMILES"`.

  Raises:
    ValueError: If no valid SMILES column or explicit `id_col` is present in
      `df.columns`, or when the bundle `input_mode` or `task_type` is
      unsupported.
  """
  df = df.reset_index(drop=True)
  actual_smiles_col = _resolve_smiles_col(df, smiles_col)
  resolved_id_col = _resolve_id_col(df, id_col)

  model = bundle["model"]
  prep = bundle.get("preprocessor")
  fset_name = bundle.get("feature_set", "2D Descriptors")
  target_name = bundle.get("target", "Target")
  required_cols = list(bundle.get("feature_cols") or [])
  model_name = bundle.get("model_name", type(model).__name__)
  training_smiles = bundle.get("training_smiles", [])
  training_fp_bytes = bundle.get("training_fp_bytes")
  featurizer_cfg = dict(bundle.get("featurizer_config") or {})
  train_range = bundle.get("training_range")
  task_type = str(bundle.get("task_type") or TaskType.REGRESSION)
  if task_type not in (TaskType.REGRESSION, TaskType.CLASSIFICATION):
    raise ValueError(
        f"Unsupported bundle task_type {task_type!r}; expected"
        f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
    )
  input_mode = str(bundle.get("input_mode") or "tabular")
  if input_mode not in INPUT_MODES:
    raise ValueError(
        f"Unsupported bundle input_mode {input_mode!r}; expected one of"
        f" {INPUT_MODES}."
    )
  class_labels = bundle.get("class_labels")
  emit_std = model_supports_uncertainty(model, task_type=task_type)

  fp_bit_indices = [
      int(c[3:])
      for c in required_cols
      if c.startswith("FP_") and c[3:].isdigit()
  ]
  cfg_fp_bits = int(
      featurizer_cfg.get(
          "fp_bits",
          max(fp_bit_indices) + 1 if fp_bit_indices else DEFAULT_MORGAN_FP_BITS,
      )
  )
  cfg_fp_radius = int(featurizer_cfg.get("fp_radius", DEFAULT_MORGAN_FP_RADIUS))
  cfg_fp_chirality = bool(featurizer_cfg.get("fp_chirality", False))
  cfg_fp_counts = bool(featurizer_cfg.get("fp_counts", False))
  needs_3d = (
      "3D" in fset_name
      or "Shape" in fset_name
      or any(c in SHAPE_3D_DESCRIPTOR_COLS for c in required_cols)
  )

  if df.empty:
    cols = [
        resolved_id_col or "Compound_ID",
        "SMILES",
        f"Predicted_{target_name}",
    ]
    if task_type == TaskType.CLASSIFICATION:
      cols.append(f"Predicted_Prob_{target_name}")
    if emit_std:
      cols.append(f"Predicted_{target_name}_Std")
    cols.extend([
        "Max_Tanimoto_Similarity",
        "In_Applicability_Domain",
        "Confidence_Tier",
    ])
    if train_range and task_type != TaskType.CLASSIFICATION:
      cols.extend(["Extrapolated_Beyond_Train", "Training_Range"])
    cols.extend(["Model_Architecture", "Feature_Set"])
    return pd.DataFrame(columns=cols)

  mols = [parse_valid_smiles(s) for s in df[actual_smiles_col]]
  valid_indices = [i for i, m in enumerate(mols) if m is not None]
  # Unparseable SMILES rows retain NaN predictions and receive
  # Confidence_Tier="INVALID_SMILES" in the applicability-domain pass so output
  # rows stay aligned 1:1 with `df`. Skipping inference when `valid_indices` is
  # empty also avoids 0-sample ValueErrors in scikit-learn preprocessors and
  # estimators.
  preds = np.full(len(df), np.nan, dtype=np.float64)
  pred_stds: np.ndarray | None = None

  if valid_indices:
    valid_df = df.iloc[valid_indices].reset_index(drop=True)
    if input_mode == "smiles":
      valid_smiles = [str(s) for s in valid_df[actual_smiles_col]]
      x_ext_proc: np.ndarray | None = None
      if required_cols:
        missing_in_df = [c for c in required_cols if c not in valid_df.columns]
        source_frame = valid_df
        if missing_in_df:
          source_frame, _, _, _, _ = compute_molecular_features(
              valid_df,
              smiles_col=actual_smiles_col,
              compute_3d=needs_3d,
              fp_radius=cfg_fp_radius,
              fp_bits=cfg_fp_bits,
              fp_chirality=cfg_fp_chirality,
              fp_counts=cfg_fp_counts,
          )
          for c in required_cols:
            if c not in source_frame.columns:
              source_frame[c] = valid_df[c] if c in valid_df.columns else 0.0
        x_ext_raw = source_frame[required_cols].values.astype(np.float64)
        x_ext_raw = np.where(np.isinf(x_ext_raw), np.nan, x_ext_raw)
        x_ext_proc = (
            prep.transform(x_ext_raw) if prep is not None else x_ext_raw
        )
      valid_preds, valid_stds = predict_with_uncertainty(
          model,
          valid_smiles,
          input_mode="smiles",
          x_extra=x_ext_proc,
          task_type=task_type,
      )
    # Tabular input_mode: compute molecular descriptors and apply preprocessor.
    else:
      print(
          f"Extracting features for {len(valid_df)} candidate molecules"
          f" (compute_3d={needs_3d})..."
      )
      feat_df, _, _, _, _ = compute_molecular_features(
          valid_df,
          smiles_col=actual_smiles_col,
          compute_3d=needs_3d,
          fp_radius=cfg_fp_radius,
          fp_bits=cfg_fp_bits,
          fp_chirality=cfg_fp_chirality,
          fp_counts=cfg_fp_counts,
      )

      # Populate external columns (for example, physics_cols) or missing
      # features.
      for c in required_cols:
        if c not in feat_df.columns:
          feat_df[c] = valid_df[c] if c in valid_df.columns else 0.0

      x_raw_valid = feat_df[required_cols].values.astype(np.float64)
      x_raw_valid = np.where(np.isinf(x_raw_valid), np.nan, x_raw_valid)
      if prep is not None:
        x_proc_valid = prep.transform(
            np.nan_to_num(x_raw_valid, nan=0.0, posinf=0.0, neginf=0.0)
            if getattr(prep, "col_means", None) is None
            else x_raw_valid
        )
      else:
        x_proc_valid = x_raw_valid
      valid_preds, valid_stds = predict_with_uncertainty(
          model,
          x_proc_valid,
          input_mode="tabular",
          task_type=task_type,
      )

    preds[valid_indices] = valid_preds
    if valid_stds is not None:
      pred_stds = np.full(len(df), np.nan, dtype=np.float64)
      pred_stds[valid_indices] = valid_stds

  if emit_std and pred_stds is None:
    pred_stds = np.full(len(df), np.nan, dtype=np.float64)

  if task_type != TaskType.CLASSIFICATION:
    # Physical safeguards (only for p-scale affinity, diffusion limits).
    # Does NOT clamp to empirical training set maximum!
    is_p_scale = bundle.get("is_p_scale")
    if is_p_scale is None:
      t_low = target_name.lower()
      is_p_scale = any(p in t_low for p in _P_SCALE_KEYWORDS)

    for i, m in enumerate(mols):
      if m is None:
        preds[i] = np.nan
      elif is_p_scale:
        # Enforce physical thermodynamic & aqueous diffusion limits [0.0, 15.0].
        preds[i] = float(np.clip(preds[i], _P_SCALE_MIN, _P_SCALE_MAX))

  # Reconstruct pre-packed bitvectors in O(N) C++ deserialization when present,
  # falling back to SMILES parsing for legacy bundles without training_fp_bytes.
  if training_fp_bytes:
    train_bitvectors = [
        DataStructs.ExplicitBitVect(raw) for raw in training_fp_bytes
    ]
  else:
    train_bitvectors = [
        _mol_to_fp(m)
        for m in (parse_valid_smiles(s) for s in training_smiles)
        if m is not None
    ]

  max_sims = [compute_max_tanimoto(m, train_bitvectors) for m in mols]
  in_ad = [
      bool(
          m is not None
          and m.GetNumHeavyAtoms() > 2
          and np.isfinite(s)
          and s >= min_tanimoto
      )
      for m, s in zip(mols, max_sims, strict=True)
  ]
  confidence_tiers = [
      "INVALID_SMILES"
      if m is None
      else ("IN_DOMAIN" if ad else "OUT_OF_DOMAIN")
      for m, ad in zip(mols, in_ad, strict=True)
  ]

  out_df = pd.DataFrame()
  if resolved_id_col is not None:
    out_df[resolved_id_col] = df[resolved_id_col]
  else:
    out_df["Compound_ID"] = [f"CMPD_{i+1:04d}" for i in range(len(df))]

  out_df["SMILES"] = df[actual_smiles_col]
  match task_type:
    case TaskType.CLASSIFICATION:
      neg_lbl, pos_lbl = (
          (class_labels[0], class_labels[1])
          if (class_labels is not None and len(class_labels) == 2)
          else (0, 1)
      )
      out_df[f"Predicted_{target_name}"] = [
          np.nan
          if (m is None or not np.isfinite(p))
          else (pos_lbl if p >= 0.5 else neg_lbl)
          for m, p in zip(mols, preds, strict=True)
      ]
      out_df[f"Predicted_Prob_{target_name}"] = np.round(preds, 4)
    case TaskType.REGRESSION:
      out_df[f"Predicted_{target_name}"] = np.round(preds, 3)
    case _:
      raise ValueError(
          f"Unsupported bundle task_type {task_type!r}; expected"
          f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
      )
  if pred_stds is not None:
    out_df[f"Predicted_{target_name}_Std"] = np.round(pred_stds, 4)
  out_df["Max_Tanimoto_Similarity"] = np.round(max_sims, 3)
  out_df["In_Applicability_Domain"] = in_ad
  out_df["Confidence_Tier"] = confidence_tiers
  if train_range and task_type != TaskType.CLASSIFICATION:
    tr_min, tr_max = float(train_range[0]), float(train_range[1])
    out_df["Extrapolated_Beyond_Train"] = np.isfinite(preds) & (
        (preds < tr_min) | (preds > tr_max)
    )
    out_df["Training_Range"] = f"[{tr_min:.2f}, {tr_max:.2f}]"
  out_df["Model_Architecture"] = model_name
  out_df["Feature_Set"] = fset_name
  return out_df


def main() -> None:
  """CLI entry point for scoring candidate SMILES with a QSAR model bundle."""
  parser = argparse.ArgumentParser(
      description=(
          "Predict potency / activity for candidate molecules using trained"
          " QSAR model bundles."
      )
  )
  parser.add_argument(
      "--model_path",
      "--model-path",
      "--model",
      "--bundle",
      dest="model_path",
      type=str,
      required=True,
      help="Path to serialized .joblib model bundle.",
  )
  parser.add_argument(
      "--input_csv",
      "--input-csv",
      "--input",
      dest="input_csv",
      type=str,
      required=True,
      help="Path to CSV containing candidate molecule SMILES.",
  )
  parser.add_argument(
      "--smiles_col",
      "--smiles-col",
      dest="smiles_col",
      type=str,
      default="SMILES",
      help="Column name for molecule SMILES (default: SMILES).",
  )
  parser.add_argument(
      "--id_col",
      "--id-col",
      dest="id_col",
      type=str,
      default=None,
      help="Column name for compound identifier.",
  )
  parser.add_argument(
      "--output_csv",
      "--output-csv",
      "--output",
      dest="output_csv",
      type=str,
      default="predicted_potency.csv",
      help="Path for saving scored predictions CSV.",
  )
  parser.add_argument(
      "--min_tanimoto",
      "--min-tanimoto",
      dest="min_tanimoto",
      type=float,
      default=0.40,
      help=(
          "Minimum maximum-Tanimoto similarity threshold for Applicability"
          " Domain (default: 0.40)."
      ),
  )
  parser.add_argument(
      "--custom-module",
      "--custom_module",
      dest="custom_module",
      action="append",
      type=str,
      default=None,
      help=(
          "Optional path to custom model Python module(s) if moved since bundle"
          " creation (repeatable)."
      ),
  )
  args = parser.parse_args()

  if not os.path.exists(args.model_path):
    print(
        f"Error: Model bundle not found at: {args.model_path}", file=sys.stderr
    )
    sys.exit(1)

  if not os.path.exists(args.input_csv):
    print(f"Error: Input CSV not found at: {args.input_csv}", file=sys.stderr)
    sys.exit(1)

  print(f"Loading model bundle from: {args.model_path}")
  bundle = load_model_bundle(args.model_path, custom_modules=args.custom_module)

  model = bundle["model"]
  fset_name = bundle.get("feature_set", "2D Descriptors")
  target_name = bundle.get("target", "Target")
  required_cols = bundle.get("feature_cols", [])
  model_name = bundle.get("model_name", type(model).__name__)

  print(
      f"Loaded {model_name} model for target '{target_name}' using feature set"
      f" '{fset_name}'."
  )
  print(f"Number of required model features: {len(required_cols)}")

  df = pd.read_csv(args.input_csv)
  try:
    out_df = score_candidate_dataframe(
        df,
        bundle,
        smiles_col=args.smiles_col,
        id_col=args.id_col,
        min_tanimoto=args.min_tanimoto,
    )
  except ValueError as exc:
    print(f"Error: {exc}", file=sys.stderr)
    sys.exit(1)

  os.makedirs(
      os.path.dirname(os.path.abspath(args.output_csv)) or ".", exist_ok=True
  )
  out_df.to_csv(args.output_csv, index=False)
  print(
      f"\nScored {len(out_df)} compounds. Results saved to: {args.output_csv}"
  )

  print("\n--- Predicted Potency Summary ---")
  print(out_df.to_string(index=False))

  id_col_name = out_df.columns[0]
  tiers = out_df["Confidence_Tier"].tolist()
  invalid_indices = [
      i for i, tier in enumerate(tiers) if tier == "INVALID_SMILES"
  ]
  if invalid_indices:
    print(
        f"\n[!] WARNING: {len(invalid_indices)} compound(s) have invalid or"
        " unparseable SMILES (predictions set to NaN):"
    )
    for idx in invalid_indices:
      cid = out_df.iloc[idx][id_col_name]
      raw_smi = out_df.iloc[idx]["SMILES"]
      print(f"    - {cid}: SMILES = {raw_smi!r}")

  out_of_domain = [i for i, tier in enumerate(tiers) if tier == "OUT_OF_DOMAIN"]
  if out_of_domain:
    print(
        f"\n[!] WARNING: {len(out_of_domain)} compound(s) fall outside the"
        f" Applicability Domain (Max Tanimoto < {args.min_tanimoto:.2f}):"
    )
    for idx in out_of_domain:
      cid = out_df.iloc[idx][id_col_name]
      sim = out_df.iloc[idx]["Max_Tanimoto_Similarity"]
      print(f"    - {cid}: Max Tanimoto = {sim:.3f}")


if __name__ == "__main__":
  main()
