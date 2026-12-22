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

"""Small-N Congeneric Series QSAR & Machine Learning Benchmarking Engine.

Provides automated, adaptive regularized machine learning workflows for
congeneric
lead optimization series (N = 15 to 150):
1. Automated Feature Engineering: 2D physicochemical properties, 3D shape
   descriptors, and Morgan Circular Fingerprints with variance threshold
   filtering.
2. Leakage-Free Preprocessing: Imputation, variance thresholding, and
   standardization are strictly fit inside cross-validation loops or on the
   training split, preventing information leakage from test/validation folds.
3. Adaptive Cross-Validation & Holdout Testing: Evaluates linear regularized
   models (RidgeCV, ElasticNetCV), kernel methods (SVR), and tree ensembles
   (Random Forest, Gradient Boosting) under Leave-One-Out (LOOCV), K-Fold, or
   explicit train/test holdouts (scaffold or random splitting).
4. Transparent Benchmark Summary: Exports un-cherry-picked comparison tables
   across all feature sets and model families, reporting cross-validation and
   test set metrics faithfully.
5. Disciplined Feature Attribution: Extracts standardized regression
   coefficients from validated models and renders publication-ready attribution
   plots.
"""

import argparse
from collections.abc import Callable, Mapping, Sequence
import copy
import dataclasses
import functools
import gzip
import importlib
import importlib.util
import json
import math
import os
import re
import sys
from typing import Any, Dict, Final, List, Optional, Tuple
import warnings

import joblib
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, Lipinski, rdFingerprintGenerator, rdMolDescriptors
from rdkit.Chem.Descriptors3D import (
    Asphericity,
    PMI1,
    PMI2,
    PMI3,
    RadiusOfGyration,
    SpherocityIndex,
)
from scipy.stats import pearsonr, spearmanr, tukey_hsd
from sklearn import base as sklearn_base
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import (
    GradientBoostingRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_selection import VarianceThreshold
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
from sklearn.inspection import permutation_importance
from sklearn.linear_model import ElasticNetCV, RidgeCV
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    precision_recall_curve,
    r2_score,
    roc_curve,
)
from sklearn.model_selection import (
    GridSearchCV,
    GroupKFold,
    KFold,
    LeaveOneOut,
    StratifiedGroupKFold,
    StratifiedKFold,
    train_test_split,
)
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

_ml_scripts = os.path.dirname(os.path.abspath(__file__))
_general_scripts = os.path.normpath(
    os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..",
        "..",
        "rdkit_general",
        "scripts",
    )
)
if _general_scripts not in sys.path:
  sys.path.append(_general_scripts)
if _ml_scripts not in sys.path:
  sys.path.insert(0, _ml_scripts)

from compat import (
    PUBLICATION_PALETTE,
    apply_publication_spines,
    set_safe_plot_style,
)
from custom_model_api import (
    CustomModelSpec,
    FeaturizerModelWrapper,
    PortableCustomEstimator,
    TASK_TYPES,
    _apply_estimator_params,
    _expand_param_grid,
    build_default_classification_models,
    encode_classification_targets,
    fit_model_unified,
    get_classification_param_grids,
    infer_task_type,
    is_gaussian_process_estimator,
    load_custom_model_specs,
    maybe_wrap_portable,
    model_supports_uncertainty,
    parse_classification_target_series,
    predict_with_uncertainty,
    safe_classification_stats,
    tune_smiles_model,
    tune_tabular_classifier_or_custom,
    unwrap_custom_estimator,
)
import plot_archetypes
from regime_config import (
    CV_STRATEGY_CHOICES,
    DEFAULT_AUTO_LOOCV_MAX_SAMPLES as _AUTO_LOOCV_MAX_SAMPLES,
    DEFAULT_EXPLICIT_LOOCV_MAX_SAMPLES as _EXPLICIT_LOOCV_MAX_SAMPLES,
    DEFAULT_LARGE_COHORT_CV_FOLDS as _LARGE_COHORT_CV_FOLDS,
    DEFAULT_LARGE_N_MIN,
    DEFAULT_MAX_3D_SAMPLES,
    DEFAULT_MAX_GP_SAMPLES,
    DEFAULT_MAX_SVR_SAMPLES,
    DEFAULT_MORGAN_FP_BITS,
    DEFAULT_MORGAN_FP_RADIUS,
    DEFAULT_NESTED_MAX_N,
    DEFAULT_SMALL_N_MAX,
    MODE_3D_CHOICES,
    MODEL_CAPACITY_CHOICES,
    REGIME_CHOICES,
    RegimeConfig,
    format_regime_banner,
    resolve_3d_featurization,
    resolve_regime_config,
)
from scaffold_splitter import (
    backfill_temporal_series,
    canonicalize_parent_keys,
    format_temporal_value,
    group_by_scaffold,
    is_calendar_col_name,
    parse_temporal_cutoff,
    parse_temporal_series,
    resolve_temporal_cutoff,
    scaffold_split,
    temporal_split,
)

# Line-buffered stdout for real-time background task logging
if hasattr(sys.stdout, "reconfigure"):
  sys.stdout.reconfigure(line_buffering=True)

matplotlib.use("Agg")

HAS_TABFM = importlib.util.find_spec("tabfm") is not None
tabfm = importlib.import_module("tabfm") if HAS_TABFM else None
TabFMRegressor = getattr(tabfm, "TabFMRegressor", None) if tabfm else None
TabFMClassifier = getattr(tabfm, "TabFMClassifier", None) if tabfm else None

warnings.filterwarnings("ignore", category=ConvergenceWarning)

CENSORED_POLICIES = ("bound", "error", "drop")
_CENSORED_TARGET_RE = re.compile(
    r"^(<=|>=|<|>|≤|≥|~|=)?\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)$"
)


class TaskType:
  """Resolved QSAR task-type constants (dotted for `match`/`case` patterns)."""

  REGRESSION: Final[str] = "regression"
  CLASSIFICATION: Final[str] = "classification"


# ---------------------------------------------------------------------------
# Sensible defaults & inner-loop tuning grids for built-in QSAR regressors
# ---------------------------------------------------------------------------
# These hyperparameters are intuition-based starting heuristics across dataset
# scale regimes (`small`, `medium`, and `large`) rather than theoretically
# universal optima: shallow tree depths and L1/L2 shrinkage curb memorization on
# small cohorts while deeper/histogram ensembles scale to larger datasets, inner
# searches tune over `get_regression_param_grids`, and callers can override
# estimators or parameter grids via `--custom-model`.
_DEFAULT_MODEL_SEED: Final[int] = 42
_DEFAULT_RIDGE_ALPHAS: Final[tuple[float, ...]] = tuple(
    float(x) for x in np.logspace(-3, 3, 25)
)
_DEFAULT_ELASTICNET_L1_RATIOS: Final[tuple[float, ...]] = (
    0.05,
    0.15,
    0.3,
    0.5,
)
_DEFAULT_ELASTICNET_ALPHAS: Final[tuple[float, ...]] = tuple(
    float(x) for x in np.logspace(-3, 0.5, 20)
)
_DEFAULT_ELASTICNET_MAX_CV_FOLDS: Final[int] = 3
_DEFAULT_ELASTICNET_MAX_CV_FOLDS_LARGE: Final[int] = 5
_DEFAULT_ELASTICNET_MAX_ITER: Final[int] = 3000
_DEFAULT_ELASTICNET_TOL: Final[float] = 1e-3
_DEFAULT_SVR_PARAMS: Final[dict[str, Any]] = {
    "C": 5.0,
    "epsilon": 0.1,
}
_DEFAULT_RF_REGRESSOR_PARAMS: Final[dict[str, Any]] = {
    "n_estimators": 100,
    "max_depth": 3,
    "min_samples_split": 4,
    "random_state": _DEFAULT_MODEL_SEED,
}
_MEDIUM_RF_REGRESSOR_PARAMS: Final[dict[str, Any]] = {
    "n_estimators": 200,
    "max_depth": 10,
    "min_samples_leaf": 2,
    "random_state": _DEFAULT_MODEL_SEED,
}
_LARGE_RF_REGRESSOR_PARAMS: Final[dict[str, Any]] = {
    "n_estimators": 300,
    "max_depth": None,
    "min_samples_leaf": 2,
    "random_state": _DEFAULT_MODEL_SEED,
}
_DEFAULT_GB_REGRESSOR_PARAMS: Final[dict[str, Any]] = {
    "n_estimators": 40,
    "max_depth": 2,
    "learning_rate": 0.05,
    "random_state": _DEFAULT_MODEL_SEED,
}
_MEDIUM_GB_REGRESSOR_PARAMS: Final[dict[str, Any]] = {
    "n_estimators": 150,
    "max_depth": 4,
    "learning_rate": 0.05,
    "subsample": 0.8,
    "random_state": _DEFAULT_MODEL_SEED,
}
_MEDIUM_HGB_REGRESSOR_PARAMS: Final[dict[str, Any]] = {
    "max_iter": 200,
    "max_depth": 6,
    "learning_rate": 0.05,
    "l2_regularization": 1.0,
    "early_stopping": "auto",
    "random_state": _DEFAULT_MODEL_SEED,
}
_LARGE_HGB_REGRESSOR_PARAMS: Final[dict[str, Any]] = {
    "max_iter": 300,
    "max_depth": 8,
    "learning_rate": 0.05,
    "l2_regularization": 1.0,
    "early_stopping": True,
    "random_state": _DEFAULT_MODEL_SEED,
}
_DEFAULT_GP_NU: Final[float] = 1.5
_DEFAULT_GP_NOISE_LEVEL: Final[float] = 0.1
_PERM_IMPORTANCE_REPEATS: Final[int] = 5
_PERM_IMPORTANCE_MIN_HOLDOUT: Final[int] = 10
_PERM_IMPORTANCE_MAX_ROWS: Final[int] = 500
SHAPE_3D_DESCRIPTOR_COLS: Final[tuple[str, ...]] = (
    "Radius_of_Gyration",
    "Spherocity_Index",
    "Asphericity",
    "NPR1",
    "NPR2",
)
_AD_FP_GEN: Final[Any] = rdFingerprintGenerator.GetMorganGenerator(
    radius=DEFAULT_MORGAN_FP_RADIUS, fpSize=DEFAULT_MORGAN_FP_BITS
)
_FEATURE_SET_ALIASES: Final[dict[str, str]] = {
    "2d": "2d descriptors",
    "3d": "2d + 3d shape",
    "fp": "morgan circular fp",
}

# Inner-loop hyperparameter grids for estimators that do not tune themselves.
# RidgeCV and ElasticNetCV run their own internal CV over `alphas` on whatever
# data they are fitted with, so wrapping them in another search is redundant;
# TabFM is used zero-shot. Grids stay compact because an over-large grid inside
# an outer fold introduces selection bias on small series (Cawley & Talbot 2010).
INNER_PARAM_GRIDS: Final[dict[str, dict[str, list[Any]]]] = {
    "SVR (RBF)": {
        "estimator__C": [0.5, 1.0, 5.0, 20.0],
        "estimator__gamma": ["scale", 0.01, 0.1],
        "estimator__epsilon": [0.05, 0.1, 0.2],
    },
    "Random Forest": {
        "max_depth": [2, 3, 5],
        "min_samples_split": [2, 4],
    },
    "Gradient Boosting": {
        "max_depth": [1, 2, 3],
        "learning_rate": [0.02, 0.05, 0.1],
    },
}
_MEDIUM_REGRESSION_INNER_PARAM_GRIDS: Final[dict[str, dict[str, list[Any]]]] = {
    "SVR (RBF)": {
        "estimator__C": [0.5, 2.0, 10.0],
        "estimator__gamma": ["scale", 0.01, 0.1],
        "estimator__epsilon": [0.05, 0.1],
    },
    "Random Forest": {
        "max_depth": [6, 10, 16],
        "min_samples_leaf": [1, 2, 4],
    },
    "Gradient Boosting": {
        "max_depth": [3, 4, 5],
        "learning_rate": [0.03, 0.05, 0.1],
    },
    "HistGradientBoosting": {
        "estimator__max_depth": [4, 6, 8],
        "estimator__l2_regularization": [0.1, 1.0, 5.0],
    },
}
_LARGE_REGRESSION_INNER_PARAM_GRIDS: Final[dict[str, dict[str, list[Any]]]] = {
    "SVR (RBF)": {
        "estimator__C": [1.0, 5.0],
        "estimator__gamma": ["scale", 0.01],
    },
    "Random Forest": {
        "max_depth": [12, None],
        "min_samples_leaf": [1, 2, 4],
    },
    "HistGradientBoosting": {
        "estimator__max_depth": [6, 8, 10],
        "estimator__learning_rate": [0.03, 0.05, 0.1],
        "estimator__l2_regularization": [0.1, 1.0, 5.0],
    },
}

_SUMMARY_DISPLAY_COLS: Final[tuple[str, ...]] = (
    "Target",
    "Task_Type",
    "Feature_Set",
    "Model",
    "N_Train",
    "N_Val",
    "N_Test",
    "Train_CV_R2",
    "Train_CV_RMSE",
    "Val_R2",
    "Test_R2",
    "Test_RMSE",
    "Test_Spearman_rho",
    "CV_R2",
    "RMSE",
    "Train_CV_ROC_AUC",
    "Val_ROC_AUC",
    "Test_ROC_AUC",
    "Test_PR_AUC",
    "Test_MCC",
    "CV_ROC_AUC",
    "CV_PR_AUC",
    "Brier_Score",
    "Mean_Pred_Std",
    "Test_Mean_Pred_Std",
    "Tukey_Tier",
)

_SUMMARY_PRED_METRIC_COLS: Final[tuple[str, ...]] = (
    "Train_CV_R2",
    "Train_CV_r",
    "Val_R2",
    "Val_r",
    "Test_R2",
    "Test_Pearson_r",
    "CV_R2",
    "Pearson_r",
    "Train_CV_ROC_AUC",
    "Train_CV_PR_AUC",
    "Val_ROC_AUC",
    "Val_PR_AUC",
    "Test_ROC_AUC",
    "Test_PR_AUC",
    "CV_ROC_AUC",
    "CV_PR_AUC",
    "Brier_Score",
)


def parse_target_series(
    series: pd.Series,
    target_col: str = "target",
    censored_policy: str = "bound",
    warn: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
  """Parses numeric and relational-qualified target values per `censored_policy`.

  Args:
    series: Input pandas Series (or 1D sequence) of target endpoint values.
    target_col: Endpoint column name for diagnostic messages.
    censored_policy: One of `"bound"` (default; converts `<`, `<=`, `≤`, `>`,
      `>=`, `≥` to numeric detection bounds without dropping any non-null rows),
      `"error"` (raises `ValueError` on censored inequalities), or `"drop"`
      (marks censored inequalities as excluded via `keep_mask`).
    warn: If True, prints a summary warning to `sys.stderr` when censored values
      are converted or dropped.

  Returns:
    Tuple `(values, keep_mask)` of length `len(series)`, where `values` is a
    `float64` array (`np.nan` for excluded/null entries) and `keep_mask` is a
    boolean mask of retained rows.

  Raises:
    ValueError: If `censored_policy` is invalid, any value is non-numeric text,
      or a censored inequality is encountered under `censored_policy="error"`.
  """
  if censored_policy not in CENSORED_POLICIES:
    raise ValueError(
        f"Invalid censored_policy {censored_policy!r}; expected one of"
        f" {CENSORED_POLICIES}."
    )

  s = pd.Series(series)
  n = len(s)
  values = np.full(n, np.nan, dtype=np.float64)
  keep_mask = np.zeros(n, dtype=bool)
  n_left = 0
  n_right = 0
  bad_rows: List[Tuple[int, Any]] = []

  for i, raw_val in enumerate(s.tolist()):
    if pd.isna(raw_val):
      continue
    if isinstance(raw_val, (int, float, np.number)) and not isinstance(
        raw_val, bool
    ):
      fval = float(raw_val)
      if not np.isfinite(fval):
        bad_rows.append((i, raw_val))
        continue
      values[i] = fval
      keep_mask[i] = True
      continue

    text = str(raw_val).strip()
    match = _CENSORED_TARGET_RE.match(text)
    if match is None:
      bad_rows.append((i, raw_val))
      continue

    op, num_str = match.groups()
    fval = float(num_str)
    if not np.isfinite(fval):
      bad_rows.append((i, raw_val))
      continue

    is_left = op in ("<", "<=", "≤")
    is_right = op in (">", ">=", "≥")
    if is_left or is_right:
      if censored_policy == "error":
        raise ValueError(
            f"Censored target value {raw_val!r} at row {i} in column"
            f" '{target_col}' is not permitted when --censored-policy=error."
        )
      if is_left:
        n_left += 1
      else:
        n_right += 1
      if censored_policy == "drop":
        continue

    values[i] = fval
    keep_mask[i] = True

  if bad_rows:
    preview = ", ".join(f"row {idx}: {val!r}" for idx, val in bad_rows[:5])
    if len(bad_rows) > 5:
      preview += f", ... (+{len(bad_rows) - 5} more)"
    raise ValueError(
        f"Unparseable non-numeric target value(s) in column '{target_col}':"
        f" {preview}"
    )

  n_censored = n_left + n_right
  if warn and n_censored > 0:
    if censored_policy == "bound":
      print(
          f"WARNING: converted {n_censored} censored value(s) in '{target_col}'"
          f" ({n_left} left-censored, {n_right} right-censored) to numeric"
          " detection bounds (--censored-policy=bound).",
          file=sys.stderr,
      )
    elif censored_policy == "drop":
      print(
          f"WARNING: dropped {n_censored} censored value(s) in '{target_col}'"
          f" ({n_left} left-censored, {n_right} right-censored)"
          " (--censored-policy=drop).",
          file=sys.stderr,
      )

  return values, keep_mask


def safe_stats(
    y_true: np.ndarray, y_pred: np.ndarray
) -> Tuple[float, float, float, float, float]:
  """Computes R2, RMSE, MAE, Pearson r, and Spearman rho with degenerate-input protection."""
  if len(y_true) == 0 or len(y_pred) == 0:
    return 0.0, 0.0, 0.0, 0.0, 0.0
  r2 = float(r2_score(y_true, y_pred)) if len(y_true) >= 2 else 0.0
  rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
  mae = float(mean_absolute_error(y_true, y_pred))

  if len(y_true) < 3 or np.std(y_true) < 1e-9 or np.std(y_pred) < 1e-9:
    pr = 0.0
    sr = 0.0
  else:
    pr_val, _ = pearsonr(y_true, y_pred)
    pr = 0.0 if np.isnan(pr_val) else float(pr_val)
    sr_val, _ = spearmanr(y_true, y_pred)
    sr = 0.0 if np.isnan(sr_val) else float(sr_val)
  return r2, rmse, mae, pr, sr


class LeakageFreePreprocessor:
  """Encapsulates imputation, variance filtering, and standardization fit strictly on train."""

  def __init__(self, variance_threshold: float = 0.01):
    self.variance_threshold = variance_threshold
    self.col_means: Optional[np.ndarray] = None
    self.vt: Optional[VarianceThreshold] = None
    self.scaler: Optional[StandardScaler] = None
    self.kept_indices: Optional[np.ndarray] = None

  def fit_transform(self, X: np.ndarray) -> np.ndarray:
    # 0. Sanitize inf/-inf to nan
    X = np.where(np.isinf(X), np.nan, X)
    # 1. Impute column means computed strictly on this training split
    self.col_means = np.nanmean(X, axis=0)
    self.col_means = np.where(np.isnan(self.col_means), 0.0, self.col_means)
    X_imp = np.where(np.isnan(X), self.col_means, X)

    # 2. Variance Threshold (if P > 20)
    if X_imp.shape[1] > 20:
      self.vt = VarianceThreshold(threshold=self.variance_threshold)
      try:
        X_filt = self.vt.fit_transform(X_imp)
        self.kept_indices = self.vt.get_support(indices=True)
      except ValueError:
        self.vt = None
        X_filt = X_imp
        self.kept_indices = np.arange(X_imp.shape[1])
    else:
      self.vt = None
      X_filt = X_imp
      self.kept_indices = np.arange(X_imp.shape[1])

    # 3. Standardize
    self.scaler = StandardScaler()
    X_scaled = self.scaler.fit_transform(X_filt)
    return X_scaled

  def transform(self, X: np.ndarray) -> np.ndarray:
    if self.col_means is None or self.scaler is None:
      raise RuntimeError("Preprocessor must be fit before calling transform.")
    # 0. Sanitize inf/-inf to nan
    X = np.where(np.isinf(X), np.nan, X)
    # 1. Impute using train column means
    X_imp = np.where(np.isnan(X), self.col_means, X)
    # 2. Filter using train mask
    if self.vt is not None and self.kept_indices is not None:
      X_filt = X_imp[:, self.kept_indices]
    else:
      X_filt = X_imp
    # 3. Standardize using train scaler
    return self.scaler.transform(X_filt)

  def get_feature_names(self, original_names: List[str]) -> List[str]:
    if (
        self.kept_indices is not None
        and self.col_means is not None
        and len(original_names) == len(self.col_means)
    ):
      return [original_names[i] for i in self.kept_indices]
    return original_names


P_SCALE_BOUNDS: Tuple[float, float] = (0.0, 14.0)


def parse_valid_smiles(value: Any) -> Optional[Chem.Mol]:
  """Parses a non-empty SMILES value into an RDKit Mol with at least one atom."""
  if pd.isna(value):
    return None
  text = str(value).strip()
  if not text:
    return None
  mol = Chem.MolFromSmiles(text)
  if mol is None or mol.GetNumAtoms() == 0:
    return None
  return mol


def _pack_ad_fingerprints(smiles_list: Sequence[str]) -> list[bytes]:
  """Serializes 2048-bit Morgan AD fingerprints to compact binary byte blobs."""
  packed: list[bytes] = []
  for raw_smi in smiles_list:
    mol = parse_valid_smiles(raw_smi)
    if mol is not None:
      packed.append(_AD_FP_GEN.GetFingerprint(mol).ToBinary())
  return packed


def apply_applicability_domain_safeguards(
    preds: np.ndarray,
    mols: Optional[List[Optional[Chem.Mol]]] = None,
    smiles_list: Optional[List[str]] = None,
    train_envelope: Tuple[float, float] = P_SCALE_BOUNDS,
    is_p_scale: bool = True,
) -> np.ndarray:
  """Applies p-scale applicability domain bounds when ``is_p_scale`` is True.

  When ``is_p_scale`` is False, returns a ``float64`` copy of ``preds``
  unchanged after input validation (empirical target bounds are enforced by
  ``BoundedRegressor``). When ``is_p_scale`` is True, clips predictions to
  ``train_envelope`` and clamps invalid or sub-molecular structures (< 2 heavy
  atoms) to the inactive baseline (<= 1.5).

  Args:
    preds: Predicted endpoint values to post-process.
    mols: Optional RDKit molecules corresponding 1:1 to ``preds``.
    smiles_list: Optional SMILES strings corresponding 1:1 to ``preds``.
    train_envelope: Physical ``(min, max)`` window applied when ``is_p_scale``
      is True.
    is_p_scale: Whether the target is a negative log molar p-scale affinity.

  Returns:
    Post-processed ``float64`` predictions with the same shape as ``preds``.

  Raises:
    ValueError: If neither ``mols`` nor ``smiles_list`` is provided, or if a
      provided sequence does not match ``len(preds)``.
  """
  out_preds = np.copy(preds).astype(np.float64)
  if mols is None and smiles_list is None:
    raise ValueError(
        "Either 'mols' or 'smiles_list' must be provided to"
        " apply_applicability_domain_safeguards."
    )
  if mols is not None and len(mols) != len(out_preds):
    raise ValueError(
        f"Length of 'mols' ({len(mols)}) must match length of 'preds'"
        f" ({len(out_preds)})."
    )
  if smiles_list is not None and len(smiles_list) != len(out_preds):
    raise ValueError(
        f"Length of 'smiles_list' ({len(smiles_list)}) must match length of"
        f" 'preds' ({len(out_preds)})."
    )
  if not is_p_scale:
    return out_preds

  min_bound, max_bound = train_envelope
  out_preds = np.clip(out_preds, min_bound, max_bound)

  if mols is not None:
    resolved_mols = mols
  else:
    assert smiles_list is not None
    resolved_mols = [parse_valid_smiles(s) for s in smiles_list]

  for i, mol in enumerate(resolved_mols):
    if mol is None or mol.GetNumHeavyAtoms() < 2:
      out_preds[i] = min(out_preds[i], 1.5)

  return out_preds


def embed_molecule_robust(
    mol: Chem.Mol, random_seed: int = 42
) -> Optional[Chem.Mol]:
  """Robust multi-tier 3D embedding that succeeds on any organic molecule or macrocycle."""
  if mol is None:
    return None
  mol_h = Chem.AddHs(mol)

  # Tier 1: ETKDGv3 with random coordinates
  params1 = AllChem.ETKDGv3()
  params1.randomSeed = random_seed
  params1.useRandomCoords = True
  params1.maxIterations = 200
  res = AllChem.EmbedMolecule(mol_h, params1)
  if res >= 0 and mol_h.GetNumConformers() > 0:
    _optimize_mol_safe(mol_h)
    return mol_h

  # Tier 2: Standard Distance Geometry (EmbedParameters) with random coordinates
  params2 = AllChem.EmbedParameters()
  params2.randomSeed = random_seed
  params2.useRandomCoords = True
  params2.ignoreSmoothingFailures = True
  params2.enforceChirality = False
  params2.maxIterations = 200
  res = AllChem.EmbedMolecule(mol_h, params2)
  if res >= 0 and mol_h.GetNumConformers() > 0:
    _optimize_mol_safe(mol_h)
    return mol_h

  # Tier 3: Embed heavy atoms first, then AddHs
  mol_heavy = Chem.Mol(mol)
  params3 = AllChem.ETKDGv3()
  params3.randomSeed = random_seed
  params3.useRandomCoords = True
  params3.maxIterations = 100
  res = AllChem.EmbedMolecule(mol_heavy, params3)
  if res < 0 or mol_heavy.GetNumConformers() == 0:
    params4 = AllChem.EmbedParameters()
    params4.randomSeed = random_seed
    params4.useRandomCoords = True
    params4.ignoreSmoothingFailures = True
    params4.enforceChirality = False
    res = AllChem.EmbedMolecule(mol_heavy, params4)

  if mol_heavy.GetNumConformers() > 0:
    mol_with_h = Chem.AddHs(mol_heavy, addCoords=True)
    _optimize_mol_safe(mol_with_h)
    return mol_with_h

  # Tier 4: Fallback to simple EmbedMolecule with generous bounds
  res = AllChem.EmbedMolecule(
      mol_h,
      maxAttempts=500,
      useRandomCoords=True,
      ignoreSmoothingFailures=True,
      enforceChirality=False,
  )
  if mol_h.GetNumConformers() > 0:
    _optimize_mol_safe(mol_h)
    return mol_h
  return None


def _optimize_mol_safe(mol: Chem.Mol) -> None:
  try:
    if AllChem.MMFFHasAllMoleculeParams(mol):
      AllChem.MMFFOptimizeMolecule(mol, maxIters=300)
    else:
      AllChem.UFFOptimizeMolecule(mol, maxIters=300)
  except Exception:
    pass


# Lowercase column-name priority lists matched case-insensitively.
# Standard featurization prefers pre-standardized SMILES first, whereas leakage
# auditing prefers raw SMILES first so salt/tautomer overlap in raw inputs is
# detected before canonicalization.
_SMILES_COL_CANDIDATES: Final[tuple[str, ...]] = (
    "canonical_smiles",
    "clean_smiles",
    "smiles",
)
_RAW_FIRST_SMILES_COLS: Final[tuple[str, ...]] = (
    "smiles",
    "clean_smiles",
    "canonical_smiles",
)
_ID_COL_CANDIDATES: Final[tuple[str, ...]] = (
    "compound_id",
    "compound_name",
    "id",
    "name",
    "mol_id",
    "molecule_id",
    "chembl_id",
)


def _match_columns_case_insensitive(
    columns: Sequence[str],
    candidates: Sequence[str],
) -> list[str]:
  """Returns present columns matching `candidates` case-insensitively, in priority order."""
  rank = {cand.lower(): i for i, cand in reversed(list(enumerate(candidates)))}
  return sorted(
      (col for col in columns if str(col).lower() in rank),
      key=lambda col: (
          rank[str(col).lower()],
          col != candidates[rank[str(col).lower()]],
      ),
  )


def _resolve_smiles_col(
    df: pd.DataFrame,
    smiles_col: str | None = None,
    *,
    most_populated: bool = False,
    prefer_raw: bool = False,
) -> str | None:
  """Resolves a present SMILES column name from `df`, or returns `None`."""
  defaults = _RAW_FIRST_SMILES_COLS if prefer_raw else _SMILES_COL_CANDIDATES
  candidates = ((smiles_col,) if smiles_col else ()) + defaults
  present = _match_columns_case_insensitive(list(df.columns), candidates)
  if not present:
    return None
  if most_populated:
    return max(present, key=lambda col: int(df[col].notna().sum()))
  return present[0]


def _resolve_row_ids(
    df: pd.DataFrame,
    id_col: str | None = None,
    prefix: str = "CMPD",
) -> list[str]:
  """Resolves per-row compound IDs, falling back to `<prefix>_NNNN` row IDs."""
  candidates = ((id_col,) if id_col else ()) + _ID_COL_CANDIDATES
  present_cols = _match_columns_case_insensitive(list(df.columns), candidates)
  if not present_cols:
    return [f"{prefix}_{i + 1:04d}" for i in range(len(df))]
  col_values = [df[col].tolist() for col in present_cols]
  out: list[str] = []
  for i in range(len(df)):
    resolved = ""
    for values in col_values:
      val = values[i]
      if pd.notna(val):
        text = str(val).strip()
        if text:
          resolved = text
          break
    out.append(resolved or f"{prefix}_{i + 1:04d}")
  return out


def compute_molecular_features(
    df: pd.DataFrame,
    smiles_col: str = "SMILES",
    *,
    compute_3d: bool = False,
    fp_radius: int = DEFAULT_MORGAN_FP_RADIUS,
    fp_bits: int = DEFAULT_MORGAN_FP_BITS,
    supplied_3d_mols: Optional[Mapping[int, Chem.Mol]] = None,
    fp_chirality: bool = False,
    fp_counts: bool = False,
) -> Tuple[pd.DataFrame, List[str], List[str], List[str], str]:
  """Calculates 2D descriptors, optional 3D shape descriptors, and Morgan fingerprints."""
  if isinstance(fp_radius, bool) or fp_radius < 0:
    raise ValueError(f"fp_radius must be a non-negative int; got {fp_radius!r}")
  if isinstance(fp_bits, bool) or fp_bits <= 0:
    raise ValueError(f"fp_bits must be a positive int; got {fp_bits!r}")
  actual_smiles_col = _resolve_smiles_col(df, smiles_col=smiles_col)
  if actual_smiles_col is None:
    raise ValueError(
        "Could not find valid SMILES column"
        f" (checked {[smiles_col, *_SMILES_COL_CANDIDATES]})"
    )

  desc_2d_list = []
  desc_3d_list = []
  fp_list = []

  mfpgen = rdFingerprintGenerator.GetMorganGenerator(
      radius=fp_radius,
      fpSize=fp_bits,
      includeChirality=bool(fp_chirality),
  )

  for idx, smi in enumerate(df[actual_smiles_col]):
    m = parse_valid_smiles(smi)
    if m is None:
      # Fallback zero row
      desc_2d_list.append({
          c: 0.0
          for c in [
              "MW",
              "cLogP",
              "TPSA",
              "HBD",
              "HBA",
              "RotB",
              "Fsp3",
              "Num_Rings",
              "Num_Arom_Rings",
              "Num_Heavy_Atoms",
              "Max_Ring_Size",
          ]
      })
      if compute_3d:
        desc_3d_list.append({
            c: 0.0
            for c in [
                "Radius_of_Gyration",
                "Spherocity_Index",
                "Asphericity",
                "NPR1",
                "NPR2",
            ]
        })
      fp_list.append(np.zeros(fp_bits, dtype=np.float64))
      continue

    # 2D Properties
    ri = m.GetRingInfo()
    ring_sizes = [len(r) for r in ri.AtomRings()]

    d2 = {
        "MW": float(Descriptors.MolWt(m)),
        "cLogP": float(Descriptors.MolLogP(m)),
        "TPSA": float(Descriptors.TPSA(m)),
        "HBD": float(Lipinski.NumHDonors(m)),
        "HBA": float(Lipinski.NumHAcceptors(m)),
        "RotB": float(Lipinski.NumRotatableBonds(m)),
        "Fsp3": float(rdMolDescriptors.CalcFractionCSP3(m)),
        "Num_Rings": float(Lipinski.RingCount(m)),
        "Num_Arom_Rings": float(Lipinski.NumAromaticRings(m)),
        "Num_Heavy_Atoms": float(m.GetNumHeavyAtoms()),
        "Max_Ring_Size": float(max(ring_sizes) if ring_sizes else 0.0),
    }
    desc_2d_list.append(d2)

    # 3D Shape Descriptors. Gated behind --enable-3d for 2D SMILES tables (or
    # supplied 3D SDF coordinates): appending a zero-filled placeholder would
    # leave cols_3d non-empty and cause the benchmark to duplicate every model
    # under a phantom "2D + 3D Shape" feature set built from constant columns.
    if compute_3d:
      d3 = {
          "Radius_of_Gyration": 0.0,
          "Spherocity_Index": 0.0,
          "Asphericity": 0.0,
          "NPR1": 0.0,
          "NPR2": 0.0,
      }
      try:
        m_3d = (
            supplied_3d_mols.get(idx) if supplied_3d_mols is not None else None
        )
        if m_3d is None or m_3d.GetNumConformers() == 0:
          m_3d = embed_molecule_robust(m, random_seed=42)
        if m_3d is not None and m_3d.GetNumConformers() > 0:
          pmi1 = PMI1(m_3d)
          pmi2 = PMI2(m_3d)
          pmi3 = PMI3(m_3d)
          d3 = {
              "Radius_of_Gyration": float(RadiusOfGyration(m_3d)),
              "Spherocity_Index": float(SpherocityIndex(m_3d)),
              "Asphericity": float(Asphericity(m_3d)),
              "NPR1": float(pmi1 / pmi3) if pmi3 > 0 else 0.0,
              "NPR2": float(pmi2 / pmi3) if pmi3 > 0 else 0.0,
          }
      except Exception:
        pass
      desc_3d_list.append(d3)

    # Fingerprints
    if fp_counts:
      fp_arr = mfpgen.GetCountFingerprintAsNumPy(m).astype(np.float64)
    else:
      fp_arr = mfpgen.GetFingerprintAsNumPy(m).astype(np.float64)
    fp_list.append(fp_arr)

  df_2d = pd.DataFrame(desc_2d_list)
  df_3d = pd.DataFrame(desc_3d_list) if desc_3d_list else pd.DataFrame()
  fp_cols = [f"FP_{i}" for i in range(fp_bits)]
  fp_matrix = (
      np.vstack(fp_list)
      if fp_list
      else np.empty((0, fp_bits), dtype=np.float64)
  )
  df_fp = pd.DataFrame(fp_matrix, columns=fp_cols)

  dfs_to_concat = [df.reset_index(drop=True), df_2d]
  if not df_3d.empty:
    dfs_to_concat.append(df_3d)
  dfs_to_concat.append(df_fp)
  feature_df = pd.concat(dfs_to_concat, axis=1)
  feature_df = feature_df.loc[:, ~feature_df.columns.duplicated(keep="last")]

  # Enforce primary keys: canonical_smiles and compound_id
  canonical_list = []
  for smi in df[actual_smiles_col]:
    mol_smi = parse_valid_smiles(smi)
    if mol_smi is not None:
      try:
        canonical_list.append(Chem.MolToSmiles(mol_smi, isomericSmiles=True))
      except Exception:
        canonical_list.append(str(smi))
    else:
      canonical_list.append(str(smi) if pd.notna(smi) else "")
  if "canonical_smiles" not in feature_df.columns:
    feature_df["canonical_smiles"] = canonical_list
  else:
    feature_df["canonical_smiles"] = (
        feature_df["canonical_smiles"]
        .replace("", np.nan)
        .fillna(pd.Series(canonical_list, index=feature_df.index))
    )
  for smi_alias in ["SMILES", "Clean_SMILES", "smiles", actual_smiles_col]:
    if smi_alias and smi_alias in feature_df.columns:
      feature_df[smi_alias] = (
          feature_df[smi_alias]
          .replace("", np.nan)
          .fillna(feature_df["canonical_smiles"])
      )

  if "compound_id" not in feature_df.columns:
    feature_df["compound_id"] = _resolve_row_ids(feature_df, prefix="CMPD")

  cols_2d = list(df_2d.columns)
  cols_3d = list(df_3d.columns) if not df_3d.empty else []

  return feature_df, cols_2d, cols_3d, fp_cols, actual_smiles_col


def _load_input_table(
    path: str,
    smiles_col: str = "SMILES",
) -> Tuple[pd.DataFrame, Dict[int, Chem.Mol]]:
  """Loads a CSV table or 3D/2D SDF (including `.sdf.gz`) into a DataFrame."""
  lower_path = str(path).lower()
  is_gz_sdf = lower_path.endswith((".sdf.gz", ".sd.gz"))
  if not (is_gz_sdf or lower_path.endswith((".sdf", ".sd"))):
    return pd.read_csv(path), {}

  records: List[Dict[str, Any]] = []
  mols_3d_by_row: Dict[int, Chem.Mol] = {}
  n_malformed = 0

  def _consume(supplier: Any) -> None:
    nonlocal n_malformed
    for mol in supplier:
      if mol is None:
        n_malformed += 1
        continue
      props: Dict[str, Any] = dict(mol.GetPropsAsDict())
      mol_name = mol.GetProp("_Name").strip() if mol.HasProp("_Name") else ""
      if mol_name and not _match_columns_case_insensitive(
          list(props.keys()), ("compound_id",)
      ):
        props["Compound_ID"] = mol_name
      mol_no_h = Chem.RemoveHs(mol)
      smi = Chem.MolToSmiles(mol_no_h, isomericSmiles=True)
      if smiles_col not in props:
        props[smiles_col] = smi
      if "SMILES" not in props:
        props["SMILES"] = smi
      records.append(props)
      if mol.GetNumConformers() > 0 and mol.GetConformer().Is3D():
        mols_3d_by_row[len(records) - 1] = mol

  if is_gz_sdf:
    with gzip.open(path, "rb") as gz_handle:
      _consume(Chem.ForwardSDMolSupplier(gz_handle, removeHs=False))
  else:
    _consume(Chem.SDMolSupplier(path, removeHs=False))

  if n_malformed:
    print(
        f"WARNING: skipped {n_malformed} malformed SDF record(s) in '{path}'.",
        file=sys.stderr,
    )
  return pd.DataFrame(records), mols_3d_by_row


def _filter_valid_smiles_rows(
    df: pd.DataFrame,
    smiles_col: str,
    source_path: str,
    mols_3d_by_row: dict[int, Chem.Mol],
    *,
    show_preview: bool = False,
) -> tuple[pd.DataFrame, str, dict[int, Chem.Mol]]:
  """Drops rows with unparseable SMILES and remaps row-indexed 3D conformers."""
  resolved_col = _resolve_smiles_col(df, smiles_col=smiles_col)
  if resolved_col is None:
    raise ValueError(
        f"SMILES column '{smiles_col}' not found in {source_path}. "
        f"Available columns: {list(df.columns)}"
    )
  parse_ok = [parse_valid_smiles(s) is not None for s in df[resolved_col]]
  n_bad = len(parse_ok) - sum(parse_ok)
  if n_bad:
    if show_preview:
      bad_rows = [
          (i, df[resolved_col].iloc[i])
          for i, good in enumerate(parse_ok)
          if not good
      ]
      preview = ", ".join(f"row {i}: {v!r}" for i, v in bad_rows[:5])
      if len(bad_rows) > 5:
        preview += f", ... (+{len(bad_rows) - 5} more)"
      print(
          f"WARNING: dropping {n_bad} row(s) with unparseable SMILES in"
          f" column '{resolved_col}': {preview}",
          file=sys.stderr,
      )
    else:
      print(
          f"WARNING: dropping {n_bad} row(s) with unparseable SMILES in"
          f" '{source_path}' (column '{resolved_col}').",
          file=sys.stderr,
      )
    if mols_3d_by_row:
      remapped_3d: dict[int, Chem.Mol] = {}
      new_pos = 0
      for old_pos, good in enumerate(parse_ok):
        if good:
          if old_pos in mols_3d_by_row:
            remapped_3d[new_pos] = mols_3d_by_row[old_pos]
          new_pos += 1
      mols_3d_by_row = remapped_3d
    df = df[parse_ok].copy().reset_index(drop=True)
    if show_preview:
      print(f"Proceeding with {len(df)} valid molecules.")
  if df.empty:
    raise ValueError(
        f"No parseable SMILES remain in {source_path}; refusing to evaluate an"
        " empty dataset."
    )
  return df, resolved_col, mols_3d_by_row


def audit_split_leakage(
    *,
    train_df: pd.DataFrame,
    eval_df: pd.DataFrame,
    smiles_col: str | None = None,
    id_col: str | None = None,
    target_col: str = "target",
    drop_leaked_eval: bool = False,
    y_eval: np.ndarray | None = None,
    warn: bool = True,
) -> tuple[dict[str, Any], pd.DataFrame, np.ndarray | None]:
  """Audits `eval_df` against `train_df` for stereo-preserving parent overlap."""
  tr_smi_col = _resolve_smiles_col(
      train_df, smiles_col=smiles_col, most_populated=True, prefer_raw=True
  )
  ev_smi_col = _resolve_smiles_col(
      eval_df, smiles_col=smiles_col, most_populated=True, prefer_raw=True
  )
  if (
      tr_smi_col is None
      or ev_smi_col is None
      or train_df.empty
      or eval_df.empty
  ):
    return (
        {
            "leaked_eval_count": 0,
            "leaked_eval_ids": [],
            "leaked_eval_rows": [],
            "dropped_leaked_eval": False,
        },
        eval_df,
        y_eval,
    )

  train_ids = _resolve_row_ids(train_df, id_col=id_col, prefix="TRAIN")
  eval_ids = _resolve_row_ids(eval_df, id_col=id_col, prefix="EVAL")

  train_id_by_exact: dict[str, str] = {}
  train_id_by_desalted: dict[str, str] = {}
  train_id_by_parent: dict[str, str] = {}
  for tr_id, raw_smi in zip(
      train_ids, train_df[tr_smi_col].tolist(), strict=True
  ):
    exact_s, desalt_s, parent_s = canonicalize_parent_keys(
        raw_smi, preserve_stereo=True
    )
    if exact_s and exact_s not in train_id_by_exact:
      train_id_by_exact[exact_s] = tr_id
    if desalt_s and desalt_s not in train_id_by_desalted:
      train_id_by_desalted[desalt_s] = tr_id
    if parent_s and parent_s not in train_id_by_parent:
      train_id_by_parent[parent_s] = tr_id

  leaked_mask = np.zeros(len(eval_df), dtype=bool)
  leaked_rows: list[dict[str, str]] = []
  for idx, (ev_id, raw_smi) in enumerate(
      zip(eval_ids, eval_df[ev_smi_col].tolist(), strict=True)
  ):
    exact_s, desalt_s, parent_s = canonicalize_parent_keys(
        raw_smi, preserve_stereo=True
    )
    if exact_s and exact_s in train_id_by_exact:
      match_kind = "exact"
      matched_train_id = train_id_by_exact[exact_s]
    elif desalt_s and desalt_s in train_id_by_desalted:
      match_kind = "desalted"
      matched_train_id = train_id_by_desalted[desalt_s]
    elif parent_s and parent_s in train_id_by_parent:
      match_kind = "tautomer"
      matched_train_id = train_id_by_parent[parent_s]
    else:
      continue
    leaked_mask[idx] = True
    leaked_rows.append({
        "eval_id": ev_id,
        "train_id": matched_train_id,
        "match_kind": match_kind,
    })

  if warn and leaked_rows:
    preview = ", ".join(
        f"{r['eval_id']}=={r['train_id']} ({r['match_kind']})"
        for r in leaked_rows[:5]
    )
    if len(leaked_rows) > 5:
      preview += f", ... (+{len(leaked_rows) - 5} more)"
    action_msg = (
        "Removing leaked evaluation rows (--drop-leaked-eval)."
        if drop_leaked_eval
        else "Pass --drop-leaked-eval to exclude leaked rows before scoring."
    )
    print(
        f"WARNING: detected {len(leaked_rows)} evaluation compound(s)"
        f" overlapping training parent structures [{preview}]. {action_msg}",
        file=sys.stderr,
    )

  if drop_leaked_eval and leaked_rows:
    eval_df = eval_df.loc[~leaked_mask].copy().reset_index(drop=True)
    if y_eval is not None:
      y_eval = y_eval[~leaked_mask]
    if eval_df.empty:
      raise ValueError(
          f"All {len(leaked_rows)} evaluation rows for endpoint '{target_col}'"
          " overlapped training parent structures and were removed by"
          " --drop-leaked-eval; 0 evaluation rows remain."
      )

  audit = {
      "leaked_eval_count": len(leaked_rows),
      "leaked_eval_ids": [r["eval_id"] for r in leaked_rows],
      "leaked_eval_rows": leaked_rows,
      "dropped_leaked_eval": bool(drop_leaked_eval and leaked_rows),
  }
  return audit, eval_df, y_eval


class BoundedRegressor(BaseEstimator, RegressorMixin):
  """Wraps a regressor to constrain its predictions to biologically plausible bounds based on the target distribution."""

  def __init__(self, estimator: BaseEstimator, is_p_scale: bool = True):
    self.estimator = estimator
    self.is_p_scale = is_p_scale
    self.min_bound, self.max_bound = P_SCALE_BOUNDS

  def fit(self, X, y):
    self.estimator.fit(X, y)
    y_min = float(np.min(y))
    y_max = float(np.max(y))
    std_y = float(np.std(y))
    if self.is_p_scale:
      self.min_bound = max(y_min - 2 * std_y, P_SCALE_BOUNDS[0])
      self.max_bound = min(y_max + 2 * std_y, P_SCALE_BOUNDS[1])
    else:
      self.min_bound = y_min - 2 * std_y
      self.max_bound = y_max + 2 * std_y
    return self

  def predict(self, X):
    preds = self.estimator.predict(X)
    return np.clip(preds, self.min_bound, self.max_bound)

  @property
  def coef_(self):
    return getattr(self.estimator, "coef_", None)


def get_regression_param_grids(
    model_capacity: str = "small",
) -> dict[str, dict[str, list[Any]]]:
  """Returns capacity-appropriate inner parameter grids for regressors."""
  cap = model_capacity.strip().lower()
  if cap == "small":
    return INNER_PARAM_GRIDS
  if cap == "medium":
    return _MEDIUM_REGRESSION_INNER_PARAM_GRIDS
  return _LARGE_REGRESSION_INNER_PARAM_GRIDS


def _inner_cv_splits(n_samples: int, max_splits: int = 5) -> Optional[int]:
  """Returns a workable inner-CV fold count, or None if the fold is too small."""
  if n_samples < 4:
    return None
  return max(2, min(max_splits, n_samples // 2))


def _resolve_n_jobs(n_jobs: Optional[int] = None) -> int:
  """Resolves worker thread count, defaulting to min(4, cpu_count)."""
  cpu_total = max(1, os.cpu_count() or 1)
  if n_jobs is None:
    return min(4, cpu_total)
  if n_jobs == -1:
    return cpu_total
  if n_jobs < 1:
    raise ValueError(f"n_jobs must be >= 1 or -1, got {n_jobs}.")
  return int(n_jobs)


def tune_model(
    model_name: str,
    model: Any,
    x: np.ndarray,
    y: np.ndarray,
    *,
    max_inner_splits: int = 5,
    n_jobs: Optional[int] = None,
    model_capacity: str = "small",
) -> Tuple[Any, Dict[str, Any]]:
  """Fits `model` to (x, y), running an inner grid search when one is defined.

  The search sees only the data passed in, so when this is called on an outer
  training fold no information from the outer test fold can leak into model
  selection.

  Args:
    model_name: Key into regression parameter grids.
    model: Unfitted estimator.
    x: Preprocessed training features for this fold.
    y: Training targets for this fold.
    max_inner_splits: Upper bound on inner K-fold splits.
    n_jobs: Number of parallel worker threads for inner grid search.
    model_capacity: Capacity tier (`'small'`, `'medium'`, or `'large'`).

  Returns:
    Tuple of (fitted estimator, dict describing the chosen hyperparameters).
  """
  resolved_jobs = 1 if model_name == "TabFM" else _resolve_n_jobs(n_jobs)
  grid = get_regression_param_grids(model_capacity).get(model_name)
  n_splits = _inner_cv_splits(len(y), max_inner_splits)
  if not grid or n_splits is None:
    model.fit(x, y)
    return model, {"inner_search": "none", "params": {}}

  grid_model = model
  orig_n_jobs: Any = None
  restore_n_jobs = False
  if (
      resolved_jobs > 1
      and hasattr(model, "get_params")
      and "n_jobs" in model.get_params(deep=False)
  ):
    orig_n_jobs = model.get_params(deep=False)["n_jobs"]
    restore_n_jobs = True
    grid_model = sklearn_base.clone(model)
    grid_model.set_params(n_jobs=1)

  search = GridSearchCV(
      grid_model,
      grid,
      cv=KFold(
          n_splits=n_splits, shuffle=True, random_state=_DEFAULT_MODEL_SEED
      ),
      scoring="neg_mean_squared_error",
      n_jobs=resolved_jobs,
      refit=True,
  )
  with warnings.catch_warnings():
    warnings.simplefilter("ignore", category=ConvergenceWarning)
    if resolved_jobs > 1:
      with joblib.parallel_backend("threading", n_jobs=resolved_jobs):
        search.fit(x, y)
    else:
      search.fit(x, y)
  best_est = search.best_estimator_
  if restore_n_jobs and "n_jobs" not in search.best_params_:
    best_est.set_params(n_jobs=orig_n_jobs)
  return best_est, {
      "inner_search": f"grid ({n_splits}-fold)",
      "params": search.best_params_,
  }


def _select_tabular_params_on_val(
    model: Any,
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    *,
    grid: Optional[Dict[str, Sequence[Any]]] = None,
    task_type: str = TaskType.REGRESSION,
    source_module_path: Optional[str] = None,
) -> Tuple[Any, Dict[str, Any]]:
  """Selects hyperparameters via single-fit validation evaluation (no K-fold)."""
  raw_model = (
      model.estimator if isinstance(model, PortableCustomEstimator) else model
  )
  if not grid or len(y_val) < 2:
    fit_model_unified(
        raw_model, x_train, y_train, input_mode="tabular", task_type=task_type
    )
    return maybe_wrap_portable(raw_model, source_module_path), {
        "inner_search": "none",
        "params": {},
    }

  is_bounded = isinstance(raw_model, BoundedRegressor)
  resolved_grid = {
      (
          f"estimator__{k}"
          if is_bounded and not k.startswith("estimator__")
          else k
      ): list(v)
      for k, v in grid.items()
  }
  combos = _expand_param_grid(resolved_grid)
  if not combos:
    fit_model_unified(
        raw_model, x_train, y_train, input_mode="tabular", task_type=task_type
    )
    return maybe_wrap_portable(raw_model, source_module_path), {
        "inner_search": "none",
        "params": {},
    }

  best_est: Any = None
  best_params: Dict[str, Any] = combos[0]
  best_score = -float("inf")
  for params in combos:
    cand = (
        sklearn_base.clone(raw_model)
        if hasattr(raw_model, "get_params")
        else copy.deepcopy(raw_model)
    )
    _apply_estimator_params(cand, params)
    fit_model_unified(
        cand, x_train, y_train, input_mode="tabular", task_type=task_type
    )
    preds_val, _ = predict_with_uncertainty(
        cand, x_val, input_mode="tabular", task_type=task_type
    )
    match task_type:
      case TaskType.CLASSIFICATION:
        st = safe_classification_stats(y_val, preds_val)
        score = st["roc_auc"] if np.isfinite(st["roc_auc"]) else -st["brier"]
      case TaskType.REGRESSION:
        diff = np.asarray(y_val, dtype=np.float64).reshape(-1) - preds_val
        score = -float(np.mean(diff**2))
      case _:
        raise ValueError(
            f"Unsupported task_type {task_type!r}; expected"
            f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
        )
    if best_est is None or score > best_score:
      best_score = score
      best_params = params
      best_est = cand

  return maybe_wrap_portable(best_est, source_module_path), {
      "inner_search": "val_holdout",
      "params": best_params,
  }


def _select_smiles_params_on_val(
    builder: Any,
    param_grid: Optional[Dict[str, Sequence[Any]]],
    train_smiles: Sequence[str],
    y_train: np.ndarray,
    val_smiles: Sequence[str],
    y_val: np.ndarray,
    *,
    x_extra_train: Optional[np.ndarray] = None,
    x_extra_val: Optional[np.ndarray] = None,
    task_type: str = TaskType.REGRESSION,
    source_module_path: Optional[str] = None,
) -> Tuple[Any, Dict[str, Any]]:
  """Selects SMILES-model hyperparameters via single-fit validation holdout."""
  combos = _expand_param_grid(param_grid) if param_grid else []
  if not combos or len(y_val) < 2:
    est = builder()
    fit_model_unified(
        est,
        train_smiles,
        y_train,
        input_mode="smiles",
        x_extra=x_extra_train,
        task_type=task_type,
    )
    return maybe_wrap_portable(est, source_module_path), {
        "inner_search": "none",
        "params": {},
    }

  best_est: Any = None
  best_params: Dict[str, Any] = combos[0]
  best_score = -float("inf")
  for params in combos:
    cand = builder()
    _apply_estimator_params(cand, params)
    fit_model_unified(
        cand,
        train_smiles,
        y_train,
        input_mode="smiles",
        x_extra=x_extra_train,
        task_type=task_type,
    )
    preds_val, _ = predict_with_uncertainty(
        cand,
        val_smiles,
        input_mode="smiles",
        x_extra=x_extra_val,
        task_type=task_type,
    )
    match task_type:
      case TaskType.CLASSIFICATION:
        st = safe_classification_stats(y_val, preds_val)
        score = st["roc_auc"] if np.isfinite(st["roc_auc"]) else -st["brier"]
      case TaskType.REGRESSION:
        diff = np.asarray(y_val, dtype=np.float64).reshape(-1) - preds_val
        score = -float(np.mean(diff**2))
      case _:
        raise ValueError(
            f"Unsupported task_type {task_type!r}; expected"
            f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
        )
    if best_est is None or score > best_score:
      best_score = score
      best_params = params
      best_est = cand

  return maybe_wrap_portable(best_est, source_module_path), {
      "inner_search": "val_holdout",
      "params": best_params,
  }


def _instantiate_spec_estimator(
    spec: CustomModelSpec,
    *,
    is_p_scale: bool,
    task_type: str,
    n_jobs: int,
    warn_n_jobs: bool = True,
    requested_n_jobs: Optional[int] = None,
) -> Any:
  """Builds a fresh unfitted estimator from `spec`, preserving portability."""
  est = spec.builder()
  inner_est = unwrap_custom_estimator(est)
  n_jobs_target = (
      unwrap_custom_estimator(inner_est.estimator)
      if isinstance(inner_est, FeaturizerModelWrapper)
      else inner_est
  )
  if hasattr(n_jobs_target, "get_params"):
    est_params = n_jobs_target.get_params(deep=False)
    if "n_jobs" in est_params:
      # Scikit-learn estimators default an omitted `n_jobs` parameter to `None`.
      # Forward `n_jobs` only when the spec left `n_jobs=None` so explicit
      # `CustomModelSpec` worker counts are preserved.
      spec_n_jobs = est_params.get("n_jobs")
      if spec_n_jobs is None:
        n_jobs_target.set_params(n_jobs=n_jobs)
      elif warn_n_jobs:
        target_jobs = (
            requested_n_jobs if requested_n_jobs is not None else n_jobs
        )
        resolved_spec_jobs = (
            _resolve_n_jobs(-1) if spec_n_jobs == -1 else spec_n_jobs
        )
        if resolved_spec_jobs != target_jobs:
          print(
              f"Warning: Custom model '{spec.name}' specifies"
              f" n_jobs={spec_n_jobs!r}; ignoring requested"
              f" n_jobs={target_jobs!r}.",
              file=sys.stderr,
          )
  if (
      spec.wrap_bounded
      and task_type == TaskType.REGRESSION
      and spec.input_mode == "tabular"
      and not model_supports_uncertainty(est, task_type=task_type)
  ):
    est = BoundedRegressor(est, is_p_scale=is_p_scale)
  return maybe_wrap_portable(est, spec.source_module_path)


def _filter_selected_models(
    candidates: Dict[str, Any],
    selected_models: Optional[Sequence[str]],
) -> Dict[str, Any]:
  """Filters `candidates` to an explicit case-insensitive name allowlist."""
  if not selected_models:
    return candidates
  wanted = {m.strip().lower() for m in selected_models if m and m.strip()}
  if not wanted:
    return candidates
  return {k: v for k, v in candidates.items() if k.lower() in wanted}


def build_candidate_models(
    *,
    n_train: int,
    include_tabfm: bool = False,
    tabfm_base_model: Any = None,
    tabfm_estimators: int = 4,
    is_p_scale: bool = True,
    n_jobs: int = 1,
    task_type: str = TaskType.REGRESSION,
    include_default_models: bool = True,
    custom_models: Optional[Sequence[CustomModelSpec]] = None,
    feature_set_name: Optional[str] = None,
    selected_models: Optional[Sequence[str]] = None,
    warn_n_jobs: bool = True,
    model_capacity: str = "small",
    include_gp: bool = False,
    max_gp_samples: int = DEFAULT_MAX_GP_SAMPLES,
    max_svr_samples: int = DEFAULT_MAX_SVR_SAMPLES,
    warn_skipped: bool = False,
) -> Dict[str, Any]:
  """Constructs the scale-aware tabular candidate model zoo.

  This is the single definition of the architectures. Both the benchmark loop
  and the max-data retraining step build from it, so a production bundle can
  never be a different architecture from the one that won the benchmark.

  Args:
    n_train: number of training rows, used to size inner CV and O(N^3) guards.
    include_tabfm: whether to add the TabFM zero-shot foundation model.
    tabfm_base_model: preloaded TabFM base model (required if include_tabfm).
    tabfm_estimators: number of TabFM permutation passes.
    is_p_scale: whether the endpoint is a p-scale affinity bounded to [0, 14].
    n_jobs: worker count for standalone parallelizable estimators.
    task_type: `'regression'` or `'classification'`.
    include_default_models: whether to include the built-in sklearn baseline
      models alongside `custom_models`.
    custom_models: optional sequence of `CustomModelSpec` wrappers.
    feature_set_name: optional tabular feature-set label used to filter specs
      that declare `CustomModelSpec.feature_sets`.
    selected_models: optional allowlist of model names to retain.
    warn_n_jobs: whether to emit a `stderr` warning when a `CustomModelSpec`
      explicitly pins `n_jobs` to a value different from `n_jobs`.
    model_capacity: capacity tier (`'small'`, `'medium'`, or `'large'`).
    include_gp: whether to include exact Matern Gaussian Process baseline up to
      `max_gp_samples` (`10,000` by default; `> 3,000` is permitted).
    max_gp_samples: upper training-size guard for exact Gaussian Processes.
    max_svr_samples: upper training-size guard for exact RBF `SVR` / `SVC`.
    warn_skipped: emit `stderr` notices when `max_gp_samples` /
      `max_svr_samples` guards skip a candidate.

  Returns:
    Mapping of algorithm name to an unfitted estimator.
  """
  if task_type not in (TaskType.REGRESSION, TaskType.CLASSIFICATION):
    raise ValueError(
        f"Unsupported task_type {task_type!r}; expected"
        f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
    )
  rf_jobs = _resolve_n_jobs(n_jobs)
  cap = model_capacity.strip().lower()
  effective_include_gp = bool(include_gp) or bool(
      selected_models
      and any(m and m.strip().lower() == "gp (matern)" for m in selected_models)
  )
  candidates: Dict[str, Any] = {}
  if include_default_models:
    match task_type:
      case TaskType.CLASSIFICATION:
        candidates.update(
            build_default_classification_models(
                n_train=n_train,
                n_jobs=rf_jobs,
                model_capacity=cap,
                include_gp=effective_include_gp,
                max_gp_samples=max_gp_samples,
                max_svr_samples=max_svr_samples,
                warn_skipped=warn_skipped,
            )
        )
        if (
            include_tabfm
            and HAS_TABFM
            and TabFMClassifier is not None
            and tabfm_base_model is not None
        ):
          candidates["TabFM"] = TabFMClassifier(
              model=tabfm_base_model,
              n_estimators=tabfm_estimators,
              random_state=_DEFAULT_MODEL_SEED,
              verbose=False,
          )
      case TaskType.REGRESSION:
        enet_cv_cap = (
            _DEFAULT_ELASTICNET_MAX_CV_FOLDS
            if cap == "small"
            else _DEFAULT_ELASTICNET_MAX_CV_FOLDS_LARGE
        )
        candidates["RidgeCV"] = BoundedRegressor(
            RidgeCV(
                alphas=np.asarray(_DEFAULT_RIDGE_ALPHAS, dtype=np.float64),
                scoring="neg_mean_squared_error",
            ),
            is_p_scale=is_p_scale,
        )
        candidates["ElasticNetCV"] = BoundedRegressor(
            ElasticNetCV(
                l1_ratio=list(_DEFAULT_ELASTICNET_L1_RATIOS),
                alphas=np.asarray(_DEFAULT_ELASTICNET_ALPHAS, dtype=np.float64),
                cv=min(enet_cv_cap, n_train - 1) if n_train > 3 else 2,
                random_state=_DEFAULT_MODEL_SEED,
                max_iter=_DEFAULT_ELASTICNET_MAX_ITER,
                tol=_DEFAULT_ELASTICNET_TOL,
            ),
            is_p_scale=is_p_scale,
        )
        if n_train <= max_svr_samples:
          candidates["SVR (RBF)"] = BoundedRegressor(
              SVR(**_DEFAULT_SVR_PARAMS), is_p_scale=is_p_scale
          )
        elif warn_skipped:
          print(
              f"Notice: skipping 'SVR (RBF)' because N_train={n_train:,}"
              f" exceeds max_svr_samples={max_svr_samples:,} (pass"
              " --max-svr-samples to override).",
              file=sys.stderr,
          )

        if cap == "small":
          candidates["Random Forest"] = RandomForestRegressor(
              **_DEFAULT_RF_REGRESSOR_PARAMS,
              n_jobs=rf_jobs,
          )
          candidates["Gradient Boosting"] = GradientBoostingRegressor(
              **_DEFAULT_GB_REGRESSOR_PARAMS
          )
        elif cap == "medium":
          candidates["Random Forest"] = RandomForestRegressor(
              **_MEDIUM_RF_REGRESSOR_PARAMS,
              n_jobs=rf_jobs,
          )
          candidates["Gradient Boosting"] = GradientBoostingRegressor(
              **_MEDIUM_GB_REGRESSOR_PARAMS
          )
          candidates["HistGradientBoosting"] = BoundedRegressor(
              HistGradientBoostingRegressor(**_MEDIUM_HGB_REGRESSOR_PARAMS),
              is_p_scale=is_p_scale,
          )
        else:
          candidates["Random Forest"] = RandomForestRegressor(
              **_LARGE_RF_REGRESSOR_PARAMS,
              n_jobs=rf_jobs,
          )
          candidates["HistGradientBoosting"] = BoundedRegressor(
              HistGradientBoostingRegressor(**_LARGE_HGB_REGRESSOR_PARAMS),
              is_p_scale=is_p_scale,
          )

        if effective_include_gp:
          if n_train <= max_gp_samples:
            candidates["GP (Matern)"] = GaussianProcessRegressor(
                kernel=ConstantKernel(1.0) * Matern(nu=_DEFAULT_GP_NU)
                + WhiteKernel(noise_level=_DEFAULT_GP_NOISE_LEVEL),
                normalize_y=True,
                random_state=_DEFAULT_MODEL_SEED,
            )
          elif warn_skipped:
            print(
                f"Notice: skipping 'GP (Matern)' because N_train={n_train:,}"
                f" exceeds max_gp_samples={max_gp_samples:,} (O(N^3) Cholesky"
                " guard; pass --max-gp-samples to override).",
                file=sys.stderr,
            )

        if include_tabfm and HAS_TABFM and tabfm_base_model is not None:
          candidates["TabFM"] = TabFMRegressor(
              model=tabfm_base_model,
              n_estimators=tabfm_estimators,
              random_state=_DEFAULT_MODEL_SEED,
              verbose=False,
          )
      case _:
        raise ValueError(
            f"Unsupported task_type {task_type!r}; expected"
            f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
        )

  for spec in custom_models or ():
    if (
        spec.input_mode == "tabular"
        and spec.matches_task(task_type)
        and spec.matches_feature_set(feature_set_name)
    ):
      est = _instantiate_spec_estimator(
          spec,
          is_p_scale=is_p_scale,
          task_type=task_type,
          n_jobs=rf_jobs,
          warn_n_jobs=warn_n_jobs,
      )
      if n_train > max_gp_samples and is_gaussian_process_estimator(est):
        if warn_skipped:
          print(
              f"Notice: skipping custom GP model '{spec.name}' because"
              f" N_train={n_train:,} exceeds max_gp_samples={max_gp_samples:,}"
              " (pass --max-gp-samples to override).",
              file=sys.stderr,
          )
        continue
      candidates[spec.name] = est

  return _filter_selected_models(candidates, selected_models)


def build_feature_sets(
    cols_2d: List[str],
    cols_3d: List[str],
    cols_fp: List[str],
    available_cols: List[str],
    *,
    extra_cols_spec: str | List[str] | None = None,
    extra_name: str | List[str] | None = None,
    selected_feature_sets: Optional[Sequence[str]] = None,
) -> Dict[str, List[str]]:
  """Constructs benchmark feature sets from built-in and optional custom column blocks."""
  feature_sets: Dict[str, List[str]] = {
      "2D Descriptors": cols_2d,
      "Morgan Circular FP": cols_fp,
  }
  if cols_3d:
    feature_sets["2D + 3D Shape"] = cols_2d + cols_3d

  if extra_cols_spec:
    raw_specs: List[str] = (
        [extra_cols_spec]
        if isinstance(extra_cols_spec, str)
        else list(extra_cols_spec)
    )
    expanded_specs: List[str] = []
    for item in raw_specs:
      for part in str(item).split(";"):
        if part.strip():
          expanded_specs.append(part.strip())

    raw_names: List[str] = []
    if isinstance(extra_name, str) and extra_name.strip():
      raw_names = [n.strip() for n in extra_name.split(";") if n.strip()]
    elif isinstance(extra_name, list):
      for item in extra_name:
        raw_names.extend(n.strip() for n in str(item).split(";") if n.strip())

    base_prefix = "2D/3D" if cols_3d else "2D"
    base_cols = cols_2d + cols_3d if cols_3d else list(cols_2d)
    named_groups: List[Tuple[str, List[str]]] = []

    for idx, spec in enumerate(expanded_specs):
      label = ""
      col_part = spec
      if ":" in spec:
        prefix, rest = spec.split(":", 1)
        if prefix.strip() and "," not in prefix:
          label = prefix.strip()
          col_part = rest.strip()
      if not label and idx < len(raw_names):
        label = raw_names[idx]
      if not label:
        raise ValueError(
            "Custom feature groups must provide an explicit category name"
            " using '--extra_cols \"<Category Name>:col1,col2\"' (repeatable"
            " for multiple categories) or '--extra_name'. Got unnamed spec:"
            f" {spec!r}"
        )
      e_cols = [
          c.strip() for c in col_part.split(",") if c.strip() in available_cols
      ]
      if e_cols:
        named_groups.append((label, e_cols))

    for label, e_cols in named_groups:
      has_suffix = any(
          w in label.lower()
          for w in ("feature", "descriptor", "indicator", "score", "term")
      )
      standalone_label = label if has_suffix else f"{label} Features"
      feature_sets[standalone_label] = e_cols
      feature_sets[f"Hybrid ({base_prefix} + {label})"] = base_cols + e_cols
      if len(named_groups) == 1:
        feature_sets[f"Full Hybrid ({base_prefix} + {label} + FP)"] = (
            base_cols + e_cols + cols_fp
        )

    if len(named_groups) > 1:
      combined_label = " + ".join(lbl for lbl, _ in named_groups)
      combined_cols: List[str] = []
      for _, cols in named_groups:
        for col in cols:
          if col not in combined_cols:
            combined_cols.append(col)
      feature_sets[f"Combined ({combined_label})"] = combined_cols
      feature_sets[f"Hybrid ({base_prefix} + {combined_label})"] = (
          base_cols + combined_cols
      )
      feature_sets[f"Full Hybrid ({base_prefix} + {combined_label} + FP)"] = (
          base_cols + combined_cols + cols_fp
      )

  if selected_feature_sets:
    wanted_norm = {
        _FEATURE_SET_ALIASES.get(tok.strip().lower(), tok.strip().lower())
        for tok in selected_feature_sets
        if tok and tok.strip()
    }
    filtered = {
        name: cols
        for name, cols in feature_sets.items()
        if name.lower() in wanted_norm
        or any(w in name.lower() for w in wanted_norm)
    }
    if not filtered:
      raise ValueError(
          f"--feature-sets {list(selected_feature_sets)!r} did not match any"
          f" available feature set: {list(feature_sets.keys())}"
      )
    return filtered

  return feature_sets


def _eval_tabular_cv_fold(
    tr_idx: np.ndarray,
    val_idx: np.ndarray,
    *,
    x_raw: np.ndarray,
    y_train: np.ndarray,
    get_models: Callable[..., dict[str, Any]],
    model_key: str,
    apply_prep: bool,
    resolved_task: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
  """Fits and scores a single tabular CV fold without cross-fold leakage."""
  if apply_prep:
    prep_fold = LeakageFreePreprocessor(variance_threshold=0.01)
    x_tr_s = prep_fold.fit_transform(x_raw[tr_idx])
    x_val_s = prep_fold.transform(x_raw[val_idx])
  else:
    x_tr_s = np.where(np.isinf(x_raw[tr_idx]), np.nan, x_raw[tr_idx])
    x_val_s = np.where(np.isinf(x_raw[val_idx]), np.nan, x_raw[val_idx])
  fold_model = get_models(n_jobs=1)[model_key]
  fit_model_unified(
      fold_model,
      x_tr_s,
      y_train[tr_idx],
      input_mode="tabular",
      task_type=resolved_task,
  )
  pred_f, std_f = predict_with_uncertainty(
      fold_model,
      x_val_s,
      input_mode="tabular",
      task_type=resolved_task,
  )
  return val_idx, pred_f, std_f


def _eval_smiles_cv_fold(
    tr_idx: np.ndarray,
    val_idx: np.ndarray,
    *,
    train_smiles: Sequence[str],
    y_train: np.ndarray,
    spec_obj: CustomModelSpec,
    ext_tr_all: np.ndarray | None,
    apply_prep: bool,
    is_p_scale: bool,
    resolved_task: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
  """Fits and scores a single SMILES-native CV fold without cross-fold leakage."""
  smi_tr = [train_smiles[int(i)] for i in tr_idx]
  smi_val = [train_smiles[int(i)] for i in val_idx]
  ext_tr = ext_val = None
  if ext_tr_all is not None:
    if apply_prep:
      prep_f = LeakageFreePreprocessor(variance_threshold=0.01)
      ext_tr = prep_f.fit_transform(ext_tr_all[tr_idx])
      ext_val = prep_f.transform(ext_tr_all[val_idx])
    else:
      ext_tr = np.where(
          np.isinf(ext_tr_all[tr_idx]), np.nan, ext_tr_all[tr_idx]
      )
      ext_val = np.where(
          np.isinf(ext_tr_all[val_idx]), np.nan, ext_tr_all[val_idx]
      )
  fold_est = _instantiate_spec_estimator(
      spec_obj,
      is_p_scale=is_p_scale,
      task_type=resolved_task,
      n_jobs=1,
      warn_n_jobs=False,
  )
  fit_model_unified(
      fold_est,
      smi_tr,
      y_train[tr_idx],
      input_mode="smiles",
      x_extra=ext_tr,
      task_type=resolved_task,
  )
  pred_f, std_f = predict_with_uncertainty(
      fold_est,
      smi_val,
      input_mode="smiles",
      x_extra=ext_val,
      task_type=resolved_task,
  )
  return val_idx, pred_f, std_f


def _run_tabular_nested_cv(
    *,
    outer_splits: Sequence[tuple[np.ndarray, np.ndarray]],
    x_train_raw: np.ndarray,
    y_train: np.ndarray,
    get_models: Callable[..., dict[str, Any]],
    model_name: str,
    spec: CustomModelSpec | None,
    use_prep: bool,
    resolved_task: str,
    fold_jobs: int,
    train_smiles: Sequence[str] | None,
    is_p_scale: bool,
    model_capacity: str = "small",
) -> tuple[np.ndarray, np.ndarray | None, list[dict[str, Any]]]:
  """Evaluates out-of-fold generalization across outer nested-CV splits."""
  n_train = len(y_train)
  y_nested_test_preds = np.zeros(n_train, dtype=np.float64)
  y_nested_stds_buf = np.full(n_train, np.nan, dtype=np.float64)
  saw_te_std = False
  nested_fold_params: List[Dict[str, Any]] = []
  for out_tr_idx, out_te_idx in outer_splits:
    x_out_tr, y_out_tr = x_train_raw[out_tr_idx], y_train[out_tr_idx]
    x_out_te = x_train_raw[out_te_idx]
    if use_prep:
      prep_out = LeakageFreePreprocessor(variance_threshold=0.01)
      x_out_tr_s = prep_out.fit_transform(x_out_tr)
      x_out_te_s = prep_out.transform(x_out_te)
    else:
      x_out_tr_s = np.where(np.isinf(x_out_tr), np.nan, x_out_tr)
      x_out_te_s = np.where(np.isinf(x_out_te), np.nan, x_out_te)

    cand_outer = get_models(n_jobs=1)[model_name]
    if resolved_task == TaskType.REGRESSION and spec is None:
      fold_m, fold_choice = tune_model(
          model_name,
          cand_outer,
          x_out_tr_s,
          y_out_tr,
          n_jobs=fold_jobs,
          model_capacity=model_capacity,
      )
    else:
      # Tune built-in binary classifiers (`spec is None`) and custom tabular
      # estimators (`spec is not None`) across regression and classification.
      grid_to_use = (
          spec.param_grid
          if spec is not None
          else get_classification_param_grids(model_capacity).get(model_name)
      )
      fold_m, fold_choice = tune_tabular_classifier_or_custom(
          cand_outer,
          grid_to_use,
          x_out_tr_s,
          y_out_tr,
          task_type=resolved_task,
          n_jobs=fold_jobs,
          source_module_path=(
              spec.source_module_path if spec is not None else None
          ),
      )
    nested_fold_params.append(fold_choice)
    pred_out, std_out = predict_with_uncertainty(
        fold_m,
        x_out_te_s,
        input_mode="tabular",
        task_type=resolved_task,
    )
    y_nested_test_preds[out_te_idx] = pred_out
    if std_out is not None:
      y_nested_stds_buf[out_te_idx] = std_out
      saw_te_std = True

  if resolved_task == TaskType.REGRESSION and train_smiles is not None:
    y_nested_test_preds = apply_applicability_domain_safeguards(
        y_nested_test_preds,
        smiles_list=list(train_smiles),
        is_p_scale=is_p_scale,
    )
  return (
      y_nested_test_preds,
      (y_nested_stds_buf if saw_te_std else None),
      nested_fold_params,
  )


def _run_smiles_nested_cv(
    *,
    outer_splits: Sequence[tuple[np.ndarray, np.ndarray]],
    train_smiles: Sequence[str],
    y_train: np.ndarray,
    smi_spec: CustomModelSpec,
    x_extra_train: np.ndarray | None,
    use_smi_prep: bool,
    resolved_task: str,
    is_p_scale: bool,
    smi_fold_jobs: int = 1,
) -> tuple[np.ndarray, np.ndarray | None, list[dict[str, Any]]]:
  """Evaluates SMILES-model generalization across outer nested-CV splits."""
  n_train = len(y_train)
  y_smi_nested = np.zeros(n_train, dtype=np.float64)
  y_smi_stds_buf = np.full(n_train, np.nan, dtype=np.float64)
  saw_smi_te_std = False
  smi_nested_params: List[Dict[str, Any]] = []
  smi_builder = functools.partial(
      _instantiate_spec_estimator,
      smi_spec,
      is_p_scale=is_p_scale,
      task_type=resolved_task,
      n_jobs=smi_fold_jobs,
      warn_n_jobs=False,
  )
  for out_tr_idx, out_te_idx in outer_splits:
    smi_out_tr = [train_smiles[int(i)] for i in out_tr_idx]
    smi_out_te = [train_smiles[int(i)] for i in out_te_idx]
    ext_out_tr = ext_out_te = None
    if x_extra_train is not None:
      if use_smi_prep:
        prep_o = LeakageFreePreprocessor(variance_threshold=0.01)
        ext_out_tr = prep_o.fit_transform(x_extra_train[out_tr_idx])
        ext_out_te = prep_o.transform(x_extra_train[out_te_idx])
      else:
        ext_out_tr = np.where(
            np.isinf(x_extra_train[out_tr_idx]),
            np.nan,
            x_extra_train[out_tr_idx],
        )
        ext_out_te = np.where(
            np.isinf(x_extra_train[out_te_idx]),
            np.nan,
            x_extra_train[out_te_idx],
        )
    fold_smi_m, fold_smi_choice = tune_smiles_model(
        smi_builder,
        smi_spec.param_grid,
        smi_out_tr,
        y_train[out_tr_idx],
        x_extra=ext_out_tr,
        task_type=resolved_task,
        source_module_path=smi_spec.source_module_path,
    )
    smi_nested_params.append(fold_smi_choice)
    p_out, s_out = predict_with_uncertainty(
        fold_smi_m,
        smi_out_te,
        input_mode="smiles",
        x_extra=ext_out_te,
        task_type=resolved_task,
    )
    y_smi_nested[out_te_idx] = p_out
    if s_out is not None:
      y_smi_stds_buf[out_te_idx] = s_out
      saw_smi_te_std = True

  if resolved_task == TaskType.REGRESSION:
    y_smi_nested = apply_applicability_domain_safeguards(
        y_smi_nested, smiles_list=list(train_smiles), is_p_scale=is_p_scale
    )
  return (
      y_smi_nested,
      (y_smi_stds_buf if saw_smi_te_std else None),
      smi_nested_params,
  )


def _try_scaffold_kfold_splits(
    dummy_idx: np.ndarray,
    y_train: np.ndarray,
    *,
    resolved_task: str,
    k_req: int,
    train_smiles: Sequence[str],
) -> Optional[List[Tuple[np.ndarray, np.ndarray]]]:
  """Builds scaffold-grouped K-fold splits when enough distinct scaffolds exist."""
  scaf_groups = group_by_scaffold(list(train_smiles))
  if len(scaf_groups) < k_req:
    return None
  group_ids = np.empty(len(dummy_idx), dtype=np.int64)
  for gid, (_, idxs) in enumerate(
      sorted(scaf_groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))
  ):
    for r_idx in idxs:
      group_ids[r_idx] = gid

  if resolved_task == TaskType.CLASSIFICATION:
    y_int = np.asarray(y_train, dtype=np.int64)
    _, cls_counts = np.unique(y_int, return_counts=True)
    min_cls = int(np.min(cls_counts)) if len(cls_counts) >= 2 else 0
    k_cls = min(k_req, min_cls)
    if k_cls < 2:
      return None
    sgkf = StratifiedGroupKFold(
        n_splits=k_cls, shuffle=True, random_state=_DEFAULT_MODEL_SEED
    )
    cand_splits = list(sgkf.split(dummy_idx, y_int, group_ids))
    if all(
        len(tr) >= 2 and len(va) > 0 and len(np.unique(y_int[tr])) >= 2
        for tr, va in cand_splits
    ):
      return cand_splits
    return None

  gkf = GroupKFold(n_splits=k_req)
  cand_splits = list(gkf.split(dummy_idx, y_train, group_ids))
  if all(len(tr) >= 2 and len(va) > 0 for tr, va in cand_splits):
    return cand_splits
  return None


def _build_inner_cv_splits(
    n_train: int,
    y_train: np.ndarray,
    *,
    resolved_task: str,
    cv_mode: str,
    n_splits: int,
    train_smiles: Optional[Sequence[str]] = None,
) -> List[Tuple[np.ndarray, np.ndarray]]:
  """Constructs leakage-free inner CV splits (`loo`, `kfold`, `scaffold_kfold`)."""
  if resolved_task not in (TaskType.REGRESSION, TaskType.CLASSIFICATION):
    raise ValueError(
        f"Unsupported resolved_task {resolved_task!r}; expected"
        f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
    )

  dummy_idx = np.zeros(n_train, dtype=np.float64)
  k_req = max(2, min(int(n_splits), n_train))

  if cv_mode == "scaffold_kfold":
    if train_smiles is not None:
      scaffold_splits = _try_scaffold_kfold_splits(
          dummy_idx,
          y_train,
          resolved_task=resolved_task,
          k_req=k_req,
          train_smiles=train_smiles,
      )
      if scaffold_splits is not None:
        return scaffold_splits
    cv_mode = "kfold"

  if cv_mode == "kfold":
    use_loo, k_target = False, k_req
  elif cv_mode == "loo":
    use_loo = n_train <= _EXPLICIT_LOOCV_MAX_SAMPLES
    k_target = min(_LARGE_COHORT_CV_FOLDS, n_train)
  else:
    use_loo = n_train <= _AUTO_LOOCV_MAX_SAMPLES
    k_target = min(_LARGE_COHORT_CV_FOLDS, n_train)

  if resolved_task == TaskType.CLASSIFICATION:
    y_int = np.asarray(y_train, dtype=np.int64)
    _, cls_counts = np.unique(y_int, return_counts=True)
    min_cls = int(np.min(cls_counts)) if len(cls_counts) >= 2 else 0
    if (cv_mode == "loo" and use_loo) or min_cls < 2:
      return list(LeaveOneOut().split(dummy_idx))
    fallback_k = min(
        k_target if (cv_mode != "auto" or not use_loo) else k_req, min_cls
    )
    if cv_mode == "loo" and not use_loo:
      print(
          "Warning: cv_strategy_name='loo' requested with"
          f" N_train={n_train} (> {_EXPLICIT_LOOCV_MAX_SAMPLES}); falling"
          f" back to {fallback_k}-fold stratified cross-validation.",
          file=sys.stderr,
      )
    return list(
        StratifiedKFold(
            n_splits=fallback_k,
            shuffle=True,
            random_state=_DEFAULT_MODEL_SEED,
        ).split(dummy_idx, y_int)
    )

  if use_loo:
    return list(LeaveOneOut().split(dummy_idx))
  if cv_mode == "loo":
    print(
        f"Warning: cv_strategy_name='loo' requested with N_train={n_train}"
        f" (> {_EXPLICIT_LOOCV_MAX_SAMPLES}); falling back to"
        f" {k_target}-fold cross-validation.",
        file=sys.stderr,
    )
  return list(
      KFold(
          n_splits=k_target, shuffle=True, random_state=_DEFAULT_MODEL_SEED
      ).split(dummy_idx)
  )


@dataclasses.dataclass(frozen=True, kw_only=True)
class _BenchmarkRecordContext:
  """Shared dataset and split metadata for recording benchmark candidate rows."""

  target_col: str
  resolved_task: str
  is_nested: bool
  nested_outer_k: int | None
  has_val: bool
  has_test: bool
  use_val_only: bool
  n_train: int
  y_train: np.ndarray
  y_test: np.ndarray | None
  train_df: pd.DataFrame
  val_df: pd.DataFrame | None
  test_df: pd.DataFrame | None
  class_labels: Sequence[Any] | None
  actual_smiles_col: str | None
  train_smiles: Sequence[str] | None
  model_capacity: str
  tune_hyperparameters: bool
  include_gp: bool
  max_gp_samples: int
  max_svr_samples: int
  checked_resolved_jobs: int | None = None
  featurizer_config: dict[str, Any] | None = None

  def to_model_entry_fields(self) -> Dict[str, Any]:
    """Returns a shallow dict of shared context fields for `trained_models`."""
    return {
        "checked_resolved_jobs": self.checked_resolved_jobs,
        "smiles_col": self.actual_smiles_col,
        "training_smiles": list(self.train_smiles) if self.train_smiles else [],
        "model_capacity": self.model_capacity,
        "tune_hyperparameters": self.tune_hyperparameters,
        "include_gp": self.include_gp,
        "max_gp_samples": self.max_gp_samples,
        "max_svr_samples": self.max_svr_samples,
        "featurizer_config": self.featurizer_config,
        "y_train_actual": self.y_train,
        "has_val": self.has_val,
        "val_df": self.val_df,
        "has_test": self.has_test,
        "is_nested": self.is_nested,
        "train_df": self.train_df,
        "test_df": self.test_df,
    }


def _record_candidate_result(
    *,
    ctx: _BenchmarkRecordContext,
    results: List[Dict[str, Any]],
    trained_models: Dict[str, Any],
    fset_name: str,
    m_name: str,
    input_mode: str,
    existing_cols: List[str],
    n_features_disp: int,
    full_model: Any,
    full_prep: Optional[LeakageFreePreprocessor],
    kept_feature_names: List[str],
    y_cv_preds: Optional[np.ndarray],
    y_cv_stds: Optional[np.ndarray],
    y_val_actual_eval: Optional[np.ndarray],
    y_val_preds_eval: Optional[np.ndarray],
    y_val_stds_eval: Optional[np.ndarray],
    y_test_actual_eval: Optional[np.ndarray],
    y_test_preds_eval: Optional[np.ndarray],
    y_test_stds_eval: Optional[np.ndarray],
    nested_fold_params: Optional[List[Dict[str, Any]]],
    best_params: Optional[Dict[str, Any]],
    custom_spec: CustomModelSpec | None,
    use_prep: bool,
) -> None:
  """Appends metrics for one candidate model to `results` and `trained_models`."""
  model_key = f"{fset_name}__{m_name}"
  if ctx.is_nested:
    val_mode = f"Nested_{ctx.nested_outer_k}Fold_CV"
  elif ctx.has_val and ctx.has_test:
    val_mode = "Holdout_Train_Val_Test"
  elif ctx.has_test or ctx.has_val:
    val_mode = "Holdout_Split"
  else:
    val_mode = "Full_CV"

  n_tr_disp = (
      (
          ctx.n_train - (ctx.n_train // ctx.nested_outer_k)
          if ctx.is_nested
          else ctx.n_train
      )
      if (ctx.has_test and ctx.nested_outer_k)
      else ctx.n_train
  )
  n_va_disp = len(y_val_actual_eval) if y_val_actual_eval is not None else 0
  n_te_disp = (
      ctx.n_train
      if ctx.is_nested
      else (len(ctx.y_test) if ctx.y_test is not None else 0)
  )

  base_model_entry: Dict[str, Any] = {
      "model": full_model,
      "preprocessor": full_prep,
      "feature_names": kept_feature_names,
      "feature_cols": existing_cols,
      "feature_set": fset_name,
      "model_name": m_name,
      "input_mode": input_mode,
      "custom_spec": custom_spec,
      "preprocess_enabled": use_prep,
      "is_fingerprint": "FP" in fset_name or "Fingerprint" in fset_name,
      "best_params": best_params,
      "y_train_cv_pred": y_cv_preds,
      "y_train_cv_std": y_cv_stds,
      "y_val_actual": y_val_actual_eval,
      "y_val_pred": y_val_preds_eval,
      "y_val_std": y_val_stds_eval,
      "y_test_actual": y_test_actual_eval,
      "y_test_pred": y_test_preds_eval,
      "y_test_std": y_test_stds_eval,
      "nested_fold_hyperparameters": (
          nested_fold_params if ctx.is_nested else None
      ),
      **ctx.to_model_entry_fields(),
  }

  if ctx.resolved_task == TaskType.CLASSIFICATION:
    val_cls = (
        safe_classification_stats(y_val_actual_eval, y_val_preds_eval)
        if (
            y_val_actual_eval is not None
            and y_val_preds_eval is not None
            and len(y_val_actual_eval) > 0
        )
        else None
    )
    if y_cv_preds is not None:
      cv_cls = safe_classification_stats(ctx.y_train, y_cv_preds)
    elif val_cls is not None:
      cv_cls = val_cls
    else:
      cv_cls = {
          "roc_auc": 0.0,
          "pr_auc": 0.0,
          "mcc": 0.0,
          "balanced_acc": 0.0,
          "brier": 0.0,
      }
    if (
        ctx.has_test
        and y_test_actual_eval is not None
        and y_test_preds_eval is not None
    ):
      te_cls = safe_classification_stats(y_test_actual_eval, y_test_preds_eval)
    else:
      te_cls = {
          "roc_auc": 0.0,
          "pr_auc": 0.0,
          "mcc": 0.0,
          "balanced_acc": 0.0,
          "brier": 0.0,
      }
    trained_models[model_key] = {
        **base_model_entry,
        "task_type": TaskType.CLASSIFICATION,
        "class_labels": list(ctx.class_labels) if ctx.class_labels else [0, 1],
        "cv_r2": cv_cls["roc_auc"],
        "cv_roc_auc": cv_cls["roc_auc"],
        "cv_pr_auc": cv_cls["pr_auc"],
        "cv_mcc": cv_cls["mcc"],
        "cv_balanced_acc": cv_cls["balanced_acc"],
        "cv_brier": cv_cls["brier"],
        "val_roc_auc": val_cls["roc_auc"] if val_cls is not None else None,
        "test_r2": te_cls["roc_auc"],
        "test_roc_auc": te_cls["roc_auc"],
        "test_pr_auc": te_cls["pr_auc"],
        "test_mcc": te_cls["mcc"],
        "test_balanced_acc": te_cls["balanced_acc"],
        "test_brier": te_cls["brier"],
    }
    if ctx.has_test:
      row: Dict[str, Any] = {
          "Target": ctx.target_col,
          "Task_Type": TaskType.CLASSIFICATION,
          "Feature_Set": fset_name,
          "Model": m_name,
          "Validation_Protocol": val_mode,
          "N_Train": n_tr_disp,
      }
      if ctx.has_val:
        row["N_Val"] = n_va_disp
      row.update({
          "N_Test": n_te_disp,
          "N_Features": n_features_disp,
          "Train_CV_ROC_AUC": round(cv_cls["roc_auc"], 3),
          "Train_CV_PR_AUC": round(cv_cls["pr_auc"], 3),
          "Train_CV_MCC": round(cv_cls["mcc"], 3),
          "Train_CV_Balanced_Acc": round(cv_cls["balanced_acc"], 3),
          "Train_CV_Brier": round(cv_cls["brier"], 4),
      })
      if val_cls is not None:
        row["Val_ROC_AUC"] = round(val_cls["roc_auc"], 3)
        row["Val_PR_AUC"] = round(val_cls["pr_auc"], 3)
        row["Val_MCC"] = round(val_cls["mcc"], 3)
        row["Val_Brier"] = round(val_cls["brier"], 4)
      row.update({
          "Test_ROC_AUC": round(te_cls["roc_auc"], 3),
          "Test_PR_AUC": round(te_cls["pr_auc"], 3),
          "Test_MCC": round(te_cls["mcc"], 3),
          "Test_Balanced_Acc": round(te_cls["balanced_acc"], 3),
          "Test_Brier": round(te_cls["brier"], 4),
      })
      if y_test_stds_eval is not None:
        row["Test_Mean_Pred_Std"] = round(
            float(np.nanmean(y_test_stds_eval)), 4
        )
      results.append(row)
      sel_lbl = "Val" if ctx.use_val_only else "Train CV"
      print(
          f"   [{ctx.target_col}] {fset_name:24s} | {m_name:16s} -> {sel_lbl}"
          f" ROC-AUC: {cv_cls['roc_auc']:.3f} | Test ROC-AUC:"
          f" {te_cls['roc_auc']:.3f} (PR-AUC={te_cls['pr_auc']:.3f},"
          f" MCC={te_cls['mcc']:+.3f})",
          flush=True,
      )
    else:
      row = {
          "Target": ctx.target_col,
          "Task_Type": TaskType.CLASSIFICATION,
          "Feature_Set": fset_name,
          "Model": m_name,
          "Validation_Protocol": val_mode,
          "N_Samples": ctx.n_train,
          "N_Features": n_features_disp,
          "CV_ROC_AUC": round(cv_cls["roc_auc"], 3),
          "CV_PR_AUC": round(cv_cls["pr_auc"], 3),
          "CV_MCC": round(cv_cls["mcc"], 3),
          "CV_Balanced_Acc": round(cv_cls["balanced_acc"], 3),
          "Brier_Score": round(cv_cls["brier"], 4),
      }
      std_src = y_cv_stds if y_cv_stds is not None else y_val_stds_eval
      if std_src is not None:
        row["Mean_Pred_Std"] = round(float(np.nanmean(std_src)), 4)
      results.append(row)
      print(
          f"   [{ctx.target_col}] {fset_name:24s} | {m_name:16s} -> CV ROC-AUC:"
          f" {cv_cls['roc_auc']:.3f} (PR-AUC={cv_cls['pr_auc']:.3f},"
          f" MCC={cv_cls['mcc']:+.3f})",
          flush=True,
      )
    return

  # Regression metrics & schema
  val_stats = (
      safe_stats(y_val_actual_eval, y_val_preds_eval)
      if (
          y_val_actual_eval is not None
          and y_val_preds_eval is not None
          and len(y_val_actual_eval) > 0
      )
      else None
  )
  if y_cv_preds is not None:
    cv_r2, cv_rmse, cv_mae, cv_pr, cv_sr = safe_stats(ctx.y_train, y_cv_preds)
  elif val_stats is not None:
    cv_r2, cv_rmse, cv_mae, cv_pr, cv_sr = val_stats
  else:
    cv_r2 = cv_rmse = cv_mae = cv_pr = cv_sr = 0.0

  if (
      ctx.has_test
      and y_test_actual_eval is not None
      and y_test_preds_eval is not None
  ):
    test_r2, test_rmse, test_mae, test_pr, test_sr = safe_stats(
        y_test_actual_eval, y_test_preds_eval
    )
  else:
    test_r2 = test_rmse = test_mae = test_pr = test_sr = 0.0

  trained_models[model_key] = {
      **base_model_entry,
      "task_type": TaskType.REGRESSION,
      "class_labels": None,
      "cv_r2": cv_r2,
      "cv_rmse": cv_rmse,
      "cv_mae": cv_mae,
      "cv_pearson_r": cv_pr,
      "cv_spearman_rho": cv_sr,
      "val_r2": val_stats[0] if val_stats is not None else None,
      "val_rmse": val_stats[1] if val_stats is not None else None,
      "test_r2": test_r2,
      "test_rmse": test_rmse,
      "test_mae": test_mae,
      "test_pearson_r": test_pr,
      "test_spearman_rho": test_sr,
  }

  if ctx.has_test:
    row = {
        "Target": ctx.target_col,
        "Feature_Set": fset_name,
        "Model": m_name,
        "Validation_Protocol": val_mode,
        "N_Train": n_tr_disp,
    }
    if ctx.has_val:
      row["N_Val"] = n_va_disp
    row.update({
        "N_Test": n_te_disp,
        "N_Features": n_features_disp,
        "Train_CV_R2": round(cv_r2, 3),
        "Train_CV_RMSE": round(cv_rmse, 3),
        "Train_CV_r": round(cv_pr, 3),
    })
    if val_stats is not None:
      row["Val_R2"] = round(val_stats[0], 3)
      row["Val_RMSE"] = round(val_stats[1], 3)
      row["Val_r"] = round(val_stats[3], 3)
    row.update({
        "Test_R2": round(test_r2, 3),
        "Test_RMSE": round(test_rmse, 3),
        "Test_MAE": round(test_mae, 3),
        "Test_Pearson_r": round(test_pr, 3),
        "Test_Spearman_rho": round(test_sr, 3),
    })
    if y_test_stds_eval is not None:
      row["Test_Mean_Pred_Std"] = round(float(np.nanmean(y_test_stds_eval)), 4)
    results.append(row)
    sel_lbl = "Val" if ctx.use_val_only else "Train CV"
    print(
        f"   [{ctx.target_col}] {fset_name:24s} | {m_name:16s} -> {sel_lbl} R²:"
        f" {cv_r2:+.3f} | Test R²: {test_r2:+.3f} (r={test_pr:.3f})",
        flush=True,
    )
  else:
    row = {
        "Target": ctx.target_col,
        "Feature_Set": fset_name,
        "Model": m_name,
        "Validation_Protocol": val_mode,
        "N_Samples": ctx.n_train,
        "N_Features": n_features_disp,
        "CV_R2": round(cv_r2, 3),
        "RMSE": round(cv_rmse, 3),
        "MAE": round(cv_mae, 3),
        "Pearson_r": round(cv_pr, 3),
        "Spearman_rho": round(cv_sr, 3),
    }
    std_src = y_cv_stds if y_cv_stds is not None else y_val_stds_eval
    if std_src is not None:
      row["Mean_Pred_Std"] = round(float(np.nanmean(std_src)), 4)
    results.append(row)
    print(
        f"   [{ctx.target_col}] {fset_name:24s} | {m_name:16s} -> CV R²:"
        f" {cv_r2:+.3f} (r={cv_pr:.3f})",
        flush=True,
    )


def run_congeneric_benchmark(
    *,
    train_df: pd.DataFrame,
    target_col: str,
    feature_sets: Dict[str, List[str]],
    test_df: Optional[pd.DataFrame] = None,
    nested_outer_k: Optional[int] = None,
    cv_strategy_name: str = "auto",
    n_splits: int = 5,
    include_tabfm: bool = False,
    tabfm_base_model: Any = None,
    tabfm_estimators: int = 4,
    smiles_col: Optional[str] = None,
    censored_policy: str = "bound",
    n_jobs: Optional[int] = None,
    val_df: Optional[pd.DataFrame] = None,
    task_type: str = "auto",
    custom_models: Optional[Sequence[CustomModelSpec]] = None,
    include_default_models: bool = True,
    selected_models: Optional[Sequence[str]] = None,
    drop_leaked_eval: bool = False,
    model_capacity: str = "small",
    tune_hyperparameters: bool = False,
    include_gp: bool = False,
    max_gp_samples: int = DEFAULT_MAX_GP_SAMPLES,
    max_svr_samples: int = DEFAULT_MAX_SVR_SAMPLES,
    featurizer_config: Optional[Dict[str, Any]] = None,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
  """Evaluates ML architectures across feature sets and SMILES models with leakage-free CV.

  Supports:
  1. Standard 2-way `train / test` and 3-way `train / val / test` holdout
     (temporal or scaffold partition), including single-fit `cv_strategy='val'`
     for large datasets (`N >= 1,000`).
  2. Nested Cross-Validation for small-N series: an outer K-fold holdout, with
     an inner K-fold grid search over hyperparameters run separately inside each
     outer training fold (Cawley & Talbot 2010).
  3. Pure Cross-Validation (LOOCV, K-Fold, Stratified K-Fold, or Scaffold
  K-Fold).
  4. Both continuous regression and binary classification (`task_type`), custom
     tabular or SMILES-native estimators (`custom_models`), scale-aware model
     capacity (`small`, `medium`, `large`), and predictive uncertainty.
  """
  resolved_task = infer_task_type(
      train_df[target_col], requested_task=task_type, target_col=target_col
  )
  class_labels: Optional[List[Any]] = None

  match resolved_task:
    case TaskType.CLASSIFICATION:
      y_train_parsed, train_keep, class_labels = (
          parse_classification_target_series(
              train_df[target_col], target_col=target_col
          )
      )
      train_df = train_df.loc[train_keep].copy().reset_index(drop=True)
      y_train = y_train_parsed[train_keep]
      n_train = len(y_train)
      if n_train < 4:
        raise ValueError(
            f"Classification target '{target_col}' has fewer than 4 usable"
            f" training observations (N={n_train})."
        )
      _, train_cls_counts = np.unique(
          np.asarray(y_train, dtype=np.int64), return_counts=True
      )
      if len(train_cls_counts) < 2 or int(np.min(train_cls_counts)) < 2:
        raise ValueError(
            f"Binary classification target '{target_col}' requires at least 2"
            " training observations in each class for cross-validation; got"
            f" class counts {train_cls_counts.tolist()}."
        )
      is_p_scale = False
      if val_df is not None and len(val_df) > 0:
        y_val_parsed, val_keep = encode_classification_targets(
            val_df[target_col], class_labels, target_col=target_col
        )
        val_df = val_df.loc[val_keep].copy().reset_index(drop=True)
        y_val: Optional[np.ndarray] = y_val_parsed[val_keep]
      else:
        val_df = None
        y_val = None
      if test_df is not None and len(test_df) > 0:
        y_test_parsed, test_keep = encode_classification_targets(
            test_df[target_col], class_labels, target_col=target_col
        )
        test_df = test_df.loc[test_keep].copy().reset_index(drop=True)
        y_test: Optional[np.ndarray] = y_test_parsed[test_keep]
      else:
        # No external holdout test split was supplied (pure CV or nested CV).
        y_test = None
    case TaskType.REGRESSION:
      y_train_parsed, train_keep = parse_target_series(
          train_df[target_col],
          target_col=target_col,
          censored_policy=censored_policy,
      )
      train_df = train_df.loc[train_keep].copy().reset_index(drop=True)
      y_train = y_train_parsed[train_keep]
      train_df[target_col] = y_train
      n_train = len(y_train)
      if n_train < 2:
        raise ValueError(
            f"Target '{target_col}' has fewer than 2 usable training"
            f" observations (N={n_train}) after applying"
            f" censored_policy={censored_policy!r}."
        )
      is_p_scale = infer_is_p_scale(target_col, y_train)
      if val_df is not None and len(val_df) > 0:
        y_val_parsed, val_keep = parse_target_series(
            val_df[target_col],
            target_col=target_col,
            censored_policy=censored_policy,
        )
        val_df = val_df.loc[val_keep].copy().reset_index(drop=True)
        y_val = y_val_parsed[val_keep]
        val_df[target_col] = y_val
      else:
        val_df = None
        y_val = None
      if test_df is not None and len(test_df) > 0:
        y_test_parsed, test_keep = parse_target_series(
            test_df[target_col],
            target_col=target_col,
            censored_policy=censored_policy,
        )
        test_df = test_df.loc[test_keep].copy().reset_index(drop=True)
        y_test = y_test_parsed[test_keep]
        test_df[target_col] = y_test
      else:
        # No external holdout test split was supplied (pure CV or nested CV).
        y_test = None
    case _:
      raise ValueError(
          f"Unsupported resolved_task {resolved_task!r}; expected"
          f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
      )

  if drop_leaked_eval and test_df is not None and len(test_df) > 0:
    _, test_df, y_test = audit_split_leakage(
        train_df=train_df,
        eval_df=test_df,
        smiles_col=smiles_col,
        target_col=target_col,
        drop_leaked_eval=True,
        y_eval=y_test,
        warn=True,
    )

  actual_smiles_col = _resolve_smiles_col(
      train_df, smiles_col=smiles_col, most_populated=True
  )
  val_smiles_col = (
      _resolve_smiles_col(val_df, smiles_col=smiles_col, most_populated=True)
      if val_df is not None
      else None
  )
  test_smiles_col = (
      _resolve_smiles_col(test_df, smiles_col=smiles_col, most_populated=True)
      if test_df is not None
      else None
  )

  train_smiles: Optional[List[str]] = (
      train_df[actual_smiles_col].astype(str).tolist()
      if actual_smiles_col is not None
      else None
  )
  val_smiles: Optional[List[str]] = (
      val_df[val_smiles_col].astype(str).tolist()
      if (val_df is not None and val_smiles_col is not None)
      else None
  )
  test_smiles: Optional[List[str]] = (
      test_df[test_smiles_col].astype(str).tolist()
      if (test_df is not None and test_smiles_col is not None)
      else None
  )

  has_val = y_val is not None and len(y_val) > 0
  cv_mode = cv_strategy_name.strip().lower()
  if cv_mode == "val" and not has_val:
    raise ValueError(
        "cv_strategy_name='val' requires a non-empty val_df partition."
    )
  use_val_only = cv_mode == "val" and has_val
  cv_splits: List[Tuple[np.ndarray, np.ndarray]] = (
      []
      if use_val_only
      else _build_inner_cv_splits(
          n_train,
          y_train,
          resolved_task=resolved_task,
          cv_mode=cv_mode,
          n_splits=n_splits,
          train_smiles=train_smiles,
      )
  )

  # `is_nested` is active in small-series nested cross-validation (`--split-method
  # nested`, selected by `auto` on small cohorts without a separate holdout test
  # split): an outer K-fold loop (`nested_outer_k >= 2`) evaluates held-out
  # generalization while an inner K-fold search tunes hyperparameters separately
  # inside each outer training fold (Cawley & Talbot 2010).
  is_nested = nested_outer_k is not None and nested_outer_k >= 2
  has_test = (y_test is not None and len(y_test) > 0) or is_nested
  outer_splits: List[Tuple[np.ndarray, np.ndarray]] = []
  dummy_idx = np.zeros(n_train, dtype=np.float64)
  if is_nested:
    assert nested_outer_k is not None
    outer_k = min(nested_outer_k, n_train)
    match resolved_task:
      case TaskType.CLASSIFICATION:
        y_train_int = np.asarray(y_train, dtype=np.int64)
        _, cls_counts = np.unique(y_train_int, return_counts=True)
        min_cls = int(np.min(cls_counts)) if len(cls_counts) >= 2 else 0
        if min_cls >= 2:
          outer_splits = list(
              StratifiedKFold(
                  n_splits=min(outer_k, min_cls),
                  shuffle=True,
                  random_state=_DEFAULT_MODEL_SEED,
              ).split(dummy_idx, y_train_int)
          )
        else:
          outer_splits = list(
              KFold(
                  n_splits=outer_k,
                  shuffle=True,
                  random_state=_DEFAULT_MODEL_SEED,
              ).split(dummy_idx)
          )
      case TaskType.REGRESSION:
        outer_splits = list(
            KFold(
                n_splits=outer_k,
                shuffle=True,
                random_state=_DEFAULT_MODEL_SEED,
            ).split(dummy_idx)
        )
      case _:
        raise ValueError(
            f"Unsupported resolved_task {resolved_task!r}; expected"
            f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
        )

  resolved_jobs = _resolve_n_jobs(n_jobs)
  warned_n_jobs_specs: set[str] = set()
  custom_by_tabular_name: Dict[str, CustomModelSpec] = {
      s.name: s
      for s in custom_models or ()
      if s.input_mode == "tabular" and s.matches_task(resolved_task)
  }
  results: List[Dict[str, Any]] = []
  trained_models: Dict[str, Any] = {}
  emitted_skip_notices = False
  record_ctx = _BenchmarkRecordContext(
      target_col=target_col,
      resolved_task=resolved_task,
      is_nested=is_nested,
      nested_outer_k=nested_outer_k,
      has_val=has_val,
      has_test=has_test,
      use_val_only=use_val_only,
      n_train=n_train,
      y_train=y_train,
      y_test=y_test,
      train_df=train_df,
      val_df=val_df,
      test_df=test_df,
      class_labels=class_labels,
      actual_smiles_col=actual_smiles_col,
      train_smiles=train_smiles,
      model_capacity=model_capacity,
      tune_hyperparameters=tune_hyperparameters,
      include_gp=include_gp,
      max_gp_samples=max_gp_samples,
      max_svr_samples=max_svr_samples,
      checked_resolved_jobs=resolved_jobs if n_jobs is not None else None,
      featurizer_config=featurizer_config,
  )

  # 1. Tabular feature sets (built-in models + tabular CustomModelSpecs)
  for fset_name, cols in feature_sets.items():
    existing_cols = list(
        dict.fromkeys(c for c in cols if c in train_df.columns)
    )
    if not existing_cols:
      continue

    X_train_raw = train_df[existing_cols].values.astype(np.float64)
    X_val_raw = (
        val_df[existing_cols].values.astype(np.float64)
        if (
            val_df is not None
            and all(c in val_df.columns for c in existing_cols)
        )
        else None
    )
    X_test_raw = (
        test_df[existing_cols].values.astype(np.float64)
        if (test_df is not None)
        else None
    )

    get_models = functools.partial(
        build_candidate_models,
        n_train=n_train,
        include_tabfm=include_tabfm,
        tabfm_base_model=tabfm_base_model,
        tabfm_estimators=tabfm_estimators,
        is_p_scale=is_p_scale,
        task_type=resolved_task,
        include_default_models=include_default_models,
        custom_models=custom_models,
        feature_set_name=fset_name,
        selected_models=selected_models,
        warn_n_jobs=False,
        model_capacity=model_capacity,
        include_gp=include_gp,
        max_gp_samples=max_gp_samples,
        max_svr_samples=max_svr_samples,
    )
    models = get_models(n_jobs=1, warn_skipped=(not emitted_skip_notices))
    emitted_skip_notices = True
    for model_name in models:
      spec = custom_by_tabular_name.get(model_name)
      use_prep = True if spec is None else bool(spec.preprocess)
      n_jobs_ok = True if spec is None else spec.effective_n_jobs_safe
      fold_jobs = (
          1 if (model_name == "TabFM" or not n_jobs_ok) else resolved_jobs
      )

      y_cv_preds_opt: Optional[np.ndarray] = None
      y_cv_stds_opt: Optional[np.ndarray] = None
      if not use_val_only:
        y_cv_preds_arr = np.zeros(n_train, dtype=np.float64)
        y_cv_stds_buf = np.full(n_train, np.nan, dtype=np.float64)
        saw_cv_std = False

        if fold_jobs > 1 and len(cv_splits) > 1:
          fold_outputs = joblib.Parallel(n_jobs=fold_jobs, prefer="threads")(
              joblib.delayed(_eval_tabular_cv_fold)(
                  tr_idx,
                  val_idx,
                  x_raw=X_train_raw,
                  y_train=y_train,
                  get_models=get_models,
                  model_key=model_name,
                  apply_prep=use_prep,
                  resolved_task=resolved_task,
              )
              for tr_idx, val_idx in cv_splits
          )
        else:
          fold_outputs = [
              _eval_tabular_cv_fold(
                  tr_idx,
                  val_idx,
                  x_raw=X_train_raw,
                  y_train=y_train,
                  get_models=get_models,
                  model_key=model_name,
                  apply_prep=use_prep,
                  resolved_task=resolved_task,
              )
              for tr_idx, val_idx in cv_splits
          ]
        for val_idx, pred_f, std_f in fold_outputs:
          y_cv_preds_arr[val_idx] = pred_f
          if std_f is not None:
            y_cv_stds_buf[val_idx] = std_f
            saw_cv_std = True

        if resolved_task == TaskType.REGRESSION and train_smiles is not None:
          y_cv_preds_arr = apply_applicability_domain_safeguards(
              y_cv_preds_arr, smiles_list=train_smiles, is_p_scale=is_p_scale
          )
        y_cv_preds_opt = y_cv_preds_arr
        y_cv_stds_opt = y_cv_stds_buf if saw_cv_std else None

      if use_prep:
        full_prep: Optional[LeakageFreePreprocessor] = LeakageFreePreprocessor(
            variance_threshold=0.01
        )
        X_train_s = full_prep.fit_transform(X_train_raw)
        kept_feature_names = full_prep.get_feature_names(existing_cols)
      else:
        full_prep = None
        X_train_s = np.where(np.isinf(X_train_raw), np.nan, X_train_raw)
        kept_feature_names = list(existing_cols)

      X_val_s: Optional[np.ndarray] = None
      if has_val and X_val_raw is not None:
        X_val_s = (
            full_prep.transform(X_val_raw)
            if full_prep is not None
            else np.where(np.isinf(X_val_raw), np.nan, X_val_raw)
        )

      if spec is not None:
        cand_full = _instantiate_spec_estimator(
            spec,
            is_p_scale=is_p_scale,
            task_type=resolved_task,
            n_jobs=fold_jobs,
            warn_n_jobs=(
                n_jobs is not None and spec.name not in warned_n_jobs_specs
            ),
            requested_n_jobs=resolved_jobs,
        )
        warned_n_jobs_specs.add(spec.name)
      else:
        cand_full = get_models(n_jobs=fold_jobs)[model_name]
      chosen_params: Optional[Dict[str, Any]] = None
      active_grid: Optional[Dict[str, Any]] = None
      if spec is not None and spec.param_grid:
        active_grid = dict(spec.param_grid)
      elif tune_hyperparameters and not is_nested and spec is None:
        active_grid = (
            get_classification_param_grids(model_capacity).get(model_name)
            if resolved_task == TaskType.CLASSIFICATION
            else get_regression_param_grids(model_capacity).get(model_name)
        )

      if active_grid and has_val and X_val_s is not None and y_val is not None:
        full_model, tune_meta = _select_tabular_params_on_val(
            cand_full,
            X_train_s,
            y_train,
            X_val_s,
            y_val,
            grid=active_grid,
            task_type=resolved_task,
            source_module_path=(
                spec.source_module_path if spec is not None else None
            ),
        )
        chosen_params = tune_meta.get("params") or None
      elif active_grid:
        if resolved_task == TaskType.REGRESSION and spec is None:
          full_model, tune_meta = tune_model(
              model_name,
              cand_full,
              X_train_s,
              y_train,
              n_jobs=fold_jobs,
              model_capacity=model_capacity,
          )
        else:
          full_model, tune_meta = tune_tabular_classifier_or_custom(
              cand_full,
              active_grid,
              X_train_s,
              y_train,
              task_type=resolved_task,
              n_jobs=fold_jobs,
              source_module_path=(
                  spec.source_module_path if spec is not None else None
              ),
          )
        chosen_params = tune_meta.get("params") or None
      else:
        full_model = fit_model_unified(
            cand_full,
            X_train_s,
            y_train,
            input_mode="tabular",
            task_type=resolved_task,
        )

      y_val_actual_eval: Optional[np.ndarray] = None
      y_val_preds_eval: Optional[np.ndarray] = None
      y_val_stds_eval: Optional[np.ndarray] = None
      if has_val and X_val_s is not None and y_val is not None:
        y_val_preds, y_val_stds_eval = predict_with_uncertainty(
            full_model,
            X_val_s,
            input_mode="tabular",
            task_type=resolved_task,
        )
        if resolved_task == TaskType.REGRESSION and val_smiles is not None:
          y_val_preds = apply_applicability_domain_safeguards(
              y_val_preds, smiles_list=val_smiles, is_p_scale=is_p_scale
          )
        y_val_actual_eval = y_val
        y_val_preds_eval = y_val_preds

      nested_fold_params: Optional[List[Dict[str, Any]]] = None
      y_test_stds_eval: Optional[np.ndarray] = None
      # Nested K-fold CV: tune hyperparameters inside each outer training split.
      if is_nested:
        y_nested_test_preds, y_test_stds_eval, nested_fold_params = (
            _run_tabular_nested_cv(
                outer_splits=outer_splits,
                x_train_raw=X_train_raw,
                y_train=y_train,
                get_models=get_models,
                model_name=model_name,
                spec=spec,
                use_prep=use_prep,
                resolved_task=resolved_task,
                fold_jobs=fold_jobs,
                train_smiles=train_smiles,
                is_p_scale=is_p_scale,
                model_capacity=model_capacity,
            )
        )
        y_test_actual_eval: Optional[np.ndarray] = y_train
        y_test_preds_eval: Optional[np.ndarray] = y_nested_test_preds
      # External holdout split: score the full-training-set model on test_df.
      elif has_test and X_test_raw is not None and y_test is not None:
        X_test_s = (
            full_prep.transform(X_test_raw)
            if full_prep is not None
            else np.where(np.isinf(X_test_raw), np.nan, X_test_raw)
        )
        y_test_preds, y_test_stds_eval = predict_with_uncertainty(
            full_model,
            X_test_s,
            input_mode="tabular",
            task_type=resolved_task,
        )
        if resolved_task == TaskType.REGRESSION and test_smiles is not None:
          y_test_preds = apply_applicability_domain_safeguards(
              y_test_preds, smiles_list=test_smiles, is_p_scale=is_p_scale
          )
        y_test_actual_eval = y_test
        y_test_preds_eval = y_test_preds
      # Pure CV mode: no separate holdout partition; report CV metrics only.
      else:
        y_test_actual_eval = None
        y_test_preds_eval = None

      _record_candidate_result(
          ctx=record_ctx,
          results=results,
          trained_models=trained_models,
          fset_name=fset_name,
          m_name=model_name,
          input_mode="tabular",
          existing_cols=existing_cols,
          n_features_disp=int(X_train_s.shape[1]),
          full_model=full_model,
          full_prep=full_prep,
          kept_feature_names=kept_feature_names,
          y_cv_preds=y_cv_preds_opt,
          y_cv_stds=y_cv_stds_opt,
          y_val_actual_eval=y_val_actual_eval,
          y_val_preds_eval=y_val_preds_eval,
          y_val_stds_eval=y_val_stds_eval,
          y_test_actual_eval=y_test_actual_eval,
          y_test_preds_eval=y_test_preds_eval,
          y_test_stds_eval=y_test_stds_eval,
          nested_fold_params=nested_fold_params,
          best_params=chosen_params,
          custom_spec=spec,
          use_prep=use_prep,
      )

  # 2. SMILES-native / custom-featurizer models (`input_mode == "smiles"`)
  smiles_specs = [
      s
      for s in custom_models or ()
      if s.input_mode == "smiles" and s.matches_task(resolved_task)
  ]
  if selected_models:
    wanted_smi = {m.strip().lower() for m in selected_models if m and m.strip()}
    if wanted_smi:
      smiles_specs = [s for s in smiles_specs if s.name.lower() in wanted_smi]

  if smiles_specs:
    if train_smiles is None:
      raise ValueError(
          "SMILES-native custom models require a valid SMILES column in"
          f" train_df (columns: {list(train_df.columns)})."
      )
    if has_val and val_df is not None and val_smiles is None:
      raise ValueError(
          "SMILES-native custom models require a valid SMILES column in"
          f" val_df (columns: {list(val_df.columns)})."
      )
    if (
        has_test
        and not is_nested
        and test_df is not None
        and test_smiles is None
    ):
      raise ValueError(
          "SMILES-native custom models require a valid SMILES column in"
          f" test_df (columns: {list(test_df.columns)})."
      )

  for smi_spec in smiles_specs:
    probe_est = smi_spec.builder()
    if n_train > max_gp_samples and is_gaussian_process_estimator(probe_est):
      print(
          f"Notice: skipping custom GP SMILES model '{smi_spec.name}' because"
          f" N_train={n_train:,} exceeds max_gp_samples={max_gp_samples:,}"
          " (pass --max-gp-samples to override).",
          file=sys.stderr,
      )
      continue
    extra_cols = list(smi_spec.extra_cols)
    missing_extra = [c for c in extra_cols if c not in train_df.columns]
    if missing_extra:
      raise ValueError(
          f"Custom SMILES model '{smi_spec.name}' requested missing extra_cols"
          f" {missing_extra!r} (available: {list(train_df.columns)})."
      )
    if val_df is not None and extra_cols:
      missing_va = [c for c in extra_cols if c not in val_df.columns]
      if missing_va:
        raise ValueError(
            f"Custom SMILES model '{smi_spec.name}' requested missing"
            f" extra_cols {missing_va!r} in val_df."
        )
    if test_df is not None and extra_cols:
      missing_te = [c for c in extra_cols if c not in test_df.columns]
      if missing_te:
        raise ValueError(
            f"Custom SMILES model '{smi_spec.name}' requested missing"
            f" extra_cols {missing_te!r} in test_df."
        )

    x_extra_train = (
        train_df[extra_cols].values.astype(np.float64) if extra_cols else None
    )
    x_extra_val = (
        val_df[extra_cols].values.astype(np.float64)
        if (val_df is not None and extra_cols)
        else None
    )
    x_extra_test = (
        test_df[extra_cols].values.astype(np.float64)
        if (test_df is not None and extra_cols)
        else None
    )
    use_smi_prep = bool(smi_spec.preprocess and extra_cols)
    smi_fold_jobs = resolved_jobs if smi_spec.effective_n_jobs_safe else 1

    assert train_smiles is not None
    y_smi_cv_opt: Optional[np.ndarray] = None
    y_smi_cv_stds_opt: Optional[np.ndarray] = None
    if not use_val_only:
      y_cv_preds_arr = np.zeros(n_train, dtype=np.float64)
      y_cv_stds_buf = np.full(n_train, np.nan, dtype=np.float64)
      saw_cv_std = False

      if smi_fold_jobs > 1 and len(cv_splits) > 1:
        smi_outputs = joblib.Parallel(n_jobs=smi_fold_jobs, prefer="threads")(
            joblib.delayed(_eval_smiles_cv_fold)(
                tr_idx,
                val_idx,
                train_smiles=train_smiles,
                y_train=y_train,
                spec_obj=smi_spec,
                ext_tr_all=x_extra_train,
                apply_prep=use_smi_prep,
                is_p_scale=is_p_scale,
                resolved_task=resolved_task,
            )
            for tr_idx, val_idx in cv_splits
        )
      else:
        smi_outputs = [
            _eval_smiles_cv_fold(
                tr_idx,
                val_idx,
                train_smiles=train_smiles,
                y_train=y_train,
                spec_obj=smi_spec,
                ext_tr_all=x_extra_train,
                apply_prep=use_smi_prep,
                is_p_scale=is_p_scale,
                resolved_task=resolved_task,
            )
            for tr_idx, val_idx in cv_splits
        ]
      for val_idx, pred_f, std_f in smi_outputs:
        y_cv_preds_arr[val_idx] = pred_f
        if std_f is not None:
          y_cv_stds_buf[val_idx] = std_f
          saw_cv_std = True

      if resolved_task == TaskType.REGRESSION:
        y_cv_preds_arr = apply_applicability_domain_safeguards(
            y_cv_preds_arr, smiles_list=train_smiles, is_p_scale=is_p_scale
        )
      y_smi_cv_opt = y_cv_preds_arr
      y_smi_cv_stds_opt = y_cv_stds_buf if saw_cv_std else None

    full_smi_prep: Optional[LeakageFreePreprocessor] = None
    full_ext_train: Optional[np.ndarray] = None
    kept_smi_names: List[str] = []
    if x_extra_train is not None:
      if use_smi_prep:
        full_smi_prep = LeakageFreePreprocessor(variance_threshold=0.01)
        full_ext_train = full_smi_prep.fit_transform(x_extra_train)
        kept_smi_names = full_smi_prep.get_feature_names(extra_cols)
      else:
        full_ext_train = np.where(
            np.isinf(x_extra_train), np.nan, x_extra_train
        )
        kept_smi_names = list(extra_cols)

    ext_va_proc: Optional[np.ndarray] = None
    if has_val and x_extra_val is not None:
      ext_va_proc = (
          full_smi_prep.transform(x_extra_val)
          if full_smi_prep is not None
          else np.where(np.isinf(x_extra_val), np.nan, x_extra_val)
      )

    cand_smi = _instantiate_spec_estimator(
        smi_spec,
        is_p_scale=is_p_scale,
        task_type=resolved_task,
        n_jobs=smi_fold_jobs,
        warn_n_jobs=(
            n_jobs is not None and smi_spec.name not in warned_n_jobs_specs
        ),
        requested_n_jobs=resolved_jobs,
    )
    warned_n_jobs_specs.add(smi_spec.name)
    smi_builder = functools.partial(
        _instantiate_spec_estimator,
        smi_spec,
        is_p_scale=is_p_scale,
        task_type=resolved_task,
        n_jobs=smi_fold_jobs,
        warn_n_jobs=False,
    )
    smi_chosen_params: Optional[Dict[str, Any]] = None
    if (
        smi_spec.param_grid
        and has_val
        and val_smiles is not None
        and y_val is not None
    ):
      full_smi_model, smi_tune_meta = _select_smiles_params_on_val(
          smi_builder,
          dict(smi_spec.param_grid),
          train_smiles,
          y_train,
          val_smiles,
          y_val,
          x_extra_train=full_ext_train,
          x_extra_val=ext_va_proc,
          task_type=resolved_task,
          source_module_path=smi_spec.source_module_path,
      )
      smi_chosen_params = smi_tune_meta.get("params") or None
    elif smi_spec.param_grid:
      full_smi_model, smi_tune_meta = tune_smiles_model(
          smi_builder,
          smi_spec.param_grid,
          train_smiles,
          y_train,
          x_extra=full_ext_train,
          task_type=resolved_task,
          source_module_path=smi_spec.source_module_path,
      )
      smi_chosen_params = smi_tune_meta.get("params") or None
    else:
      full_smi_model = cand_smi
      fit_model_unified(
          full_smi_model,
          train_smiles,
          y_train,
          input_mode="smiles",
          x_extra=full_ext_train,
          task_type=resolved_task,
      )

    smi_val_actual: Optional[np.ndarray] = None
    smi_val_preds: Optional[np.ndarray] = None
    smi_val_stds: Optional[np.ndarray] = None
    if has_val and y_val is not None and val_smiles is not None:
      y_smi_va, smi_val_stds = predict_with_uncertainty(
          full_smi_model,
          val_smiles,
          input_mode="smiles",
          x_extra=ext_va_proc,
          task_type=resolved_task,
      )
      if resolved_task == TaskType.REGRESSION:
        y_smi_va = apply_applicability_domain_safeguards(
            y_smi_va, smiles_list=val_smiles, is_p_scale=is_p_scale
        )
      smi_val_actual = y_val
      smi_val_preds = y_smi_va

    smi_nested_params: Optional[List[Dict[str, Any]]] = None
    smi_test_stds: Optional[np.ndarray] = None
    # Nested K-fold CV: tune SMILES-model hyperparameters inside each outer fold.
    if is_nested:
      y_smi_nested, smi_test_stds, smi_nested_params = _run_smiles_nested_cv(
          outer_splits=outer_splits,
          train_smiles=train_smiles,
          y_train=y_train,
          smi_spec=smi_spec,
          x_extra_train=x_extra_train,
          use_smi_prep=use_smi_prep,
          resolved_task=resolved_task,
          is_p_scale=is_p_scale,
          smi_fold_jobs=smi_fold_jobs,
      )
      smi_test_actual: Optional[np.ndarray] = y_train
      smi_test_preds: Optional[np.ndarray] = y_smi_nested
    # External holdout split: score the full-training-set SMILES model on test_df.
    elif has_test and y_test is not None and test_smiles is not None:
      ext_te_proc = None
      if x_extra_test is not None:
        ext_te_proc = (
            full_smi_prep.transform(x_extra_test)
            if full_smi_prep is not None
            else np.where(np.isinf(x_extra_test), np.nan, x_extra_test)
        )
      y_smi_te, smi_test_stds = predict_with_uncertainty(
          full_smi_model,
          test_smiles,
          input_mode="smiles",
          x_extra=ext_te_proc,
          task_type=resolved_task,
      )
      if resolved_task == TaskType.REGRESSION:
        y_smi_te = apply_applicability_domain_safeguards(
            y_smi_te, smiles_list=test_smiles, is_p_scale=is_p_scale
        )
      smi_test_actual = y_test
      smi_test_preds = y_smi_te
    # Pure CV mode: no separate holdout partition; report CV metrics only.
    else:
      smi_test_actual = None
      smi_test_preds = None

    _record_candidate_result(
        ctx=record_ctx,
        results=results,
        trained_models=trained_models,
        fset_name=smi_spec.feature_set_name,
        m_name=smi_spec.name,
        input_mode="smiles",
        existing_cols=extra_cols,
        n_features_disp=len(kept_smi_names),
        full_model=full_smi_model,
        full_prep=full_smi_prep,
        kept_feature_names=kept_smi_names,
        y_cv_preds=y_smi_cv_opt,
        y_cv_stds=y_smi_cv_stds_opt,
        y_val_actual_eval=smi_val_actual,
        y_val_preds_eval=smi_val_preds,
        y_val_stds_eval=smi_val_stds,
        y_test_actual_eval=smi_test_actual,
        y_test_preds_eval=smi_test_preds,
        y_test_stds_eval=smi_test_stds,
        nested_fold_params=smi_nested_params,
        best_params=smi_chosen_params,
        custom_spec=smi_spec,
        use_prep=use_smi_prep,
    )

  if not results:
    raise ValueError(
        f"No candidate models matched target '{target_col}'"
        f" (task_type={resolved_task!r},"
        f" include_default_models={include_default_models},"
        f" selected_models={selected_models!r})."
    )

  match resolved_task:
    case TaskType.CLASSIFICATION:
      if has_test:
        summary_df = pd.DataFrame(results).sort_values(
            by=["Target", "Train_CV_ROC_AUC", "Train_CV_Brier"],
            ascending=[True, False, True],
        )
      else:
        summary_df = pd.DataFrame(results).sort_values(
            by=["Target", "CV_ROC_AUC", "Brier_Score"],
            ascending=[True, False, True],
        )
    case TaskType.REGRESSION:
      sort_col = "Train_CV_R2" if has_test else "CV_R2"
      summary_df = pd.DataFrame(results).sort_values(
          by=["Target", sort_col], ascending=[True, False]
      )
    case _:
      raise ValueError(
          f"Unsupported resolved_task {resolved_task!r}; expected"
          f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
      )
  return summary_df, trained_models


def tukey_hsd_model_tiers(
    trained_models: Dict[str, Any],
    alpha: float = 0.05,
    *,
    use_test_predictions: bool = True,
    equivalence_margin: float = 0.0,
) -> pd.DataFrame:
  """Groups models into statistical tiers using block-centered paired Tukey HSD.

  On small congeneric series (`equivalence_margin = 0.0`), Tukey's Honestly
  Significant Difference test controls the family-wise error rate across all
  pairwise model comparisons on compound-block-centered absolute errors. On
  medium and large datasets, an optional practical `equivalence_margin` (such as
  `0.05` pIC50 units, well inside biochemical assay replicate noise) prevents
  overpowered large-N tests from splintering practically tied models into
  separate tiers over trivial error differences.

  Args:
    trained_models: Mapping produced by `run_congeneric_benchmark`.
    alpha: Family-wise significance level.
    use_test_predictions: Include held-out/nested predictions when present.
    equivalence_margin: Non-negative practical equivalence threshold in endpoint
      absolute-error units (`0.0` preserves pure statistical Tukey HSD).

  Returns:
    DataFrame with one row per model (`Model_Key`, `Mean_Abs_Error`,
    `Delta_MAE_vs_Best`, `Equivalence_Margin`, `Tier`, `p_vs_Best`,
    `Distinguishable_From_Best`). Empty if fewer than two models have usable
    predictions.
  """
  if isinstance(equivalence_margin, bool) or equivalence_margin < 0.0:
    raise ValueError(
        f"equivalence_margin must be >= 0.0; got {equivalence_margin!r}."
    )
  margin = float(equivalence_margin)
  errors: Dict[str, np.ndarray] = {}
  for key, entry in trained_models.items():
    test_actual = entry.get("y_test_actual")
    test_pred = entry.get("y_test_pred")
    val_actual = entry.get("y_val_actual")
    val_pred = entry.get("y_val_pred")
    train_actual = entry.get("y_train_actual")
    train_pred = entry.get("y_train_cv_pred")

    actual = pred = None
    if entry.get("is_nested", False):
      if (
          use_test_predictions
          and test_actual is not None
          and test_pred is not None
      ):
        actual = np.asarray(test_actual, dtype=np.float64)
        pred = np.asarray(test_pred, dtype=np.float64)
      elif train_actual is not None and train_pred is not None:
        actual = np.asarray(train_actual, dtype=np.float64)
        pred = np.asarray(train_pred, dtype=np.float64)
    elif use_test_predictions:
      act_parts: List[np.ndarray] = []
      prd_parts: List[np.ndarray] = []
      tr_act_arr: Optional[np.ndarray] = None
      if train_actual is not None and train_pred is not None:
        tr_act_arr = np.asarray(train_actual, dtype=np.float64)
        tr_prd_arr = np.asarray(train_pred, dtype=np.float64)
        if len(tr_act_arr) == len(tr_prd_arr) and len(tr_act_arr) > 0:
          act_parts.append(tr_act_arr)
          prd_parts.append(tr_prd_arr)
      if val_actual is not None and val_pred is not None:
        va_act_arr = np.asarray(val_actual, dtype=np.float64)
        va_prd_arr = np.asarray(val_pred, dtype=np.float64)
        if len(va_act_arr) == len(va_prd_arr) and len(va_act_arr) > 0:
          act_parts.append(va_act_arr)
          prd_parts.append(va_prd_arr)
      if test_actual is not None and test_pred is not None:
        te_act_arr = np.asarray(test_actual, dtype=np.float64)
        te_prd_arr = np.asarray(test_pred, dtype=np.float64)
        same_as_train = (
            tr_act_arr is not None
            and len(tr_act_arr) == len(te_act_arr)
            and np.allclose(tr_act_arr, te_act_arr, equal_nan=True)
        )
        if same_as_train:
          act_parts = [te_act_arr]
          prd_parts = [te_prd_arr]
        elif len(te_act_arr) == len(te_prd_arr) and len(te_act_arr) > 0:
          act_parts.append(te_act_arr)
          prd_parts.append(te_prd_arr)
      if act_parts:
        actual = np.concatenate(act_parts)
        pred = np.concatenate(prd_parts)
    else:
      if val_actual is not None and val_pred is not None:
        actual = np.asarray(val_actual, dtype=np.float64)
        pred = np.asarray(val_pred, dtype=np.float64)
      elif train_actual is not None and train_pred is not None:
        actual = np.asarray(train_actual, dtype=np.float64)
        pred = np.asarray(train_pred, dtype=np.float64)
      elif test_actual is not None and test_pred is not None:
        actual = np.asarray(test_actual, dtype=np.float64)
        pred = np.asarray(test_pred, dtype=np.float64)

    if actual is None or pred is None or len(actual) != len(pred):
      continue
    abs_err = np.abs(actual - pred)
    abs_err = abs_err[np.isfinite(abs_err)]
    if len(abs_err) >= 3:
      errors[key] = abs_err

  empty_cols = [
      "Model_Key",
      "Mean_Abs_Error",
      "Delta_MAE_vs_Best",
      "Equivalence_Margin",
      "Tier",
      "p_vs_Best",
      "Distinguishable_From_Best",
  ]
  if len(errors) < 2:
    return pd.DataFrame(columns=empty_cols)

  names = list(errors)
  lengths = {len(errors[n]) for n in names}
  if len(lengths) == 1:
    # Block-center across compounds (Randomized Complete Block Design) to
    # remove shared compound-level variance while preserving model mean diffs.
    err_matrix = np.vstack([errors[n] for n in names])
    compound_means = np.mean(err_matrix, axis=0, keepdims=True)
    grand_mean = float(np.mean(err_matrix))
    centered_matrix = err_matrix - compound_means + grand_mean
    if np.max(np.ptp(centered_matrix, axis=1)) > 1e-12:
      groups = [centered_matrix[i] for i in range(len(names))]
    else:
      groups = [errors[n] for n in names]
  else:
    groups = [errors[n] for n in names]

  if not any(np.ptp(g) > 1e-12 for g in groups):
    return pd.DataFrame(columns=empty_cols)

  result = tukey_hsd(*groups)
  pvalues = result.pvalue
  means = {n: float(np.mean(errors[n])) for n in names}

  # Greedy tiering: seed each tier with the best unassigned model, then absorb
  # every unassigned model that is NOT statistically OR practically worse.
  tiers: Dict[str, str] = {}
  unassigned = sorted(names, key=lambda n: means[n])
  tier_index = 0
  while unassigned:
    seed = unassigned[0]
    seed_pos = names.index(seed)
    label = chr(ord("A") + tier_index)
    members = [
        n
        for n in unassigned
        if n == seed
        or pvalues[seed_pos][names.index(n)] >= alpha
        or (means[n] - means[seed]) <= margin + 1e-12
    ]
    for n in members:
      tiers[n] = f"Tier {label}"
    unassigned = [n for n in unassigned if n not in members]
    tier_index += 1

  best = min(names, key=lambda n: means[n])
  best_pos = names.index(best)
  rows = []
  for n in sorted(names, key=lambda n: means[n]):
    p_vs_best = (
        float(pvalues[best_pos][names.index(n)]) if n != best else float("nan")
    )
    delta_mae = means[n] - means[best]
    rows.append({
        "Model_Key": n,
        "Mean_Abs_Error": round(means[n], 4),
        "Delta_MAE_vs_Best": round(delta_mae, 4),
        "Equivalence_Margin": round(margin, 4),
        "Tier": tiers[n],
        "p_vs_Best": None if n == best else round(p_vs_best, 4),
        "Distinguishable_From_Best": (
            None
            if n == best
            else bool(p_vs_best < alpha and delta_mae > margin + 1e-12)
        ),
    })
  return pd.DataFrame(rows)


def plot_model_coefficients(
    model_entry: Dict[str, Any],
    output_png: str,
    top_k: int = 15,
) -> None:
  """Renders a standardized regression or log-odds coefficient bar plot."""
  set_safe_plot_style()

  raw_model = model_entry["model"]
  model = unwrap_custom_estimator(raw_model)
  names = list(model_entry["feature_names"])
  if hasattr(model, "coef_"):
    coefs = np.ravel(model.coef_)
  else:
    return

  min_len = min(len(names), len(coefs))
  names = names[:min_len]
  coefs = coefs[:min_len]

  coef_df = pd.DataFrame({"Feature": names, "Coefficient": coefs})
  # Filter out anonymous circular fingerprint bit hashes - only display interpretable descriptors
  is_bit_hash = (
      coef_df["Feature"]
      .astype(str)
      .str.contains(r"^(?:FP_\d+|Bit_\d+|fp_\d+|bit_\d+)$", regex=True)
  )
  coef_df = coef_df[~is_bit_hash]
  if coef_df.empty:
    print(
        "Notice: Model features are anonymous fingerprint bits; skipping"
        f" coefficient plot for {output_png}"
    )
    return

  coef_df["AbsCoef"] = coef_df["Coefficient"].abs()
  coef_df = coef_df.sort_values(by="AbsCoef", ascending=False).head(top_k)
  coef_df = coef_df.sort_values(by="Coefficient", ascending=True)

  os.makedirs(
      os.path.dirname(os.path.abspath(output_png)) or ".", exist_ok=True
  )
  fig, ax = plt.subplots(
      figsize=(8.5, max(4.5, len(coef_df) * 0.38)),
      dpi=300,
      layout="constrained",
  )
  fig.patch.set_facecolor(PUBLICATION_PALETTE["background"])
  ax.set_facecolor(PUBLICATION_PALETTE["card"])
  colors = [
      PUBLICATION_PALETTE["success"] if c > 0 else PUBLICATION_PALETTE["danger"]
      for c in coef_df["Coefficient"]
  ]
  bars = ax.barh(
      coef_df["Feature"],
      coef_df["Coefficient"],
      color=colors,
      edgecolor="#0F172A",
      linewidth=0.8,
      height=0.6,
  )
  ax.axvline(0, color="#64748B", linestyle="--", linewidth=0.9)
  max_abs_c = max(0.2, float(coef_df["AbsCoef"].max()) * 1.28)
  ax.set_xlim(-max_abs_c, max_abs_c)
  for bar, c_val in zip(bars, coef_df["Coefficient"]):
    val = float(c_val)
    off = max_abs_c * 0.025 if val >= 0 else -max_abs_c * 0.025
    ha_c = "left" if val >= 0 else "right"
    ax.text(
        val + off,
        bar.get_y() + bar.get_height() / 2.0,
        f"{val:+.3f}",
        va="center",
        ha=ha_c,
        fontsize=8.5,
        fontweight="bold",
        color=PUBLICATION_PALETTE.get("text", "#0F172A"),
    )
  is_cls = model_entry.get("task_type") == TaskType.CLASSIFICATION
  ax.set_xlabel(
      "Standardized Log-Odds Weight (β)"
      if is_cls
      else "Standardized Regression Coefficient (β)",
      fontsize=11,
      fontweight="bold",
  )
  fset_disp = (
      f"{model_entry.get('feature_set', '')} - "
      if model_entry.get("feature_set")
      else ""
  )
  metric_disp = (
      "CV ROC-AUC ="
      f" {model_entry.get('cv_roc_auc', model_entry.get('cv_r2', 0.0)):.3f}"
      if is_cls
      else f"CV R² = {model_entry.get('cv_r2', 0.0):.3f}"
  )
  ax.set_title(
      "Standardized Feature Weights"
      f" ({fset_disp}{model_entry.get('model_name', 'model')}, {metric_disp})",
      fontsize=12,
      fontweight="bold",
      pad=10,
  )
  apply_publication_spines(ax)
  fig.savefig(output_png, dpi=300)
  plt.close(fig)
  print(f"Saved coefficient plot to {output_png}")


def _score_permutation_predictions(
    est: Any,
    x_eval: np.ndarray,
    y_eval: np.ndarray,
    *,
    input_mode: str,
    eval_smiles: Sequence[str],
    task_type: str,
) -> float:
  """Scores permuted feature matrices for `sklearn.inspection.permutation_importance`."""
  if input_mode == "smiles":
    preds, _ = predict_with_uncertainty(
        est,
        eval_smiles,
        input_mode="smiles",
        x_extra=x_eval,
        task_type=task_type,
    )
  else:
    preds, _ = predict_with_uncertainty(
        est, x_eval, input_mode="tabular", task_type=task_type
    )
  match task_type:
    case TaskType.CLASSIFICATION:
      st = safe_classification_stats(y_eval, preds)
      return st["roc_auc"] if np.isfinite(st["roc_auc"]) else -st["brier"]
    case TaskType.REGRESSION:
      y_f = np.asarray(y_eval, dtype=np.float64).reshape(-1)
      return (
          float(r2_score(y_f, preds))
          if len(y_f) >= 2 and np.ptp(y_f) > 0
          else -float(np.mean((y_f - preds) ** 2))
      )
    case _:
      raise ValueError(
          f"Unsupported task_type {task_type!r}; expected"
          f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
      )


def compute_feature_attribution(model_entry: Dict[str, Any]) -> pd.DataFrame:
  """Computes per-feature attribution using the method appropriate to the model.

  Linear models expose standardized coefficients directly; tree ensembles
  expose mean decrease in impurity; everything else (SVR/SVC with RBF kernels,
  Gaussian Processes, custom estimators, TabFM) uses permutation importance
  measured against the training partition.

  Args:
    model_entry: an entry from ``run_congeneric_benchmark``'s second return
      value.

  Returns:
    A DataFrame with columns ``Feature``, ``Importance`` and ``Signed``,
    sorted by descending absolute importance. ``Signed`` is True only for
    coefficient-based attribution, where the sign is meaningful. Empty if
    attribution could not be computed.
  """
  model = model_entry.get("model")
  names = list(model_entry.get("feature_names") or [])
  if model is None or not names:
    return pd.DataFrame(columns=["Feature", "Importance", "Signed"])

  # Unwrap ONLY our own wrappers (PortableCustomEstimator / BoundedRegressor).
  # sklearn ensembles (RandomForestRegressor, GradientBoostingRegressor) also
  # expose `.estimator` for their unfitted base learner prototype.
  inner = unwrap_custom_estimator(model)
  input_mode = model_entry.get("input_mode") or "tabular"
  task_type = model_entry.get("task_type") or TaskType.REGRESSION

  values = None
  signed = False
  method = ""
  if input_mode == "tabular" and hasattr(inner, "coef_"):
    values = np.ravel(inner.coef_)
    signed = True
    method = "standardized coefficient"
  elif input_mode == "tabular" and hasattr(inner, "feature_importances_"):
    values = np.ravel(inner.feature_importances_)
    method = "mean decrease in impurity"
  else:
    # Permutation importance for kernel, Gaussian Process, foundation, or
    # hybrid SMILES+extra_cols models. Prefer held-out val/test rows when >= 10
    # compounds exist, and cap evaluation rows at 500 for large-N speed.
    try:
      prep = model_entry.get("preprocessor")
      use_prep = model_entry.get("preprocess_enabled", True)
      cols = model_entry.get("feature_cols")
      if (prep is None and use_prep) or not cols:
        return pd.DataFrame(columns=["Feature", "Importance", "Signed"])

      eval_df = None
      y = None
      if not model_entry.get("is_nested", False):
        for cand_df, cand_y in (
            (model_entry.get("val_df"), model_entry.get("y_val_actual")),
            (model_entry.get("test_df"), model_entry.get("y_test_actual")),
        ):
          if (
              cand_df is not None
              and cand_y is not None
              and len(cand_df) >= _PERM_IMPORTANCE_MIN_HOLDOUT
              and len(cand_df) == len(cand_y)
          ):
            eval_df = cand_df
            y = cand_y
            break
      if eval_df is None or y is None:
        eval_df = model_entry.get("train_df")
        y = model_entry.get("y_train_actual")

      if eval_df is None or y is None:
        return pd.DataFrame(columns=["Feature", "Importance", "Signed"])
      usable = [c for c in cols if c in eval_df.columns]
      if not usable:
        return pd.DataFrame(columns=["Feature", "Importance", "Signed"])
      x_raw = eval_df[usable].values.astype(np.float64)
      x_s = (
          prep.transform(x_raw)
          if prep is not None
          else np.where(np.isinf(x_raw), np.nan, x_raw)
      )
      y_arr_eval = np.asarray(y, dtype=np.float64)
      smi_col = model_entry.get("smiles_col")
      if input_mode == "smiles" and smi_col and smi_col in eval_df.columns:
        eval_smiles = eval_df[smi_col].astype(str).tolist()
      else:
        eval_smiles = list(model_entry.get("training_smiles") or [])

      if len(x_s) > _PERM_IMPORTANCE_MAX_ROWS:
        rng = np.random.default_rng(_DEFAULT_MODEL_SEED)
        sub_idx = np.sort(
            rng.choice(len(x_s), size=_PERM_IMPORTANCE_MAX_ROWS, replace=False)
        )
        x_s = x_s[sub_idx]
        y_arr_eval = y_arr_eval[sub_idx]
        if len(eval_smiles) >= int(sub_idx[-1]) + 1:
          eval_smiles = [eval_smiles[int(i)] for i in sub_idx]

      if input_mode == "smiles" and len(eval_smiles) != len(x_s):
        return pd.DataFrame(columns=["Feature", "Importance", "Signed"])

      scorer = functools.partial(
          _score_permutation_predictions,
          input_mode=input_mode,
          eval_smiles=eval_smiles,
          task_type=task_type,
      )
      result = permutation_importance(
          model,
          x_s,
          y_arr_eval,
          n_repeats=_PERM_IMPORTANCE_REPEATS,
          random_state=_DEFAULT_MODEL_SEED,
          scoring=scorer,
      )
      values = np.ravel(result.importances_mean)
      method = "permutation importance"
    except Exception as exc:
      # Reported to stderr below; never silently dropped.
      print(
          "Note: could not compute feature attribution for "
          f"{type(inner).__name__} ({type(exc).__name__}: {exc}).",
          file=sys.stderr,
      )
      return pd.DataFrame(columns=["Feature", "Importance", "Signed"])

  n = min(len(names), len(values))
  out = pd.DataFrame({
      "Feature": names[:n],
      "Importance": values[:n],
      "Signed": signed,
  })
  # Filter out uninterpretable anonymous circular fingerprint bit hashes
  is_bit_hash = (
      out["Feature"]
      .astype(str)
      .str.contains(r"^(?:FP_\d+|Bit_\d+|fp_\d+|bit_\d+)$", regex=True)
  )
  out = out[~is_bit_hash]
  out.attrs["method"] = method
  return out.reindex(out["Importance"].abs().sort_values(ascending=False).index)


def plot_feature_importance(
    model_entry: Dict[str, Any],
    output_png: str,
    target_name: str = "",
    top_k: int = 20,
) -> bool:
  """Renders a feature attribution bar plot.

  Args:
    model_entry: entry from ``run_congeneric_benchmark``.
    output_png: destination PNG path.
    target_name: endpoint name, used in the title.
    top_k: number of features to show.

  Returns:
    True if a plot was written.
  """
  attrib = compute_feature_attribution(model_entry)
  if attrib.empty:
    return False

  # Double check no anonymous bit hashes slip through
  is_bit = (
      attrib["Feature"]
      .astype(str)
      .str.contains(r"^(?:FP_\d+|Bit_\d+|fp_\d+|bit_\d+)$", regex=True)
  )
  attrib = attrib[~is_bit]
  if attrib.empty:
    return False

  set_safe_plot_style()

  method = attrib.attrs.get("method", "importance")
  top = attrib.head(top_k).sort_values(by="Importance", ascending=True)
  is_signed = bool(top["Signed"].iloc[0]) if len(top) else False

  os.makedirs(
      os.path.dirname(os.path.abspath(output_png)) or ".", exist_ok=True
  )
  fig, ax = plt.subplots(
      figsize=(8, max(4.5, len(top) * 0.35)), dpi=300, layout="constrained"
  )
  fig.patch.set_facecolor(PUBLICATION_PALETTE["background"])
  ax.set_facecolor(PUBLICATION_PALETTE["card"])
  if is_signed:
    colors = [
        PUBLICATION_PALETTE["success"]
        if c > 0
        else PUBLICATION_PALETTE["danger"]
        for c in top["Importance"]
    ]
  else:
    colors = [PUBLICATION_PALETTE["primary"]] * len(top)
  ax.barh(
      top["Feature"],
      top["Importance"],
      color=colors,
      edgecolor="#0F172A",
      height=0.6,
  )
  ax.axvline(0, color="#64748B", linestyle="--", linewidth=0.8)
  ax.set_xlabel(method.title(), fontsize=11, fontweight="bold")
  title_target = f"{target_name}: " if target_name else ""
  fset_disp = (
      f"{model_entry.get('feature_set', '')} - "
      if model_entry.get("feature_set")
      else ""
  )
  ax.set_title(
      f"{title_target}Feature Attribution"
      f" ({fset_disp}{model_entry.get('model_name', 'model')}, {method})",
      fontsize=12,
      fontweight="bold",
      pad=10,
  )
  apply_publication_spines(ax)
  fig.savefig(output_png, dpi=300)
  plt.close(fig)
  print(f"Saved feature attribution plot to {output_png}")
  print(f"![Feature Attribution]({output_png})")
  return True


P_SCALE_TARGET_TOKENS = ("pki", "pic50", "pkd", "pec50", "pchembl")

# A p-scale affinity is a negative log molar concentration. Anything a real
# assay can report sits inside this window; values outside it mean the endpoint
# is on some other scale despite its name, and clamping would corrupt it.
P_SCALE_PLAUSIBLE_RANGE = (0.0, 15.0)


def infer_is_p_scale(target_name: str, y_values: Optional[np.ndarray]) -> bool:
  """Decides whether an endpoint is a p-scale affinity.

  ``predict_potency.py`` clamps p-scale predictions to the thermodynamic
  window, which is right for pKi and destructive for, say, a nanomolar IC50.
  It can only guess from the target's *name*; the producer can also look at
  the training values, so the decision is made here and stored in the bundle.

  Args:
    target_name: endpoint column name.
    y_values: observed training values, if available.

  Returns:
    True only if the name looks like a p-scale AND the observed values are
    consistent with one. A name-only match on out-of-range data is treated as
    a mislabelled endpoint and reported.
  """
  name_says_p = any(
      tok in str(target_name).lower() for tok in P_SCALE_TARGET_TOKENS
  )
  if not name_says_p:
    return False
  if y_values is None or len(y_values) == 0:
    return True
  lo, hi = float(np.nanmin(y_values)), float(np.nanmax(y_values))
  if lo < P_SCALE_PLAUSIBLE_RANGE[0] or hi > P_SCALE_PLAUSIBLE_RANGE[1]:
    print(
        f"WARNING: target '{target_name}' is named like a p-scale affinity but"
        f" its training values span [{lo:.3g}, {hi:.3g}], outside the plausible"
        f" p-scale range {P_SCALE_PLAUSIBLE_RANGE}. Recording is_p_scale=False"
        " so inference does not clamp predictions to [0, 15].",
        file=sys.stderr,
    )
    return False
  return True


def build_model_bundle(
    model_entry: Dict[str, Any],
    target_name: str,
    model: Any = None,
    preprocessor: Any = None,
    training_smiles: Optional[List[str]] = None,
    n_samples: Optional[int] = None,
    y_values: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
  """Assembles a self-contained inference bundle.

  The schema is the contract consumed by ``predict_potency.py``; changing a
  key here breaks inference.

  Args:
    model_entry: benchmark entry supplying metadata and default estimators.
    target_name: endpoint name.
    model: override estimator (used for the max-data refit).
    preprocessor: override preprocessor (used for the max-data refit).
    training_smiles: override training SMILES for applicability domain.
    n_samples: override training row count.
    y_values: override observed training values, used for the training range and
      the p-scale decision.

  Returns:
    The bundle dict.
  """
  use_prep = model_entry.get("preprocess_enabled", True)
  prep = (
      preprocessor
      if preprocessor is not None
      else (model_entry.get("preprocessor") if use_prep else None)
  )
  cols = list(model_entry.get("feature_cols") or [])
  kept = (
      prep.get_feature_names(cols)
      if prep is not None
      else list(model_entry.get("feature_names") or [])
  )
  smiles = (
      training_smiles
      if training_smiles is not None
      else list(model_entry.get("training_smiles") or [])
  )

  task_type = str(model_entry.get("task_type") or TaskType.REGRESSION)
  input_mode = str(model_entry.get("input_mode") or "tabular")
  raw_labels = model_entry.get("class_labels")
  class_labels = list(raw_labels) if raw_labels is not None else None

  # y_train_actual is a numpy array: `or []` would raise on ambiguous truth.
  y_obs = (
      y_values if y_values is not None else model_entry.get("y_train_actual")
  )
  y_arr = None if y_obs is None else np.asarray(y_obs, dtype=np.float64)

  if n_samples is not None:
    n_obs = int(n_samples)
  else:
    n_obs = 0 if y_arr is None else int(len(y_arr))

  raw_model = model if model is not None else model_entry.get("model")
  spec = model_entry.get("custom_spec")
  spec_source = spec.source_module_path if spec is not None else None
  portable_model = (
      maybe_wrap_portable(raw_model, spec_source)
      if raw_model is not None
      else None
  )

  training_range = None
  match task_type:
    case TaskType.CLASSIFICATION:
      is_p_scale = False
      training_stats = {
          "n_samples": n_obs,
          "cv_r2": model_entry.get("cv_r2"),
          "test_r2": model_entry.get("test_r2"),
          "cv_roc_auc": model_entry.get("cv_roc_auc"),
          "test_roc_auc": model_entry.get("test_roc_auc"),
      }
    case TaskType.REGRESSION:
      is_p_scale = infer_is_p_scale(target_name, y_arr)
      if y_arr is not None and len(y_arr) and np.isfinite(y_arr).any():
        training_range = [float(np.nanmin(y_arr)), float(np.nanmax(y_arr))]
      training_stats = {
          "n_samples": n_obs,
          "cv_r2": model_entry.get("cv_r2"),
          "test_r2": model_entry.get("test_r2"),
      }
    case _:
      raise ValueError(
          f"Unsupported task_type {task_type!r}; expected"
          f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
      )

  raw_fcfg = model_entry.get("featurizer_config")
  fcfg = raw_fcfg if isinstance(raw_fcfg, dict) else {}
  inferred_fp_bits = sum(bool(re.match(r"^FP_\d+$", str(c))) for c in cols)
  featurizer_config = {
      "fp_bits": int(
          fcfg.get("fp_bits", inferred_fp_bits or DEFAULT_MORGAN_FP_BITS)
      ),
      "fp_radius": int(fcfg.get("fp_radius", DEFAULT_MORGAN_FP_RADIUS)),
      "fp_chirality": bool(fcfg.get("fp_chirality", False)),
      "fp_counts": bool(fcfg.get("fp_counts", False)),
      "compute_3d": bool(
          fcfg.get(
              "compute_3d",
              "3D" in str(model_entry.get("feature_set", ""))
              or any(c in cols for c in SHAPE_3D_DESCRIPTOR_COLS),
          )
      ),
  }

  return {
      "model": portable_model,
      "preprocessor": prep,
      "feature_set": model_entry.get("feature_set", "2D Descriptors"),
      "feature_cols": cols,
      "kept_feature_names": kept,
      "featurizer_config": featurizer_config,
      "target": target_name,
      "model_name": model_entry.get("model_name", ""),
      "task_type": task_type,
      "input_mode": input_mode,
      "class_labels": class_labels,
      "is_fingerprint": bool(model_entry.get("is_fingerprint", False)),
      "is_p_scale": is_p_scale,
      "training_range": training_range,
      "training_stats": training_stats,
      "training_smiles": smiles,
      "training_fp_bytes": _pack_ad_fingerprints(smiles),
  }


def retrain_on_all_data(
    model_entry: Dict[str, Any],
    target_col: str,
    include_tabfm: bool = False,
    tabfm_base_model: Any = None,
    tabfm_estimators: int = 4,
    censored_policy: str = "bound",
    n_jobs: Optional[int] = None,
    *,
    custom_models: Optional[Sequence[CustomModelSpec]] = None,
    include_default_models: bool = True,
) -> Optional[Dict[str, Any]]:
  """Refits the winning architecture on 100% of the labeled data.

  Model selection needs a held-out partition, but once the architecture is
  chosen there is no reason to throw the validation and test rows away. This
  fits a fresh preprocessor and a fresh instance of the same architecture on
  `train + val + test` combined.

  Args:
    model_entry: the winning benchmark entry.
    target_col: endpoint column name.
    include_tabfm: whether TabFM is among the candidates.
    tabfm_base_model: preloaded TabFM base model.
    tabfm_estimators: TabFM permutation passes.
    censored_policy: policy (`"bound"`, `"error"`, or `"drop"`) for censored
      target strings.
    n_jobs: number of parallel worker threads (`None` defaults to `min(4,
      cpu_count)`).
    custom_models: optional custom model specifications.
    include_default_models: whether default tabular models are included.

  Returns:
    ``{"model", "preprocessor", "n_samples", "training_smiles", "y_values"}``,
    or None if retraining was not possible.
  """
  train_df = model_entry.get("train_df")
  val_df = model_entry.get("val_df")
  test_df = model_entry.get("test_df")
  cols = list(model_entry.get("feature_cols") or [])
  m_name = model_entry.get("model_name")
  input_mode = str(model_entry.get("input_mode") or "tabular")
  task_type = str(model_entry.get("task_type") or TaskType.REGRESSION)
  use_prep = bool(model_entry.get("preprocess_enabled", True))
  if train_df is None or not m_name:
    return None
  if input_mode == "tabular" and not cols:
    return None
  if target_col not in train_df.columns:
    return None

  # A nested-CV run has no separate test frame: every row is already in train_df.
  if model_entry.get("is_nested"):
    frames = [train_df]
  else:
    frames = [
        f for f in (train_df, val_df, test_df) if f is not None and len(f) > 0
    ]
  full_df = (
      pd.concat(frames, ignore_index=True) if len(frames) > 1 else train_df
  )
  match task_type:
    case TaskType.CLASSIFICATION:
      stored_labels = model_entry.get("class_labels")
      if stored_labels is not None:
        y_parsed, keep_mask = encode_classification_targets(
            full_df[target_col], stored_labels, target_col=target_col
        )
      else:
        y_parsed, keep_mask, _ = parse_classification_target_series(
            full_df[target_col], target_col=target_col
        )
    case TaskType.REGRESSION:
      y_parsed, keep_mask = parse_target_series(
          full_df[target_col],
          target_col=target_col,
          censored_policy=censored_policy,
      )
    case _:
      raise ValueError(
          f"Unsupported task_type {task_type!r}; expected"
          f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
      )
  full_df = full_df.loc[keep_mask].copy().reset_index(drop=True)
  y = y_parsed[keep_mask]
  if len(y) < 3:
    return None
  if task_type == TaskType.CLASSIFICATION and len(np.unique(y)) < 2:
    return None

  smiles_candidates = [
      c
      for c in (
          model_entry.get("smiles_col"),
          "Clean_SMILES",
          "SMILES",
          "canonical_smiles",
          "smiles",
          "Smiles",
      )
      if c
  ]
  smi_col = next((c for c in smiles_candidates if c in full_df.columns), None)
  smiles = full_df[smi_col].astype(str).tolist() if smi_col else []
  if input_mode == "smiles" and not smiles:
    return None

  is_p_scale = (
      False
      if task_type == TaskType.CLASSIFICATION
      else infer_is_p_scale(target_col, y)
  )
  resolved_jobs = _resolve_n_jobs(n_jobs)
  max_gp_samples = int(
      model_entry.get("max_gp_samples", DEFAULT_MAX_GP_SAMPLES)
  )
  max_svr_samples = int(
      model_entry.get("max_svr_samples", DEFAULT_MAX_SVR_SAMPLES)
  )
  model_capacity = str(model_entry.get("model_capacity") or "small")
  include_gp = bool(model_entry.get("include_gp", False))
  best_params = model_entry.get("best_params")

  spec = model_entry.get("custom_spec")
  if spec is None and custom_models:
    spec = next(
        (
            s
            for s in custom_models
            if s.name == m_name
            and s.input_mode == input_mode
            and s.matches_task(task_type)
        ),
        None,
    )

  fold_jobs = resolved_jobs
  if spec is not None:
    fold_jobs = resolved_jobs if spec.effective_n_jobs_safe else 1
    model = _instantiate_spec_estimator(
        spec,
        is_p_scale=is_p_scale,
        task_type=task_type,
        n_jobs=fold_jobs,
        warn_n_jobs=(
            n_jobs is not None
            and model_entry.get("checked_resolved_jobs") != resolved_jobs
        ),
        requested_n_jobs=resolved_jobs,
    )
    if len(y) > max_gp_samples and is_gaussian_process_estimator(model):
      return None
  else:
    candidates = build_candidate_models(
        n_train=len(y),
        include_tabfm=include_tabfm,
        tabfm_base_model=tabfm_base_model,
        tabfm_estimators=tabfm_estimators,
        is_p_scale=is_p_scale,
        n_jobs=resolved_jobs,
        task_type=task_type,
        include_default_models=include_default_models,
        custom_models=custom_models,
        feature_set_name=model_entry.get("feature_set"),
        selected_models=[m_name],
        warn_n_jobs=False,
        model_capacity=model_capacity,
        include_gp=include_gp,
        max_gp_samples=max_gp_samples,
        max_svr_samples=max_svr_samples,
    )
    model = candidates.get(m_name)
    if model is None:
      return None

  prep: Optional[LeakageFreePreprocessor] = None
  if input_mode == "smiles":
    x_ext: Optional[np.ndarray] = None
    if cols:
      if any(c not in full_df.columns for c in cols):
        return None
      x_ext_raw = full_df[cols].values.astype(np.float64)
      if use_prep:
        prep = LeakageFreePreprocessor(variance_threshold=0.01)
        x_ext = prep.fit_transform(x_ext_raw)
      else:
        x_ext = np.where(np.isinf(x_ext_raw), np.nan, x_ext_raw)
    if (
        spec is not None
        and spec.param_grid
        and not (model_entry.get("has_val") and best_params)
    ):
      smi_builder = functools.partial(
          _instantiate_spec_estimator,
          spec,
          is_p_scale=is_p_scale,
          task_type=task_type,
          n_jobs=fold_jobs,
          warn_n_jobs=False,
      )
      model, _ = tune_smiles_model(
          smi_builder,
          spec.param_grid,
          smiles,
          y,
          x_extra=x_ext,
          task_type=task_type,
          source_module_path=spec.source_module_path,
      )
    else:
      if best_params:
        _apply_estimator_params(model, best_params)
      fit_model_unified(
          model,
          smiles,
          y,
          input_mode="smiles",
          x_extra=x_ext,
          task_type=task_type,
      )
  else:
    usable = [c for c in cols if c in full_df.columns]
    if not usable:
      return None
    x_raw = full_df[usable].values.astype(np.float64)
    if use_prep:
      prep = LeakageFreePreprocessor(variance_threshold=0.01)
      x_s = prep.fit_transform(x_raw)
    else:
      x_s = np.where(np.isinf(x_raw), np.nan, x_raw)
    if (
        spec is not None
        and spec.param_grid
        and not (model_entry.get("has_val") and best_params)
    ):
      model, _ = tune_tabular_classifier_or_custom(
          model,
          spec.param_grid,
          x_s,
          y,
          task_type=task_type,
          n_jobs=fold_jobs,
          source_module_path=spec.source_module_path,
      )
    else:
      if best_params:
        _apply_estimator_params(model, best_params)
      fit_model_unified(
          model,
          x_s,
          y,
          input_mode="tabular",
          task_type=task_type,
      )

  return {
      "model": model,
      "preprocessor": prep,
      "n_samples": len(y),
      "training_smiles": smiles,
      "y_values": y,
  }


def _ensure_portable_pickling() -> None:
  """Makes bundles loadable by any consumer, not just this script.

  When this file runs as a script its classes carry ``__module__ ==
  "__main__"``, so pickle records them as ``__main__.BoundedRegressor``. A
  plain ``joblib.load`` in a different process then fails with
  ``AttributeError: Can't get attribute 'BoundedRegressor'``. Re-pointing the
  classes at a real, importable module name -- and registering that name in
  ``sys.modules`` so the running process can still resolve them -- makes the
  written bundle portable.
  """
  module_name = "congeneric_series_ml"
  this_module = sys.modules.get(__name__)
  if module_name not in sys.modules and this_module is not None:
    sys.modules[module_name] = this_module
  for cls in (BoundedRegressor, LeakageFreePreprocessor):
    if cls.__module__ == "__main__":
      cls.__module__ = module_name


def save_model_bundles(
    model_entry: Dict[str, Any],
    target_col: str,
    model_dir: str,
    include_tabfm: bool = False,
    tabfm_base_model: Any = None,
    tabfm_estimators: int = 4,
    censored_policy: str = "bound",
    n_jobs: Optional[int] = None,
    *,
    custom_models: Optional[Sequence[CustomModelSpec]] = None,
    include_default_models: bool = True,
) -> Dict[str, str]:
  """Writes the benchmark and production model bundles to `model_dir`.

  Args:
    model_entry: the winning benchmark entry.
    target_col: endpoint name, used in the filenames.
    model_dir: destination directory, created if absent.
    include_tabfm: whether TabFM is among the candidates.
    tabfm_base_model: preloaded TabFM base model.
    tabfm_estimators: TabFM permutation passes.
    censored_policy: policy (`"bound"`, `"error"`, or `"drop"`) for censored
      target strings.
    n_jobs: number of parallel worker threads (`None` defaults to `min(4,
      cpu_count)`).
    custom_models: optional custom model specifications.
    include_default_models: whether default tabular models are included.

  Returns:
    Mapping of bundle kind (``best_cv`` / ``maxdata``) to written path.
  """
  _ensure_portable_pickling()
  is_file_target = str(model_dir).endswith((".joblib", ".pkl"))
  target_dir = (
      os.path.dirname(os.path.abspath(model_dir)) or "."
      if is_file_target
      else os.path.abspath(model_dir)
  )
  os.makedirs(target_dir, exist_ok=True)
  safe_target = "".join(
      c if (c.isalnum() or c in "-_") else "_" for c in str(target_col)
  )
  written: Dict[str, str] = {}

  cv_bundle = build_model_bundle(model_entry, target_col)
  cv_path = os.path.join(target_dir, f"{safe_target}_best_cv_model.joblib")
  joblib.dump(cv_bundle, cv_path)
  written["best_cv"] = cv_path
  print(f"Saved benchmark model bundle to: {cv_path}")

  refit = retrain_on_all_data(
      model_entry,
      target_col,
      include_tabfm=include_tabfm,
      tabfm_base_model=tabfm_base_model,
      tabfm_estimators=tabfm_estimators,
      censored_policy=censored_policy,
      n_jobs=n_jobs,
      custom_models=custom_models,
      include_default_models=include_default_models,
  )
  if refit is None:
    if is_file_target:
      joblib.dump(cv_bundle, os.path.abspath(model_dir))
      written["explicit_file"] = os.path.abspath(model_dir)
    print(
        f"WARNING: could not retrain '{model_entry.get('model_name')}' on the "
        f"full dataset for target '{target_col}'; no "
        f"{safe_target}_maxdata_model.joblib was written. Use "
        f"{os.path.basename(cv_path)} for inference instead.",
        file=sys.stderr,
    )
    return written

  max_bundle = build_model_bundle(
      model_entry,
      target_col,
      model=refit["model"],
      preprocessor=refit["preprocessor"],
      training_smiles=refit["training_smiles"],
      n_samples=refit["n_samples"],
      y_values=refit["y_values"],
  )
  max_path = os.path.join(target_dir, f"{safe_target}_maxdata_model.joblib")
  joblib.dump(max_bundle, max_path)
  written["maxdata"] = max_path
  if is_file_target:
    joblib.dump(max_bundle, os.path.abspath(model_dir))
    written["explicit_file"] = os.path.abspath(model_dir)
  print(
      f"Saved production max-data model bundle to: {max_path} "
      f"(retrained on {refit['n_samples']} compounds)"
  )
  return written


def _build_pred_row(
    frame: pd.DataFrame | None,
    row_idx: int,
    default_id: str,
    split_label: str,
    actual_val: Any,
    pred_val: float,
    *,
    target_col: str,
    resolved_task: str,
    best_row: pd.Series,
    id_cands: Sequence[str],
    smi_cands: Sequence[str | None],
    cls_labels: Sequence[Any] | None = None,
    std_val: float | None = None,
    include_summary_metrics: bool = True,
) -> dict[str, Any]:
  """Formats one evaluated or prospective compound prediction record."""
  row_cid = None
  row_smi = ""
  if frame is not None and row_idx < len(frame):
    row_obj = frame.iloc[row_idx]
    for c_cand in id_cands:
      if c_cand and c_cand in frame.columns and pd.notna(row_obj[c_cand]):
        row_cid = row_obj[c_cand]
        break
    for s_cand in smi_cands:
      if s_cand and s_cand in frame.columns and pd.notna(row_obj[s_cand]):
        row_smi = row_obj[s_cand]
        break
  if row_cid is None:
    row_cid = default_id
  pred_f = float(pred_val)
  act_f = (
      float(actual_val)
      if actual_val is not None and pd.notna(actual_val)
      else np.nan
  )
  resid_f = float(act_f - pred_f) if np.isfinite(act_f) else np.nan
  rec: Dict[str, Any] = {
      "Compound_ID": str(row_cid),
      "compound_id": str(row_cid),
      "SMILES": str(row_smi),
      "canonical_smiles": str(row_smi),
      "Target": target_col,
      "Split": split_label,
      "Actual": act_f,
      "Prediction": pred_f,
      "Predicted": pred_f,
      "Residual": resid_f,
  }
  match resolved_task:
    case TaskType.CLASSIFICATION:
      rec["Predicted_Prob"] = pred_f
      if cls_labels is not None and len(cls_labels) == 2:
        rec["Predicted_Class"] = (
            cls_labels[1] if pred_f >= 0.5 else cls_labels[0]
        )
    case TaskType.REGRESSION:
      rec["Predicted_pKi"] = pred_f
    case _:
      raise ValueError(
          f"Unsupported resolved_task {resolved_task!r}; expected"
          f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
      )
  if std_val is not None and np.isfinite(std_val):
    rec["Prediction_Std"] = float(std_val)
  rec["Best_Model"] = best_row["Model"]
  rec["Best_Feature_Set"] = best_row["Feature_Set"]
  if include_summary_metrics:
    for col in _SUMMARY_PRED_METRIC_COLS:
      if col in best_row.index:
        rec[col] = best_row[col]
  return rec


def _collect_best_model_split_predictions(
    best_entry: dict[str, Any],
    *,
    target_col: str,
    resolved_task: str,
    best_row: pd.Series,
    id_cands: Sequence[str],
    smi_cands: Sequence[str | None],
    cls_labels: Sequence[Any] | None,
) -> list[dict[str, Any]]:
  """Collects train CV and holdout/nested test prediction records for `best_entry`."""
  pred_rows: List[Dict[str, Any]] = []
  cv_stds = best_entry.get("y_train_cv_std")
  te_stds = best_entry.get("y_test_std")
  if best_entry.get("is_nested"):
    tr_df = best_entry.get("train_df")
    for i, (act, cv_p, te_p) in enumerate(
        zip(
            best_entry["y_train_actual"],
            best_entry["y_train_cv_pred"],
            best_entry["y_test_pred"],
            strict=True,
        )
    ):
      cv_std_i = (
          float(cv_stds[i])
          if cv_stds is not None and i < len(cv_stds)
          else None
      )
      te_std_i = (
          float(te_stds[i])
          if te_stds is not None and i < len(te_stds)
          else None
      )
      pred_rows.append(
          _build_pred_row(
              tr_df,
              i,
              f"CMPD_{i+1:04d}",
              "train",
              act,
              float(cv_p),
              target_col=target_col,
              resolved_task=resolved_task,
              best_row=best_row,
              id_cands=id_cands,
              smi_cands=smi_cands,
              cls_labels=cls_labels,
              std_val=cv_std_i,
          )
      )
      pred_rows.append(
          _build_pred_row(
              tr_df,
              i,
              f"CMPD_{i+1:04d}",
              "test",
              act,
              float(te_p),
              target_col=target_col,
              resolved_task=resolved_task,
              best_row=best_row,
              id_cands=id_cands,
              smi_cands=smi_cands,
              cls_labels=cls_labels,
              std_val=te_std_i,
          )
      )
    return pred_rows

  tr_df = best_entry.get("train_df")
  va_df = best_entry.get("val_df")
  te_df = best_entry.get("test_df")
  va_stds = best_entry.get("y_val_std")
  if best_entry.get("y_train_cv_pred") is not None:
    for i, (act, pred) in enumerate(
        zip(
            best_entry["y_train_actual"],
            best_entry["y_train_cv_pred"],
            strict=True,
        )
    ):
      cv_std_i = (
          float(cv_stds[i])
          if cv_stds is not None and i < len(cv_stds)
          else None
      )
      pred_rows.append(
          _build_pred_row(
              tr_df,
              i,
              f"CMPD_{i+1:04d}",
              "train",
              act,
              float(pred),
              target_col=target_col,
              resolved_task=resolved_task,
              best_row=best_row,
              id_cands=id_cands,
              smi_cands=smi_cands,
              cls_labels=cls_labels,
              std_val=cv_std_i,
          )
      )

  if (
      best_entry.get("has_val")
      and best_entry.get("y_val_actual") is not None
      and best_entry.get("y_val_pred") is not None
  ):
    for i, (act, pred) in enumerate(
        zip(best_entry["y_val_actual"], best_entry["y_val_pred"], strict=True)
    ):
      va_std_i = (
          float(va_stds[i])
          if va_stds is not None and i < len(va_stds)
          else None
      )
      pred_rows.append(
          _build_pred_row(
              va_df,
              i,
              f"CMPD_VAL_{i+1:04d}",
              "val",
              act,
              float(pred),
              target_col=target_col,
              resolved_task=resolved_task,
              best_row=best_row,
              id_cands=id_cands,
              smi_cands=smi_cands,
              cls_labels=cls_labels,
              std_val=va_std_i,
          )
      )

  if best_entry.get("has_test") and best_entry["y_test_actual"] is not None:
    for i, (act, pred) in enumerate(
        zip(best_entry["y_test_actual"], best_entry["y_test_pred"], strict=True)
    ):
      te_std_i = (
          float(te_stds[i])
          if te_stds is not None and i < len(te_stds)
          else None
      )
      pred_rows.append(
          _build_pred_row(
              te_df,
              i,
              f"CMPD_TEST_{i+1:04d}",
              "test",
              act,
              float(pred),
              target_col=target_col,
              resolved_task=resolved_task,
              best_row=best_row,
              id_cands=id_cands,
              smi_cands=smi_cands,
              cls_labels=cls_labels,
              std_val=te_std_i,
          )
      )
  return pred_rows


def _score_prospective_unlabeled_rows(
    unlabeled_df: pd.DataFrame,
    best_entry: dict[str, Any],
    *,
    target_col: str,
    resolved_task: str,
    actual_smiles_col: str,
    best_row: pd.Series,
    id_cands: Sequence[str],
    smi_cands: Sequence[str | None],
    cls_labels: Sequence[Any] | None,
) -> list[dict[str, Any]]:
  """Scores unlabeled rows missing `target_col` and prints top prospective candidates."""
  if unlabeled_df.empty or best_entry.get("model") is None:
    return []

  b_mode = best_entry.get("input_mode", "tabular")
  b_prep = best_entry.get("preprocessor")
  b_use_prep = best_entry.get("preprocess_enabled", True)
  f_cols = list(best_entry.get("feature_cols") or [])
  y_unlab_pred: Optional[np.ndarray] = None
  y_unlab_std: Optional[np.ndarray] = None

  if b_mode == "smiles":
    smi_unlab = unlabeled_df[actual_smiles_col].astype(str).tolist()
    ext_unlab = None
    if f_cols:
      if not all(c in unlabeled_df.columns for c in f_cols):
        return []
      x_ext_u = unlabeled_df[f_cols].values.astype(np.float64)
      ext_unlab = (
          b_prep.transform(x_ext_u)
          if b_prep is not None
          else np.where(np.isinf(x_ext_u), np.nan, x_ext_u)
      )
    y_unlab_pred, y_unlab_std = predict_with_uncertainty(
        best_entry["model"],
        smi_unlab,
        input_mode="smiles",
        x_extra=ext_unlab,
        task_type=resolved_task,
    )
  elif f_cols and all(c in unlabeled_df.columns for c in f_cols):
    if b_prep is not None or not b_use_prep:
      x_unlab_raw = unlabeled_df[f_cols].values.astype(np.float64)
      x_unlab_proc = (
          b_prep.transform(x_unlab_raw)
          if b_prep is not None
          else np.where(np.isinf(x_unlab_raw), np.nan, x_unlab_raw)
      )
      y_unlab_pred, y_unlab_std = predict_with_uncertainty(
          best_entry["model"],
          x_unlab_proc,
          input_mode="tabular",
          task_type=resolved_task,
      )

  if y_unlab_pred is None:
    return []

  print(
      f"  [+] Scored {len(unlabeled_df)} unlabeled/patent compounds"
      f" prospectively for {target_col}."
  )
  prosp_rows: List[Dict[str, Any]] = []
  for i, pred_val in enumerate(y_unlab_pred):
    u_std_i = (
        float(y_unlab_std[i])
        if y_unlab_std is not None and i < len(y_unlab_std)
        else None
    )
    prosp_rows.append(
        _build_pred_row(
            unlabeled_df,
            i,
            f"CMPD_UNLAB_{i+1:04d}",
            "prospective_unlabeled",
            np.nan,
            float(pred_val),
            target_col=target_col,
            resolved_task=resolved_task,
            best_row=best_row,
            id_cands=id_cands,
            smi_cands=smi_cands,
            cls_labels=cls_labels,
            std_val=u_std_i,
            include_summary_metrics=False,
        )
    )
  if prosp_rows:
    prosp_disp_df = pd.DataFrame(prosp_rows).sort_values(
        by="Predicted", ascending=False
    )
    print(
        "\n=== TOP PROSPECTIVE UNLABELED CANDIDATES SCORED FOR"
        f" {target_col} ==="
    )
    print(
        f"| Rank | Compound ID | Predicted {target_col} | Model | Canonical"
        " SMILES |"
    )
    print("| :--- | :--- | :--- | :--- | :--- |")
    for rk, (_, pr) in enumerate(prosp_disp_df.head(10).iterrows(), 1):
      smi_short = str(pr["canonical_smiles"])
      if len(smi_short) > 48:
        smi_short = smi_short[:45] + "..."
      print(
          f"| {rk} | {pr['Compound_ID']} | {pr['Predicted']:.3f} |"
          f" {pr['Best_Model']} | `{smi_short}` |"
      )
  return prosp_rows


def _render_classification_roc_pr(
    cls_pred_df: pd.DataFrame, out_png: str
) -> None:
  """Renders side-by-side ROC and Precision-Recall curves for classification targets."""
  set_safe_plot_style()
  os.makedirs(os.path.dirname(os.path.abspath(out_png)) or ".", exist_ok=True)
  fig, (ax_roc, ax_pr) = plt.subplots(
      1, 2, figsize=(11.5, 5.2), dpi=300, layout="constrained"
  )
  fig.patch.set_facecolor(PUBLICATION_PALETTE["background"])
  for ax_sub in (ax_roc, ax_pr):
    ax_sub.set_facecolor(PUBLICATION_PALETTE["card"])
    apply_publication_spines(ax_sub)
  curve_colors = [
      PUBLICATION_PALETTE["primary"],
      PUBLICATION_PALETTE["danger"],
      PUBLICATION_PALETTE["purple"],
      PUBLICATION_PALETTE["success"],
  ]
  c_idx = 0
  for t_lbl, grp in cls_pred_df.groupby("Target", sort=False):
    valid_g = grp.dropna(subset=["Actual", "Predicted"])
    te_g = valid_g[valid_g["Split"].astype(str).str.lower() == "test"]
    eval_g = te_g if len(te_g) >= 2 else valid_g
    split_tag = "Test" if len(te_g) >= 2 else "CV"
    y_t = (eval_g["Actual"].values >= 0.5).astype(np.int64)
    y_p = np.clip(eval_g["Predicted"].values.astype(np.float64), 0.0, 1.0)
    if len(np.unique(y_t)) < 2:
      continue
    st = safe_classification_stats(y_t, y_p)
    fpr, tpr, _ = roc_curve(y_t, y_p)
    prec, rec_c, _ = precision_recall_curve(y_t, y_p)
    col = curve_colors[c_idx % len(curve_colors)]
    c_idx += 1
    ax_roc.plot(
        fpr,
        tpr,
        color=col,
        linewidth=2.0,
        label=f"{t_lbl} ({split_tag} AUC = {st['roc_auc']:.3f})",
    )
    ax_pr.plot(
        rec_c,
        prec,
        color=col,
        linewidth=2.0,
        label=f"{t_lbl} ({split_tag} PR-AUC = {st['pr_auc']:.3f})",
    )
  ax_roc.plot([0, 1], [0, 1], color="#64748B", linestyle="--", linewidth=1.0)
  ax_roc.set_xlabel("False Positive Rate", fontsize=11, fontweight="bold")
  ax_roc.set_ylabel("True Positive Rate", fontsize=11, fontweight="bold")
  ax_roc.set_title("ROC Curve", fontsize=12, fontweight="bold")
  ax_roc.legend(frameon=True, loc="lower right", fontsize=9)
  ax_pr.set_xlabel("Recall", fontsize=11, fontweight="bold")
  ax_pr.set_ylabel("Precision", fontsize=11, fontweight="bold")
  ax_pr.set_title("Precision-Recall Curve", fontsize=12, fontweight="bold")
  ax_pr.legend(frameon=True, loc="lower left", fontsize=9)
  fig.savefig(out_png, dpi=300)
  plt.close(fig)
  print(
      f"Saved classification ROC/PR diagnostics to: {os.path.abspath(out_png)}",
      flush=True,
  )


def main():
  parser = argparse.ArgumentParser(
      description=(
          "Small-N Congeneric Series QSAR & Machine Learning Benchmarking"
          " Engine."
      )
  )
  parser.add_argument(
      "--input_csv",
      "--input-csv",
      "--input",
      dest="input_csv",
      type=str,
      required=True,
      help="Path to input CSV containing SMILES and activity data.",
  )
  parser.add_argument(
      "--smiles_col",
      "--smiles-col",
      "--smiles",
      dest="smiles_col",
      type=str,
      default="SMILES",
      help="Column name for ligand SMILES (default: SMILES).",
  )
  parser.add_argument(
      "--target_col",
      "--target-col",
      "--target_cols",
      "--target-cols",
      "--targets",
      "--target",
      dest="target_col",
      nargs="+",
      required=True,
      help=(
          "Column name(s) for target endpoint(s). Supports multiple args or"
          " comma-separated targets."
      ),
  )
  parser.add_argument(
      "--id_col",
      "--id-col",
      "--name_col",
      "--name-col",
      dest="id_col",
      type=str,
      default=None,
      help="Column name for compound identifier.",
  )
  parser.add_argument(
      "--test_csv",
      "--test-csv",
      dest="test_csv",
      type=str,
      default=None,
      help=(
          "Optional path to a separate held-out evaluation CSV or SDF"
          " containing SMILES and target endpoint column(s)."
      ),
  )
  parser.add_argument(
      "--split_col",
      "--split-col",
      dest="split_col",
      type=str,
      default=None,
      help=(
          "Column name containing pre-assigned split annotations (e.g. 'Split',"
          " 'train'/'test')."
      ),
  )
  parser.add_argument(
      "--eval_split",
      "--eval-split",
      dest="eval_split",
      type=str,
      default="test",
      help="Split label to evaluate as held-out test (default: 'test').",
  )
  parser.add_argument(
      "--drop_leaked_eval",
      "--drop-leaked-eval",
      dest="drop_leaked_eval",
      action="store_true",
      default=False,
      help=(
          "Remove evaluation rows whose exact, desalted, or tautomer-canonical"
          " parent structure overlaps the training split before scoring."
      ),
  )
  parser.add_argument(
      "--extra_cols",
      "--extra-cols",
      "--custom_cols",
      "--custom-cols",
      "--physics_cols",
      "--physics-cols",
      dest="physics_cols",
      action="append",
      type=str,
      help=(
          "Named custom feature block in '<Category Name>:col1,col2' format. "
          "Repeat flag or separate blocks with ';' to benchmark multiple "
          "feature categories."
      ),
  )
  parser.add_argument(
      "--extra_name",
      "--extra-name",
      "--custom_name",
      "--custom-name",
      "--physics_name",
      "--physics-name",
      dest="extra_name",
      action="append",
      type=str,
      default=None,
      help=(
          "Explicit category name(s) corresponding to --extra_cols when not "
          "using the inline '<Category Name>:col1,col2' prefix."
      ),
  )
  parser.add_argument(
      "--cv_strategy",
      "--cv-strategy",
      dest="cv_strategy",
      type=str,
      choices=list(CV_STRATEGY_CHOICES),
      default="auto",
      help=(
          "Inner validation strategy: 'auto' (adaptive by scale regime),"
          " 'loo', 'kfold', 'scaffold_kfold', or 'val' (single-fit validation"
          " partition; default in large regime)."
      ),
  )
  parser.add_argument(
      "--n_splits",
      "--n-splits",
      dest="n_splits",
      type=int,
      default=None,
      help=(
          "Number of inner CV folds (default: None -> 5 in small/medium"
          " regimes, 3 in large regime)."
      ),
  )
  parser.add_argument(
      "--test_split",
      "--test-split",
      dest="test_split",
      type=float,
      default=None,
      help=(
          "Fraction of compounds to hold out as explicit test set (default:"
          " None, adaptively computed per regime). Use 0.0 for pure CV."
      ),
  )
  parser.add_argument(
      "--val-split",
      dest="val_split",
      type=float,
      default=None,
      help=(
          "Optional held-out validation fraction (default: None -> 0.10 in"
          " large regime for 80/10/10 train/val/test, 0.0 in small/medium)."
      ),
  )
  parser.add_argument(
      "--regime",
      dest="regime",
      type=str,
      choices=list(REGIME_CHOICES),
      default="auto",
      help=(
          "Dataset scale regime: 'auto' (default; small < small-n-max, medium"
          " < large-n-min, large >= large-n-min), 'small', 'medium', or"
          " 'large'."
      ),
  )
  parser.add_argument(
      "--small-n-max",
      dest="small_n_max",
      type=int,
      default=DEFAULT_SMALL_N_MAX,
      help=(
          "Exclusive upper sample-count boundary for the 'small' regime"
          f" (default: {DEFAULT_SMALL_N_MAX})."
      ),
  )
  parser.add_argument(
      "--large-n-min",
      dest="large_n_min",
      type=int,
      default=DEFAULT_LARGE_N_MIN,
      help=(
          "Inclusive lower sample-count boundary for the 'large' regime"
          f" (default: {DEFAULT_LARGE_N_MIN})."
      ),
  )
  parser.add_argument(
      "--nested-max-n",
      dest="nested_max_n",
      type=int,
      default=DEFAULT_NESTED_MAX_N,
      help=(
          "Exclusive upper sample-count boundary for automatic nested K-fold"
          f" CV in the 'small' regime (default: {DEFAULT_NESTED_MAX_N})."
      ),
  )
  parser.add_argument(
      "--model-capacity",
      dest="model_capacity",
      type=str,
      choices=list(MODEL_CAPACITY_CHOICES),
      default="auto",
      help=(
          "Candidate model capacity tier: 'auto' (tracks active regime),"
          " 'small' (shallow regularized ensembles), 'medium' (deeper trees +"
          " HistGradientBoosting), or 'large' (early-stopped"
          " HistGradientBoosting + full-depth RandomForest)."
      ),
  )
  parser.add_argument(
      "--include-gp",
      dest="include_gp",
      action="store_true",
      default=False,
      help=(
          "Include built-in Matérn-3/2 Gaussian Process baseline up to"
          f" --max-gp-samples (default <= {DEFAULT_MAX_GP_SAMPLES:,}; > 3K"
          " supported, > 10K guarded by default)."
      ),
  )
  parser.add_argument(
      "--max-gp-samples",
      dest="max_gp_samples",
      type=int,
      default=DEFAULT_MAX_GP_SAMPLES,
      help=(
          "Maximum training sample count allowed for exact O(N^3) Gaussian"
          f" Process models (default: {DEFAULT_MAX_GP_SAMPLES:,})."
      ),
  )
  parser.add_argument(
      "--max-svr-samples",
      dest="max_svr_samples",
      type=int,
      default=DEFAULT_MAX_SVR_SAMPLES,
      help=(
          "Maximum training sample count allowed for exact RBF SVR/SVC models"
          f" (default: {DEFAULT_MAX_SVR_SAMPLES:,})."
      ),
  )
  parser.add_argument(
      "--tune",
      dest="tune",
      action="store_true",
      default=None,
      help="Force inner hyperparameter tuning for built-in nonlinear models.",
  )
  parser.add_argument(
      "--no-tune",
      dest="tune",
      action="store_false",
      help="Disable inner hyperparameter tuning for built-in nonlinear models.",
  )
  parser.add_argument(
      "--3d-mode",
      dest="mode_3d",
      type=str,
      choices=list(MODE_3D_CHOICES),
      default="auto",
      help=(
          "3D ETKDGv3/MMFF94 conformer descriptor policy: 'auto' (enabled when"
          f" N <= --max-3d-samples={DEFAULT_MAX_3D_SAMPLES}), 'on', or 'off'."
      ),
  )
  parser.add_argument(
      "--max-3d-samples",
      dest="max_3d_samples",
      type=int,
      default=DEFAULT_MAX_3D_SAMPLES,
      help=(
          "Maximum dataset size for automatic 3D conformer embedding under"
          f" --3d-mode auto (default: {DEFAULT_MAX_3D_SAMPLES})."
      ),
  )
  parser.add_argument(
      "--fp-radius",
      dest="fp_radius",
      type=int,
      default=DEFAULT_MORGAN_FP_RADIUS,
      help=(
          "Topological bond radius for Morgan circular fingerprints (default:"
          f" {DEFAULT_MORGAN_FP_RADIUS})."
      ),
  )
  parser.add_argument(
      "--fp-chirality",
      dest="fp_chirality",
      action="store_true",
      default=False,
      help="Encode tetrahedral/E-Z stereochemistry in Morgan fingerprints.",
  )
  parser.add_argument(
      "--no-fp-chirality",
      dest="fp_chirality",
      action="store_false",
      help="Disable chirality encoding in Morgan fingerprints (default).",
  )
  parser.add_argument(
      "--fp-counts",
      dest="fp_counts",
      action="store_true",
      default=False,
      help="Use count-based Morgan fingerprints instead of binary bit vectors.",
  )
  parser.add_argument(
      "--equivalence-margin",
      dest="equivalence_margin",
      type=str,
      default="auto",
      help=(
          "Practical MAE equivalence margin for Tukey HSD tiering: 'auto'"
          " (0.0 in small, 0.02/0.005 in medium, 0.05/0.01 in large) or a"
          " non-negative float (pass 0.0 for pure statistical significance)."
      ),
  )
  parser.add_argument(
      "--split_method",
      "--split-method",
      "--split_strategy",
      "--split-strategy",
      "--split_type",
      "--split-type",
      dest="split_method",
      type=str,
      choices=[
          "auto",
          "scaffold",
          "time",
          "random",
          "nested",
          "custom",
          "none",
      ],
      default="auto",
      help=(
          "Partitioning strategy: auto (principled adaptive selection),"
          " scaffold, time, random, nested, custom, or none (default: auto)."
      ),
  )
  parser.add_argument(
      "--nested_k",
      "--nested-k",
      dest="nested_k",
      type=int,
      default=5,
      help="Number of outer folds for nested cross-validation (default: 5).",
  )
  parser.add_argument(
      "--time_col",
      "--time-col",
      dest="time_col",
      type=str,
      default=None,
      help=(
          "Column containing time, date, or publication year for temporal split"
          " (auto-detected if omitted)."
      ),
  )
  parser.add_argument(
      "--time_cutoff",
      "--time-cutoff",
      dest="time_cutoff",
      type=str,
      default=None,
      help=(
          "Explicit cutoff value (e.g. 2013 or 2014-06-30) for strict"
          " non-overlapping temporal split (train <= cutoff, test > cutoff)."
      ),
  )
  parser.add_argument(
      "--random_seed",
      "--random-seed",
      dest="random_seed",
      type=int,
      default=42,
      help="Random seed for data splitting (default: 42).",
  )
  parser.add_argument(
      "--output_csv",
      "--output-csv",
      "--output",
      "-o",
      dest="output_csv",
      type=str,
      default="ml_benchmark_summary.csv",
      help="Path for saving benchmark results table.",
  )
  parser.add_argument(
      "--output_md",
      "--output-md",
      dest="output_md",
      type=str,
      default=None,
      help="Optional Markdown report output path.",
  )
  parser.add_argument(
      "--output_predictions",
      "--output-predictions",
      "--output-preds",
      "--output_preds",
      dest="output_predictions",
      type=str,
      help=(
          "Path for saving cross-validated and holdout test predictions table."
      ),
  )
  parser.add_argument(
      "--output_metrics",
      "--output-metrics",
      dest="output_metrics",
      type=str,
      help=(
          "Path for saving standardized JSON metrics deliverable with top-level"
          " contract aliases."
      ),
  )
  parser.add_argument(
      "--tukey-alpha",
      "--tukey_alpha",
      dest="tukey_alpha",
      type=float,
      default=0.05,
      help=(
          "Family-wise significance level for Tukey HSD model tiering (default:"
          " 0.05)."
      ),
  )
  parser.add_argument(
      "--output-tukey",
      "--output_tukey",
      dest="output_tukey",
      type=str,
      default=None,
      help=(
          "Optional CSV path for the Tukey HSD statistical model tiering table."
      ),
  )
  parser.add_argument(
      "--plot_coefficients",
      "--plot-coefficients",
      dest="plot_coefficients",
      type=str,
      help=(
          "Path for saving top standardized feature coefficients bar plot PNG."
      ),
  )
  parser.add_argument(
      "--model_dir",
      "--model-dir",
      "--save_model",
      "--save-model",
      dest="model_dir",
      type=str,
      default=None,
      help=(
          "Directory or .joblib file path for saving model bundles."
          " Omit to skip persistence."
      ),
  )
  parser.add_argument(
      "--plot_feature_importance",
      "--plot-feature-importance",
      dest="plot_feature_importance",
      type=str,
      nargs="?",
      const="AUTO",
      default=None,
      help=(
          "Path for saving the feature attribution PNG. Pass the flag with no"
          " value to write feature_importance_<target>.png in the current"
          " directory."
      ),
  )
  parser.add_argument(
      "--plot_parity",
      "--plot-parity",
      dest="plot_parity",
      type=str,
      help="Path for saving multi-target parity regressions grid PNG.",
  )
  parser.add_argument(
      "--enable-3d",
      "--enable_3d",
      dest="enable_3d",
      action="store_true",
      default=False,
      help=(
          "Enable 3D ETKDGv3 conformer embedding and 3D shape descriptor"
          " calculation on 2D SMILES inputs (disabled by default; auto-enabled"
          " when 3D SDF coordinates are supplied unless --skip-3d is passed)."
      ),
  )
  parser.add_argument(
      "--skip_3d",
      "--skip-3d",
      dest="skip_3d",
      action="store_true",
      default=False,
      help=(
          "Skip 3D conformer embedding and shape descriptor calculation"
          " (default behavior for 2D SMILES inputs unless --enable-3d is"
          " passed)."
      ),
  )
  parser.add_argument(
      "--fp_bits",
      "--fp-bits",
      dest="fp_bits",
      type=int,
      default=DEFAULT_MORGAN_FP_BITS,
      help=(
          "Bit length for Morgan circular fingerprints (default:"
          f" {DEFAULT_MORGAN_FP_BITS})."
      ),
  )
  parser.add_argument(
      "--cv_folds", type=int, dest="n_splits", help="Alias for --n_splits."
  )
  parser.add_argument(
      "--include_tabfm",
      action="store_true",
      help="Include TabFM zero-shot foundation model in benchmarking.",
  )
  parser.add_argument(
      "--tabfm_estimators",
      type=int,
      default=4,
      help=(
          "Number of TabFM permutation passes (default: 4 for fast CPU"
          " evaluation)."
      ),
  )
  parser.add_argument(
      "--top_k",
      "--top-k",
      dest="top_k",
      type=int,
      default=12,
      help=(
          "Maximum number of standardized feature coefficients to display in"
          " console output (default: 12; all features are saved to CSV)."
      ),
  )
  parser.add_argument(
      "--censored-policy",
      "--censored_policy",
      dest="censored_policy",
      choices=list(CENSORED_POLICIES),
      default="bound",
      help=(
          "Policy for relational-qualified target strings such as '< 4.0' or"
          " '>= 200': 'bound' (default; converts to numeric detection bounds"
          " without dropping rows), 'error', or 'drop'."
      ),
  )
  parser.add_argument(
      "--n-jobs",
      "--n_jobs",
      dest="n_jobs",
      type=int,
      default=None,
      help=(
          "Number of worker threads for CV and nested hyperparameter tuning"
          " (default: min(4, cpu_count); pass -1 for all CPUs)."
      ),
  )
  parser.add_argument(
      "--custom-model",
      "--custom_model",
      dest="custom_model",
      action="append",
      type=str,
      default=None,
      help=(
          "Path to a Python file or module[:Symbol] defining CustomModelSpec(s)"
          " or custom estimator factories (repeatable)."
      ),
  )
  parser.add_argument(
      "--no-default-models",
      "--no_default_models",
      dest="no_default_models",
      action="store_true",
      default=False,
      help=(
          "Disable the built-in 5-model scikit-learn baseline zoo so only"
          " --custom-model candidates (or TabFM) are benchmarked."
      ),
  )
  parser.add_argument(
      "--models",
      dest="models",
      type=str,
      default=None,
      help="Optional comma-separated allowlist of model names to evaluate.",
  )
  parser.add_argument(
      "--feature-sets",
      dest="feature_sets",
      type=str,
      default=None,
      help=(
          "Optional comma-separated allowlist of feature sets to evaluate"
          " (e.g. '2D Descriptors,Morgan Circular FP' or shorthands '2d',"
          " '3d', 'fp')."
      ),
  )
  parser.add_argument(
      "--task",
      dest="task_type",
      type=str,
      choices=list(TASK_TYPES),
      default="auto",
      help=(
          "Endpoint task type: 'auto' (default; infers binary classification vs"
          " continuous regression), 'regression', or 'classification'."
      ),
  )
  args = parser.parse_args()
  if args.skip_3d and args.enable_3d:
    parser.error("Cannot specify both --skip-3d and --enable-3d.")
  custom_specs = load_custom_model_specs(args.custom_model or [])
  selected_models = (
      [m.strip() for m in args.models.split(",") if m.strip()]
      if args.models
      else None
  )
  selected_feature_sets = (
      [fs.strip() for fs in args.feature_sets.split(",") if fs.strip()]
      if args.feature_sets
      else None
  )
  if custom_specs:
    print(
        f"Loaded {len(custom_specs)} custom model specification(s): "
        + ", ".join(f"{s.name} ({s.input_mode})" for s in custom_specs)
    )

  df_raw, supplied_3d_mols = _load_input_table(
      args.input_csv, smiles_col=args.smiles_col
  )
  target_cols = []
  for item in args.target_col:
    for c in item.split(","):
      c = c.strip()
      if c and c not in target_cols:
        target_cols.append(c)

  for t_col in target_cols:
    if t_col not in df_raw.columns:
      raise ValueError(f"Target column '{t_col}' not found in {args.input_csv}")

  print(
      f"Loaded dataset: {len(df_raw)} molecules from {args.input_csv} with"
      f" {len(target_cols)} target endpoint(s): {target_cols}"
  )

  # Drop unparseable SMILES before featurization. Left in place they are
  # featurized as all-zero vectors, receive a fabricated prediction, and
  # silently corrupt every reported metric.
  df_raw, ingest_smiles_col, supplied_3d_mols = _filter_valid_smiles_rows(
      df_raw,
      args.smiles_col,
      args.input_csv,
      supplied_3d_mols,
      show_preview=True,
  )

  n_train_ingest = len(df_raw)
  external_test_mask = np.zeros(n_train_ingest, dtype=bool)
  if args.test_csv:
    df_test_in, test_3d_mols = _load_input_table(
        args.test_csv, smiles_col=args.smiles_col
    )
    for t_col in target_cols:
      if t_col not in df_test_in.columns:
        raise ValueError(
            f"Target column '{t_col}' not found in {args.test_csv}"
        )
    df_test_in, test_smi_col, test_3d_mols = _filter_valid_smiles_rows(
        df_test_in,
        args.smiles_col,
        args.test_csv,
        test_3d_mols,
    )
    if ingest_smiles_col not in df_test_in.columns:
      df_test_in = df_test_in.copy()
      df_test_in[ingest_smiles_col] = df_test_in[test_smi_col]
    for t_idx, mol_obj in test_3d_mols.items():
      supplied_3d_mols[n_train_ingest + t_idx] = mol_obj
    df_raw = pd.concat([df_raw, df_test_in], ignore_index=True)
    external_test_mask = np.array(
        [False] * n_train_ingest + [True] * len(df_test_in), dtype=bool
    )
    print(
        f"Loaded external evaluation set: {len(df_test_in)} valid molecules"
        f" from {args.test_csv}."
    )

  pure_smiles_only = (
      args.no_default_models
      and not args.include_tabfm
      and bool(custom_specs)
      and all(
          s.input_mode == "smiles" and not s.extra_cols for s in custom_specs
      )
  )
  if 0 < len(supplied_3d_mols) < len(df_raw):
    if not (args.skip_3d or pure_smiles_only):
      n_train_3d = sum(idx < n_train_ingest for idx in supplied_3d_mols)
      n_eval_total = len(df_raw) - n_train_ingest
      n_eval_3d = len(supplied_3d_mols) - n_train_3d
      split_detail = (
          f" (train: {n_train_3d}/{n_train_ingest}, eval:"
          f" {n_eval_3d}/{n_eval_total})"
          if n_eval_total > 0
          else ""
      )
      action_detail = (
          "re-embedding all rows uniformly with ETKDGv3 (--enable-3d)"
          if args.enable_3d
          else (
              "skipping 3D descriptors (pass --enable-3d to embed all rows"
              " uniformly with ETKDGv3)"
          )
      )
      print(
          f"[WARNING] Supplied 3D conformers cover {len(supplied_3d_mols)}/"
          f"{len(df_raw)} valid molecules{split_detail}; ignoring partial"
          f" supplied 3D poses and {action_detail}.",
          file=sys.stderr,
      )
    supplied_3d_mols = {}

  explicit_3d_requested = bool(
      args.enable_3d
      or (
          args.mode_3d == "auto"
          and not args.skip_3d
          and any(
              tok.lower() in ("3d", "2d+3d", "shape") or "3d" in tok.lower()
              for tok in selected_feature_sets or ()
          )
      )
  )
  run_3d, eff_mode_3d = resolve_3d_featurization(
      len(df_raw),
      mode_3d=args.mode_3d,
      skip_3d=args.skip_3d,
      enable_3d=explicit_3d_requested,
      max_3d_samples=args.max_3d_samples,
      has_supplied_3d=bool(supplied_3d_mols),
      pure_smiles_only=pure_smiles_only,
  )
  if not run_3d:
    if (
        eff_mode_3d == "auto"
        and args.max_3d_samples > 0
        and len(df_raw) > args.max_3d_samples
    ):
      print(
          "Auto-skipping 3D conformer embedding for"
          f" N={len(df_raw):,} > max_3d_samples={args.max_3d_samples:,}"
          " (pass --enable-3d or --max-3d-samples to override)..."
      )
    else:
      print(
          "Computing 2D properties and Morgan circular fingerprints (3D shape"
          " skipped; pass --enable-3d to enable)..."
      )
  else:
    print(
        "Computing 2D properties, 3D shape descriptors, and Morgan circular"
        " fingerprints..."
    )
  feat_df, cols_2d, cols_3d, cols_fp, actual_smiles_col = (
      compute_molecular_features(
          df_raw,
          smiles_col=ingest_smiles_col,
          compute_3d=run_3d,
          fp_radius=args.fp_radius,
          fp_bits=args.fp_bits,
          supplied_3d_mols=supplied_3d_mols or None,
          fp_chirality=args.fp_chirality,
          fp_counts=args.fp_counts,
      )
  )
  featurizer_config_dict: Dict[str, Any] = {
      "fp_bits": int(args.fp_bits),
      "fp_radius": int(args.fp_radius),
      "fp_chirality": bool(args.fp_chirality),
      "fp_counts": bool(args.fp_counts),
      "compute_3d": bool(run_3d),
  }

  feature_sets = build_feature_sets(
      cols_2d=cols_2d,
      cols_3d=cols_3d,
      cols_fp=cols_fp,
      available_cols=list(feat_df.columns),
      extra_cols_spec=args.physics_cols,
      extra_name=args.extra_name,
      selected_feature_sets=selected_feature_sets,
  )

  # Pre-load TabFM foundation model once if requested
  tabfm_base_model = None
  if args.include_tabfm:
    if not HAS_TABFM:
      print(
          "Warning: tabfm library not found. Skipping TabFM evaluation.",
          file=sys.stderr,
      )
    else:
      print("Pre-loading TabFM foundation model checkpoint for benchmarking...")
      try:
        tabfm_base_model = tabfm.tabfm_v1_0_0.load(model_type="regression")
        print("TabFM foundation model loaded successfully.")
      except Exception as e:
        print(
            f"Warning: Failed to load TabFM checkpoint ({e}). Skipping TabFM.",
            file=sys.stderr,
        )

  if args.time_col and args.time_col not in feat_df.columns:
    raise ValueError(
        f"Time column '{args.time_col}' not found in {args.input_csv}."
        f" Available columns: {list(df_raw.columns)}"
    )

  # Backfill true dates across the full dataset before per-target filtering so
  # sibling rows of the same compound/patent/document contribute their dates.
  full_time_s, has_subyear_dates, global_resolved_time_col = (
      backfill_temporal_series(feat_df, time_col=args.time_col)
  )
  if args.time_cutoff is not None:
    parse_temporal_cutoff(args.time_cutoff, has_subyear_dates=has_subyear_dates)

  all_summaries = []
  all_tier_tables = []
  all_best_predictions = []
  all_standardized_coefficients = {}
  last_temporal_metadata = None
  per_target_split_meta: Dict[str, Dict[str, Any]] = {}

  for t_col in target_cols:
    resolved_task = infer_task_type(
        feat_df[t_col], requested_task=args.task_type, target_col=t_col
    )
    print("\n=======================================================")
    print(f"Benchmarking Target Endpoint: {t_col} (task: {resolved_task})")
    print("=======================================================")
    match resolved_task:
      case TaskType.CLASSIFICATION:
        parsed_vals, keep_mask, target_class_labels = (
            parse_classification_target_series(feat_df[t_col], target_col=t_col)
        )
        valid_df = feat_df.loc[keep_mask].copy().reset_index(drop=True)
        print(
            f"  Binary classes resolved: 0 -> {target_class_labels[0]!r}, 1 ->"
            f" {target_class_labels[1]!r}"
        )
      case TaskType.REGRESSION:
        parsed_vals, keep_mask = parse_target_series(
            feat_df[t_col],
            target_col=t_col,
            censored_policy=args.censored_policy,
        )
        target_class_labels = None
        valid_df = feat_df.loc[keep_mask].copy().reset_index(drop=True)
        valid_df[t_col] = parsed_vals[keep_mask]
      case _:
        raise ValueError(
            f"Unsupported resolved_task {resolved_task!r}; expected"
            f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
        )
    valid_y_numeric = parsed_vals[keep_mask]
    valid_time_s = full_time_s.loc[keep_mask].reset_index(drop=True)
    valid_ext_test = external_test_mask[keep_mask]
    n_valid = len(valid_df)
    if n_valid < 4:
      print(f"Skipping {t_col}: fewer than 4 valid observations.")
      continue

    # 1. Validate non-boolean temporal metadata (>= 2 distinct time points)
    n_dated = int(valid_time_s.notna().sum())
    n_unique_dates = int(valid_time_s.dropna().nunique())
    target_has_subyear = bool(
        has_subyear_dates
        and any(
            1800.0 <= float(v) < 2101.0
            and abs(float(v) - round(float(v))) >= 1e-7
            for v in valid_time_s.dropna().tolist()
        )
    )
    resolved_time_col = (
        global_resolved_time_col if n_unique_dates >= 2 else None
    )

    if args.time_col is not None and resolved_time_col is None:
      raise ValueError(
          f"Time column '{args.time_col}' for endpoint '{t_col}' does not"
          " contain at least 2 distinct valid non-boolean time values"
          f" (found {n_unique_dates} distinct across {n_dated}/{n_valid}"
          " dated rows; boolean True/False placeholders are rejected)."
      )

    # 2. Resolve scale regime & partitioning strategy
    has_custom_split_col = bool(
        args.split_col and args.split_col in valid_df.columns
    )
    target_eval = args.eval_split.strip().lower() if args.eval_split else "test"
    val_tokens = {"val", "valid", "validation"} - {target_eval}
    has_custom_val_split = False
    if has_custom_split_col:
      preview_labels = set(
          valid_df[args.split_col].astype(str).str.strip().str.lower().unique()
      )
      has_custom_val_split = bool(
          "train" in preview_labels and (preview_labels & val_tokens)
      )
    has_temporal_cov = bool(
        resolved_time_col is not None
        and n_dated >= max(4, int(math.ceil(0.8 * n_valid)))
    )
    regime_cfg: RegimeConfig = resolve_regime_config(
        n_valid,
        regime=args.regime,
        small_n_max=args.small_n_max,
        large_n_min=args.large_n_min,
        nested_max_n=args.nested_max_n,
        split_method=args.split_method,
        has_custom_split_col=bool(args.test_csv or has_custom_split_col),
        has_custom_val_split=has_custom_val_split,
        has_time_cutoff=(args.time_cutoff is not None),
        has_temporal_coverage=has_temporal_cov,
        n_dated=n_dated,
        test_split=args.test_split,
        val_split=args.val_split,
        cv_strategy=args.cv_strategy,
        n_splits=args.n_splits,
        model_capacity=args.model_capacity,
        tune=args.tune,
        compute_3d=run_3d,
        mode_3d=eff_mode_3d,
        max_3d_samples=args.max_3d_samples,
        include_gp=args.include_gp,
        max_gp_samples=args.max_gp_samples,
        max_svr_samples=args.max_svr_samples,
        equivalence_margin=args.equivalence_margin,
        task_type=resolved_task,
        fp_bits=args.fp_bits,
        fp_radius=args.fp_radius,
        fp_chirality=args.fp_chirality,
        fp_counts=args.fp_counts,
    )
    print(format_regime_banner(regime_cfg))
    chosen_strategy = "test_csv" if args.test_csv else regime_cfg.split_strategy

    # 3. Execute strategy
    train_df = valid_df
    val_df: Optional[pd.DataFrame] = None
    test_df = None
    nested_k = None
    cur_temporal_meta = None

    if chosen_strategy == "test_csv":
      train_df = valid_df[~valid_ext_test].copy().reset_index(drop=True)
      test_df = valid_df[valid_ext_test].copy().reset_index(drop=True)
      print(f"[External Holdout Test Set from '{args.test_csv}']:")
      print(f"  Training Set : N = {len(train_df)} compounds")
      print(f"  Holdout Test : N = {len(test_df)} compounds")
    elif chosen_strategy == "custom":
      split_series = (
          valid_df[args.split_col].astype(str).str.strip().str.lower()
      )
      test_mask = split_series == target_eval
      if has_custom_val_split:
        val_mask = split_series.isin(val_tokens)
        val_df = valid_df[val_mask].copy().reset_index(drop=True)
      train_mask = (
          split_series == "train"
          if "train" in set(split_series.unique())
          else ~test_mask
      )
      train_df = valid_df[train_mask].copy().reset_index(drop=True)
      test_df = (
          valid_df[test_mask].copy().reset_index(drop=True)
          if bool(test_mask.any())
          else None
      )
      print(
          f"[Pre-Assigned Split from '{args.split_col}': '{target_eval}' as"
          " holdout test]:"
      )
      print(f"  Training Set : N = {len(train_df)} compounds")
      if val_df is not None and len(val_df) > 0:
        print(f"  Validation   : N = {len(val_df)} compounds")
      print(
          f"  Holdout Test : N = {len(test_df) if test_df is not None else 0}"
          " compounds"
      )
    elif chosen_strategy == "nested":
      nested_k = min(args.nested_k, max(3, n_valid // 3)) if n_valid >= 6 else 2
      print(
          f"[Adaptive Split Protocol] Small-N series (N={n_valid} <"
          f" {regime_cfg.nested_max_n}) without time metadata."
      )
      print(
          f"  Executing Nested {nested_k}-Fold Cross-Validation (Cawley &"
          " Talbot 2010 protocol):"
      )
      print(
          "  - Inner loop: Leakage-free preprocessing and alpha tuning on"
          " train folds"
      )
      print(
          "  - Outer loop: Unbiased out-of-sample evaluation on held-out folds"
      )
      print(
          f"  - Full Statistical Power: N_test = {n_valid} (100% out-of-sample"
          " coverage)"
      )
    elif chosen_strategy == "time":
      if resolved_time_col is None:
        raise ValueError(
            f"Temporal split requested for endpoint '{t_col}', but no column"
            " with at least 2 distinct valid non-boolean timestamps is"
            f" available (dated rows: {n_dated}/{n_valid}, distinct:"
            f" {n_unique_dates}). Refusing to fabricate a split from boolean"
            " flags or row sequence order."
        )
      # Persist backfilled calendar dates onto valid_df before slicing
      if (
          is_calendar_col_name(resolved_time_col)
          or resolved_time_col == "patent_id"
      ):
        if (
            resolved_time_col in valid_df.columns
            and resolved_time_col != "patent_id"
        ):
          out_t_col = resolved_time_col
        else:
          out_t_col = "document_year"
        if out_t_col not in valid_df.columns:
          valid_df[out_t_col] = pd.Series(
              np.nan, index=valid_df.index, dtype=object
          )
        cur_t_parsed, _ = parse_temporal_series(
            valid_df[out_t_col], calendar_bounds=True
        )
        fill_mask = cur_t_parsed.isna() & valid_time_s.notna()
        is_year_only_col = "year" in out_t_col.lower()
        if fill_mask.any():
          valid_df[out_t_col] = valid_df[out_t_col].astype(object)
          for r_idx in valid_df.index[fill_mask]:
            val_f = float(valid_time_s.loc[r_idx])
            valid_df.at[r_idx, out_t_col] = (
                int(math.floor(val_f + 1e-9))
                if is_year_only_col
                else format_temporal_value(val_f, target_has_subyear)
            )

      te_ratio = regime_cfg.test_ratio
      va_ratio = regime_cfg.val_ratio
      val_idx: List[int] = []
      used_three_way_time = False
      if va_ratio > 0.0 and args.time_cutoff is None and n_unique_dates >= 3:
        tr_ratio = max(0.05, 1.0 - va_ratio - te_ratio)
        try:
          c_tr, c_va = resolve_temporal_cutoff(
              valid_time_s,
              train_ratio=tr_ratio,
              val_ratio=va_ratio,
              test_ratio=te_ratio,
          )
          cand_tr, cand_va, cand_te = temporal_split(
              valid_time_s,
              train_ratio=tr_ratio,
              val_ratio=va_ratio,
              test_ratio=te_ratio,
              cutoff=None,
              has_subyear_dates=target_has_subyear,
          )
          if len(cand_tr) >= 4:
            train_idx, val_idx, test_idx = cand_tr, cand_va, cand_te
            cutoff_val = c_va if c_va is not None else c_tr
            used_three_way_time = True
        except ValueError:
          used_three_way_time = False

      if not used_three_way_time:
        if args.time_cutoff is not None:
          cutoff_val = parse_temporal_cutoff(
              args.time_cutoff, has_subyear_dates=target_has_subyear
          )
        else:
          cutoff_val, _ = resolve_temporal_cutoff(
              valid_time_s,
              train_ratio=max(0.05, 1.0 - te_ratio),
              val_ratio=0.0,
              test_ratio=te_ratio,
          )
        hist_idx, _, test_idx = temporal_split(
            valid_time_s,
            train_ratio=max(0.05, 1.0 - te_ratio),
            val_ratio=0.0,
            test_ratio=te_ratio,
            cutoff=cutoff_val,
            has_subyear_dates=target_has_subyear,
        )
        if va_ratio > 0.0 and len(hist_idx) >= 10:
          rel_va = min(0.40, va_ratio / max(1e-6, 1.0 - te_ratio))
          hist_times = valid_time_s.iloc[hist_idx].reset_index(drop=True)
          sub_tr: List[int] = []
          sub_va: List[int] = []
          if int(hist_times.dropna().nunique()) >= 2:
            try:
              sub_tr, _, sub_va = temporal_split(
                  hist_times,
                  train_ratio=1.0 - rel_va,
                  val_ratio=0.0,
                  test_ratio=rel_va,
                  has_subyear_dates=target_has_subyear,
              )
            except ValueError:
              sub_tr = []
          if len(sub_tr) < 4:
            sub_tr, _, sub_va = scaffold_split(
                valid_df.iloc[hist_idx][actual_smiles_col].tolist(),
                train_ratio=1.0 - rel_va,
                val_ratio=0.0,
                test_ratio=rel_va,
            )
          train_idx = [hist_idx[i] for i in sub_tr]
          val_idx = [hist_idx[i] for i in sub_va]
        else:
          train_idx = hist_idx

      train_df = valid_df.iloc[train_idx].copy().reset_index(drop=True)
      val_df = (
          valid_df.iloc[val_idx].copy().reset_index(drop=True)
          if val_idx
          else None
      )
      test_df = valid_df.iloc[test_idx].copy().reset_index(drop=True)
      tr_times = valid_time_s.iloc[train_idx].dropna()
      te_times = valid_time_s.iloc[test_idx].dropna()
      n_undated_tr = len(train_idx) - len(tr_times)
      cutoff_fmt = format_temporal_value(
          cutoff_val, has_subyear_dates=target_has_subyear
      )
      tr_min_fmt = format_temporal_value(
          float(tr_times.min()), has_subyear_dates=target_has_subyear
      )
      tr_max_fmt = format_temporal_value(
          float(tr_times.max()), has_subyear_dates=target_has_subyear
      )
      te_min_fmt = format_temporal_value(
          float(te_times.min()), has_subyear_dates=target_has_subyear
      )
      te_max_fmt = format_temporal_value(
          float(te_times.max()), has_subyear_dates=target_has_subyear
      )
      if target_has_subyear:
        cutoff_json_val: Any = cutoff_fmt
      elif abs(cutoff_val - round(cutoff_val)) < 1e-6:
        cutoff_json_val = int(round(cutoff_val))
      else:
        cutoff_json_val = float(cutoff_val)
      cur_temporal_meta = {
          "time_col": resolved_time_col,
          "time_cutoff": cutoff_json_val,
          "train_time_range": [tr_min_fmt, tr_max_fmt],
          "test_time_range": [te_min_fmt, te_max_fmt],
          "n_undated_train": int(n_undated_tr),
      }
      if val_df is not None and val_idx:
        va_times = valid_time_s.iloc[val_idx].dropna()
        if not va_times.empty:
          cur_temporal_meta["val_time_range"] = [
              format_temporal_value(
                  float(va_times.min()), has_subyear_dates=target_has_subyear
              ),
              format_temporal_value(
                  float(va_times.max()), has_subyear_dates=target_has_subyear
              ),
          ]
      last_temporal_metadata = cur_temporal_meta
      undated_suffix = (
          f" [{n_undated_tr} undated placed in train]"
          if n_undated_tr > 0
          else ""
      )
      print(
          "[Adaptive Split Protocol] Sheridan Prospective TIME split"
          f" (column: '{resolved_time_col}', --time-cutoff {cutoff_fmt}):"
      )
      print(
          f"  Training Set   : N = {len(train_df)} compounds (range:"
          f" [{tr_min_fmt}, {tr_max_fmt}]){undated_suffix}"
      )
      if val_df is not None and len(val_df) > 0:
        print(f"  Validation Set : N = {len(val_df)} compounds")
      print(
          f"  Holdout Test   : N = {len(test_df)} compounds (range:"
          f" [{te_min_fmt}, {te_max_fmt}])"
      )
    elif chosen_strategy == "scaffold":
      te_ratio = regime_cfg.test_ratio
      va_ratio = regime_cfg.val_ratio
      tr_ratio = max(0.05, 1.0 - va_ratio - te_ratio)
      train_idx, val_idx, test_idx = scaffold_split(
          valid_df[actual_smiles_col].tolist(),
          train_ratio=tr_ratio,
          val_ratio=va_ratio,
          test_ratio=te_ratio,
      )
      train_df = valid_df.iloc[train_idx].copy().reset_index(drop=True)
      val_df = (
          valid_df.iloc[val_idx].copy().reset_index(drop=True)
          if val_idx
          else None
      )
      test_df = valid_df.iloc[test_idx].copy().reset_index(drop=True)
      print(
          "[Adaptive Split Protocol] Bemis-Murcko SCAFFOLD split"
          f" (N_test={len(test_df)}, {te_ratio*100:.1f}%):"
      )
      print(f"  Training Set   : N = {len(train_df)} compounds")
      if val_df is not None and len(val_df) > 0:
        print(f"  Validation Set : N = {len(val_df)} compounds")
      print(f"  Holdout Test   : N = {len(test_df)} compounds")
    elif chosen_strategy == "random":
      te_ratio = regime_cfg.test_ratio
      va_ratio = regime_cfg.val_ratio
      print("\n" + "=" * 78)
      print("[CRITICAL WARNING: POTENTIAL DATA LEAKAGE DETECTED]")
      print(
          "Random train/test splitting on congeneric small-molecule series"
          " violates"
      )
      print(
          "medicinal chemistry benchmarking invariants. Highly similar"
          " structural analogues"
      )
      print(
          "and identical Murcko scaffolds leak between train and test sets,"
          " causing"
      )
      print(
          "severe test set overoptimism (measuring 2D interpolation rather than"
          " prospective generalization)."
      )
      print(
          "Use '--split_method auto', 'scaffold', 'time', or 'nested' for valid"
          " prospective evaluation."
      )
      print("=" * 78 + "\n")
      strat_arg = None
      if resolved_task == TaskType.CLASSIFICATION:
        y_cls_int = valid_y_numeric.astype(np.int64)
        _, cls_counts = np.unique(y_cls_int, return_counts=True)
        if len(cls_counts) >= 2 and int(np.min(cls_counts)) >= 2:
          strat_arg = y_cls_int
      train_idx, test_idx = train_test_split(
          np.arange(n_valid),
          test_size=te_ratio,
          random_state=args.random_seed,
          stratify=strat_arg,
      )
      if va_ratio > 0.0 and len(train_idx) >= 6:
        rel_va = min(0.45, va_ratio / max(1e-6, 1.0 - te_ratio))
        sub_strat = None
        if resolved_task == TaskType.CLASSIFICATION:
          y_sub = valid_y_numeric[train_idx].astype(np.int64)
          _, sub_cnt = np.unique(y_sub, return_counts=True)
          if len(sub_cnt) >= 2 and int(np.min(sub_cnt)) >= 2:
            sub_strat = y_sub
        train_idx, val_arr = train_test_split(
            train_idx,
            test_size=rel_va,
            random_state=args.random_seed,
            stratify=sub_strat,
        )
        val_df = valid_df.iloc[val_arr].copy().reset_index(drop=True)
      train_df = valid_df.iloc[train_idx].copy().reset_index(drop=True)
      test_df = valid_df.iloc[test_idx].copy().reset_index(drop=True)
      print(f"Partitioned {n_valid} compounds via RANDOM split:")
      print(f"  Training Set   : N = {len(train_df)} compounds")
      if val_df is not None and len(val_df) > 0:
        print(f"  Validation Set : N = {len(val_df)} compounds")
      print(f"  Holdout Test   : N = {len(test_df)} compounds")
    else:  # none
      print(
          f"Running Full Cross-Validation on all {n_valid} compounds (no"
          " holdout split)."
      )
      train_df = valid_df
      val_df = None
      test_df = None

    cur_leakage_audit: Optional[Dict[str, Any]] = None
    if test_df is not None and len(test_df) > 0:
      cur_leakage_audit, test_df, _ = audit_split_leakage(
          train_df=train_df,
          eval_df=test_df,
          smiles_col=actual_smiles_col,
          id_col=args.id_col,
          target_col=t_col,
          drop_leaked_eval=args.drop_leaked_eval,
          warn=True,
      )

    eff_cv_strategy = regime_cfg.cv_strategy
    if eff_cv_strategy == "val" and (val_df is None or len(val_df) == 0):
      print(
          "Notice: validation partition is empty (too few distinct scaffolds"
          " or timestamps); falling back inner CV from 'val' to"
          " 'scaffold_kfold'.",
          file=sys.stderr,
      )
      eff_cv_strategy = "scaffold_kfold"

    per_target_split_meta[t_col] = {
        "strategy": chosen_strategy,
        "task_type": resolved_task,
        "regime": regime_cfg.regime,
        "regime_config": regime_cfg.to_dict(),
        "temporal_meta": cur_temporal_meta,
        "split_leakage_audit": cur_leakage_audit,
        "n_val": len(val_df) if val_df is not None else 0,
        "n_test": (
            len(test_df)
            if test_df is not None
            else (n_valid if chosen_strategy == "nested" else 0)
        ),
    }

    summary_df, trained_models = run_congeneric_benchmark(
        train_df=train_df,
        target_col=t_col,
        feature_sets=feature_sets,
        test_df=test_df,
        val_df=val_df,
        nested_outer_k=nested_k,
        cv_strategy_name=eff_cv_strategy,
        n_splits=regime_cfg.cv_folds,
        include_tabfm=args.include_tabfm,
        tabfm_base_model=tabfm_base_model,
        tabfm_estimators=args.tabfm_estimators,
        smiles_col=actual_smiles_col,
        censored_policy=args.censored_policy,
        n_jobs=args.n_jobs,
        task_type=resolved_task,
        custom_models=custom_specs,
        include_default_models=(not args.no_default_models),
        selected_models=selected_models,
        drop_leaked_eval=args.drop_leaked_eval,
        model_capacity=regime_cfg.model_capacity,
        tune_hyperparameters=regime_cfg.tune_hyperparameters,
        include_gp=regime_cfg.include_gp,
        max_gp_samples=regime_cfg.max_gp_samples,
        max_svr_samples=regime_cfg.max_svr_samples,
        featurizer_config=featurizer_config_dict,
    )
    all_summaries.append(summary_df)

    # Statistical multi-comparison: which models are actually distinguishable?
    tier_df = tukey_hsd_model_tiers(
        trained_models,
        alpha=args.tukey_alpha,
        equivalence_margin=regime_cfg.equivalence_margin,
    )
    if not tier_df.empty:
      tier_df.insert(0, "Target", t_col)
      all_tier_tables.append(tier_df)
      top_tier = tier_df[tier_df["Tier"] == "Tier A"]["Model_Key"].tolist()
      print(
          f"\n### [{t_col}] Tukey HSD Statistical Model Tiering"
          f" (alpha={args.tukey_alpha}, {len(top_tier)} Tier A model(s))\n",
          flush=True,
      )
      t_cols = list(tier_df.columns)
      print("| " + " | ".join(str(c) for c in t_cols) + " |")
      print("| " + " | ".join(":---" for _ in t_cols) + " |")
      for _, tr in tier_df.iterrows():
        cells = []
        for c in t_cols:
          v = tr[c]
          if isinstance(v, (float, np.floating)) and np.isfinite(v):
            cells.append(f"{float(v):.3f}")
          elif pd.isna(v):
            cells.append("—")
          else:
            cells.append(str(v))
        print("| " + " | ".join(cells) + " |", flush=True)

    # Collect out-of-fold and test predictions from best model
    if not summary_df.empty:
      best_row = summary_df.iloc[0]
      best_key = f"{best_row['Feature_Set']}__{best_row['Model']}"
      best_entry = trained_models.get(best_key)

      if best_entry is not None and args.model_dir:
        save_model_bundles(
            best_entry,
            target_col=t_col,
            model_dir=args.model_dir,
            include_tabfm=args.include_tabfm,
            tabfm_base_model=tabfm_base_model,
            tabfm_estimators=args.tabfm_estimators,
            censored_policy=args.censored_policy,
            n_jobs=args.n_jobs,
            custom_models=custom_specs,
            include_default_models=(not args.no_default_models),
        )

      if best_entry is not None and args.plot_feature_importance:
        fi_path = args.plot_feature_importance
        if fi_path == "AUTO":
          safe_t = "".join(
              c if (c.isalnum() or c in "-_") else "_" for c in str(t_col)
          )
          fi_path = f"feature_importance_{safe_t}.png"
        elif len(target_cols) > 1:
          root, ext = os.path.splitext(fi_path)
          safe_t = "".join(
              c if (c.isalnum() or c in "-_") else "_" for c in str(t_col)
          )
          fi_path = f"{root}_{safe_t}{ext or '.png'}"

        target_attr_entry = best_entry
        if target_attr_entry.get("is_fingerprint", False):
          interp_rows = summary_df[
              ~summary_df["Feature_Set"]
              .astype(str)
              .str.contains(
                  r"FP|Fingerprint|ecfp|morgan", case=False, regex=True
              )
          ]
          if not interp_rows.empty:
            top_interp_row = interp_rows.iloc[0]
            interp_key = (
                f"{top_interp_row['Feature_Set']}__{top_interp_row['Model']}"
            )
            target_attr_entry = trained_models.get(interp_key)
            match resolved_task:
              case TaskType.CLASSIFICATION:
                interp_metric = float(
                    top_interp_row.get(
                        "Train_CV_ROC_AUC",
                        top_interp_row.get("CV_ROC_AUC", 0.0),
                    )
                )
                metric_txt = f"CV ROC-AUC = {interp_metric:.3f}"
              case TaskType.REGRESSION:
                interp_metric = float(
                    top_interp_row.get(
                        "Train_CV_R2", top_interp_row.get("CV_R2", 0.0)
                    )
                )
                metric_txt = f"CV R² = {interp_metric:.3f}"
              case _:
                raise ValueError(
                    f"Unsupported resolved_task {resolved_task!r}; expected"
                    f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
                )
            print(
                f"\n[Notice] Winning model '{best_key}' uses anonymous"
                " fingerprint bit hashes (uninformative for attribution).\n"
                "Selected top interpretable continuous descriptor model"
                f" '{interp_key}' ({metric_txt}) for feature attribution."
            )
          else:
            print(
                "\n[Notice] No interpretable continuous descriptor model"
                f" available for target '{t_col}'; suppressing anonymous"
                " fingerprint bit attribution.",
                file=sys.stderr,
            )
            target_attr_entry = None

        if target_attr_entry is not None:
          if not plot_feature_importance(
              target_attr_entry, fi_path, target_name=t_col
          ):
            print(
                "WARNING: no feature attribution could be computed for "
                f"'{target_attr_entry.get('model_name')}' on target '{t_col}'; "
                f"no plot was written to {fi_path}.",
                file=sys.stderr,
            )

      if best_entry is not None:
        cls_labels = best_entry.get("class_labels") or target_class_labels
        id_cands = _match_columns_case_insensitive(
            list(feat_df.columns),
            ((args.id_col,) if args.id_col else ()) + _ID_COL_CANDIDATES,
        )
        smi_cands = _match_columns_case_insensitive(
            list(feat_df.columns),
            _RAW_FIRST_SMILES_COLS
            + ((actual_smiles_col,) if actual_smiles_col else ()),
        )
        all_best_predictions.extend(
            _collect_best_model_split_predictions(
                best_entry,
                target_col=t_col,
                resolved_task=resolved_task,
                best_row=best_row,
                id_cands=id_cands,
                smi_cands=smi_cands,
                cls_labels=cls_labels,
            )
        )

        # Prospective predictions for unlabeled/patent rows missing this target.
        unlabeled_df = feat_df.loc[~keep_mask].copy().reset_index(drop=True)
        try:
          all_best_predictions.extend(
              _score_prospective_unlabeled_rows(
                  unlabeled_df,
                  best_entry,
                  target_col=t_col,
                  resolved_task=resolved_task,
                  actual_smiles_col=actual_smiles_col,
                  best_row=best_row,
                  id_cands=id_cands,
                  smi_cands=smi_cands,
                  cls_labels=cls_labels,
              )
          )
        except Exception as e:
          print(
              "  [!] Warning: Could not prospectively score unlabeled rows"
              f" for {t_col}: {e}"
          )

    preferred_linear = [
        k
        for k, v in trained_models.items()
        if ("Ridge" in k or "LogisticRegressionCV" in k)
        and not v.get("is_fingerprint", False)
        and v.get("input_mode", "tabular") == "tabular"
        and np.isfinite(v.get("cv_r2", -999.0))
        and v.get("cv_r2", -999.0) > -1.0
    ]
    linear_models = preferred_linear or [
        k
        for k, v in trained_models.items()
        if not v.get("is_fingerprint", False)
        and v.get("input_mode", "tabular") == "tabular"
        and hasattr(unwrap_custom_estimator(v.get("model")), "coef_")
        and np.isfinite(v.get("cv_r2", -999.0))
        and v.get("cv_r2", -999.0) > -1.0
    ]
    if linear_models:
      best_linear_key = max(
          linear_models, key=lambda k: trained_models[k].get("cv_r2", -999)
      )
      try:
        attrib_df = compute_feature_attribution(trained_models[best_linear_key])
        if not attrib_df.empty:
          print(
              "\n=== STANDARDIZED FEATURE COEFFICIENTS (β) FOR"
              f" {t_col} ({best_linear_key}) ==="
          )
          print("| Rank | Descriptor / Feature | Standardized β | Direction |")
          print("| :--- | :--- | :--- | :--- |")
          coef_records = []
          pos_dir_lbl = (
              "Increases P(Positive) (+)"
              if resolved_task == TaskType.CLASSIFICATION
              else "Increases Potency (+)"
          )
          neg_dir_lbl = (
              "Decreases P(Positive) (-)"
              if resolved_task == TaskType.CLASSIFICATION
              else "Decreases Potency (-)"
          )
          for rk, (_, ar) in enumerate(attrib_df.iterrows(), 1):
            beta_val = float(ar["Importance"])
            direction = pos_dir_lbl if beta_val > 0 else neg_dir_lbl
            coef_records.append({
                "Rank": rk,
                "Target": t_col,
                "Linear_Model": best_linear_key,
                "Feature": str(ar["Feature"]),
                "Standardized_Beta": round(beta_val, 5),
                "Direction": direction,
            })
            if rk <= args.top_k:
              print(
                  f"| {rk} | `{ar['Feature']}` | {beta_val:+.4f} | {direction}"
                  " |"
              )
          if len(attrib_df) > args.top_k:
            print(
                f"Showing top {min(args.top_k, len(attrib_df))} of"
                f" {len(attrib_df)} features (all {len(attrib_df)} features"
                " saved to CSV/JSON)."
            )
          all_standardized_coefficients[t_col] = coef_records
          if args.output_csv:
            coef_csv = (
                os.path.splitext(args.output_csv)[0] + "_coefficients.csv"
            )
            pd.DataFrame(coef_records).to_csv(coef_csv, index=False)
            print(f"Saved standardized feature coefficients CSV to: {coef_csv}")
      except Exception:
        pass
      if args.plot_coefficients:
        if len(target_cols) == 1:
          out_coef = args.plot_coefficients
        else:
          base, ext = os.path.splitext(args.plot_coefficients)
          out_coef = f"{base}_{t_col}{ext}"
        print(f"Saving top feature weights for {t_col} to: {out_coef}")
        plot_model_coefficients(trained_models[best_linear_key], out_coef)
    elif args.plot_coefficients:
      print(
          "Notice: No interpretable continuous linear models found for"
          " coefficient plotting."
      )

  if not all_summaries:
    print(
        "Error: No endpoints had enough valid observations to benchmark.",
        file=sys.stderr,
    )
    sys.exit(1)

  master_summary_df = pd.concat(all_summaries, ignore_index=True)
  os.makedirs(
      os.path.dirname(os.path.abspath(args.output_csv)) or ".", exist_ok=True
  )
  master_summary_df.to_csv(args.output_csv, index=False)
  print("\n### Multi-Target Congeneric ML Benchmark Summary\n")
  disp_cols = list(
      pd.Index(_SUMMARY_DISPLAY_COLS).intersection(master_summary_df.columns)
  )
  if not disp_cols:
    disp_cols = list(master_summary_df.columns)[:8]
  print("| " + " | ".join(disp_cols) + " |")
  print("| " + " | ".join(":---" for _ in disp_cols) + " |")
  for _, mrow in master_summary_df[disp_cols].iterrows():
    cells = []
    for cname in disp_cols:
      v = mrow[cname]
      if isinstance(v, (float, np.floating)) and np.isfinite(v):
        cells.append(f"{float(v):.3f}")
      elif pd.isna(v):
        cells.append("—")
      else:
        cells.append(str(v))
    print("| " + " | ".join(cells) + " |")
  print(f"\nFull benchmark saved to: {args.output_csv}")

  # Save Tukey HSD statistical tiering
  if all_tier_tables:
    tukey_path = (
        args.output_tukey
        or os.path.splitext(args.output_csv)[0] + "_tukey_tiers.csv"
    )
    master_tier_df = pd.concat(all_tier_tables, ignore_index=True)
    os.makedirs(
        os.path.dirname(os.path.abspath(tukey_path)) or ".", exist_ok=True
    )
    master_tier_df.to_csv(tukey_path, index=False)
    print(f"Tukey HSD model tiering saved to: {tukey_path}")

  # Save predictions
  pred_path = (
      args.output_predictions
      if args.output_predictions
      else os.path.splitext(args.output_csv)[0] + "_predictions.csv"
  )
  if all_best_predictions:
    pred_df = pd.DataFrame(all_best_predictions)
    os.makedirs(
        os.path.dirname(os.path.abspath(pred_path)) or ".", exist_ok=True
    )
    pred_df.to_csv(pred_path, index=False)
    print(f"Saved predictions to: {pred_path}")

    if args.plot_parity:
      cls_targets = [
          t
          for t, meta in per_target_split_meta.items()
          if meta.get("task_type") == TaskType.CLASSIFICATION
      ]
      reg_targets = [
          t
          for t, meta in per_target_split_meta.items()
          if meta.get("task_type") != TaskType.CLASSIFICATION
      ]

      if cls_targets and not reg_targets:
        try:
          _render_classification_roc_pr(pred_df, args.plot_parity)
        except Exception as e:
          print(f"Could not render classification ROC/PR plot: {e}", flush=True)
      else:
        reg_pred_df = pred_df[pred_df["Target"].isin(reg_targets)].copy()
        if cls_targets:
          base_p, ext_p = os.path.splitext(args.plot_parity)
          try:
            _render_classification_roc_pr(
                pred_df[pred_df["Target"].isin(cls_targets)],
                f"{base_p}_roc_pr{ext_p or '.png'}",
            )
          except Exception as e:
            print(
                f"Could not render classification ROC/PR plot: {e}", flush=True
            )
        try:
          plot_archetypes.plot_multi_target_parity(
              df=reg_pred_df,
              target_col="Target",
              exp_col="Actual",
              pred_col="Predicted",
              output_png=args.plot_parity,
          )
          print(
              "Saved multi-target parity grid to:"
              f" {os.path.abspath(args.plot_parity)}",
              flush=True,
          )
          print(
              "  Markdown embed: ![Multi-Target Parity"
              f" Grid]({os.path.abspath(args.plot_parity)})",
              flush=True,
          )
        except Exception as e:
          print(f"Could not render parity plot: {e}", flush=True)

  # Save metrics JSON deliverable with top-level contract aliases
  if args.output_metrics:
    models_dict = {}
    best_test_r2_val = None
    best_test_entry = None
    best_test_auc_val = None
    best_test_cls_entry = None
    for _, r in master_summary_df.iterrows():
      m_key = f"{r['Feature_Set']}__{r['Model']}"
      if len(target_cols) > 1 and "Target" in r:
        m_key = f"{r['Target']}__{m_key}"
      r_task = (
          str(r["Task_Type"])
          if "Task_Type" in r and pd.notna(r["Task_Type"])
          else TaskType.REGRESSION
      )
      match r_task:
        case TaskType.CLASSIFICATION:
          m_data: Dict[str, Any] = {
              "target": r.get("Target"),
              "task_type": TaskType.CLASSIFICATION,
              "feature_set": r["Feature_Set"],
              "model": r["Model"],
              "train_cv_roc_auc": float(
                  r.get("Train_CV_ROC_AUC", r.get("CV_ROC_AUC", 0.0))
              ),
              "train_cv_pr_auc": float(
                  r.get("Train_CV_PR_AUC", r.get("CV_PR_AUC", 0.0))
              ),
              "train_cv_brier": float(
                  r.get("Train_CV_Brier", r.get("Brier_Score", 0.0))
              ),
          }
          if "Test_ROC_AUC" in r and pd.notna(r["Test_ROC_AUC"]):
            t_auc = float(r["Test_ROC_AUC"])
            m_data["test_roc_auc"] = t_auc
            m_data["roc_auc"] = t_auc
            m_data["test_pr_auc"] = (
                float(r["Test_PR_AUC"])
                if pd.notna(r.get("Test_PR_AUC"))
                else None
            )
            m_data["test_mcc"] = (
                float(r["Test_MCC"]) if pd.notna(r.get("Test_MCC")) else None
            )
            m_data["test_brier"] = (
                float(r["Test_Brier"])
                if pd.notna(r.get("Test_Brier"))
                else None
            )
            if best_test_auc_val is None or t_auc > best_test_auc_val:
              best_test_auc_val = t_auc
              best_test_cls_entry = m_data
        case TaskType.REGRESSION:
          m_data = {
              "target": r.get("Target"),
              "task_type": TaskType.REGRESSION,
              "feature_set": r["Feature_Set"],
              "model": r["Model"],
              "train_cv_r2": float(r.get("Train_CV_R2", r.get("CV_R2", 0.0))),
              "train_cv_rmse": (
                  float(r.get("Train_CV_RMSE", 0.0))
                  if "Train_CV_RMSE" in r and pd.notna(r["Train_CV_RMSE"])
                  else None
              ),
          }
          if "Test_R2" in r and pd.notna(r["Test_R2"]):
            t_r2 = float(r["Test_R2"])
            m_data["test_r2"] = t_r2
            m_data["r2"] = t_r2
            m_data["rmse"] = (
                float(r.get("Test_RMSE", 0.0))
                if pd.notna(r.get("Test_RMSE"))
                else None
            )
            m_data["mae"] = (
                float(r.get("Test_MAE", 0.0))
                if pd.notna(r.get("Test_MAE"))
                else None
            )
            m_data["spearman"] = (
                float(r.get("Test_Spearman_rho", 0.0))
                if pd.notna(r.get("Test_Spearman_rho"))
                else None
            )
            m_data["spearman_rho"] = m_data["spearman"]
            if best_test_r2_val is None or t_r2 > best_test_r2_val:
              best_test_r2_val = t_r2
              best_test_entry = m_data
        case _:
          raise ValueError(
              f"Unsupported task_type {r_task!r}; expected"
              f" {TaskType.REGRESSION!r} or {TaskType.CLASSIFICATION!r}."
          )
      models_dict[m_key] = m_data

    best_target_name = (
        best_test_entry.get("target")
        if best_test_entry is not None
        else (
            best_test_cls_entry.get("target")
            if best_test_cls_entry is not None
            else None
        )
    )
    if best_target_name and best_target_name in per_target_split_meta:
      rep_meta = per_target_split_meta[best_target_name]
    elif per_target_split_meta:
      rep_meta = next(iter(per_target_split_meta.values()))
    else:
      rep_meta = {
          "strategy": chosen_strategy,
          "task_type": TaskType.REGRESSION,
          "temporal_meta": last_temporal_metadata,
          "n_test": len(test_df) if test_df is not None else 0,
      }
    rep_strategy = rep_meta["strategy"]
    rep_n_test = int(rep_meta["n_test"])
    metrics_payload: Dict[str, Any] = {}
    metrics_payload["task_type"] = rep_meta.get(
        "task_type", TaskType.REGRESSION
    )
    if "regime" in rep_meta:
      metrics_payload["regime"] = rep_meta["regime"]
    if "regime_config" in rep_meta:
      metrics_payload["regime_config"] = rep_meta["regime_config"]
    if rep_meta.get("n_val", 0) > 0:
      metrics_payload["n_val"] = int(rep_meta["n_val"])
    metrics_payload["split_strategy"] = (
        rep_strategy
        if rep_strategy != "random"
        else "random (POTENTIAL DATA LEAKAGE RISK)"
    )
    if rep_strategy == "time" and rep_meta["temporal_meta"] is not None:
      metrics_payload.update(rep_meta["temporal_meta"])
    if rep_strategy == "random":
      metrics_payload["data_leakage_warning"] = (
          "Random splitting on congeneric series risks leaking identical"
          " scaffolds between train and test sets, inflating test metrics."
      )
    if rep_meta.get("split_leakage_audit") is not None:
      metrics_payload["split_leakage_audit"] = rep_meta["split_leakage_audit"]
    if len(per_target_split_meta) > 1:
      metrics_payload["per_target_splits"] = per_target_split_meta
    if best_test_entry is not None:
      metrics_payload["best_model"] = str(best_test_entry["model"])
      metrics_payload["test_r2"] = float(best_test_entry["test_r2"])
      metrics_payload["held_out_test_r2"] = float(best_test_entry["test_r2"])
      metrics_payload["r2_test"] = float(best_test_entry["test_r2"])
      metrics_payload["held_out_test"] = {
          "best_model": (
              f"{best_test_entry['feature_set']}__{best_test_entry['model']}"
          ),
          "r2": float(best_test_entry["test_r2"]),
          "test_r2": float(best_test_entry["test_r2"]),
          "rmse": best_test_entry.get("rmse"),
          "mae": best_test_entry.get("mae"),
          "spearman_rho": best_test_entry.get("spearman_rho"),
          "spearman": best_test_entry.get("spearman"),
          "n_test": rep_n_test,
          "dof": max(0, rep_n_test - 2) if rep_n_test > 0 else 0,
      }
    if best_test_cls_entry is not None:
      metrics_payload.setdefault(
          "best_model", str(best_test_cls_entry["model"])
      )
      metrics_payload["roc_auc"] = float(best_test_cls_entry["test_roc_auc"])
      metrics_payload["test_roc_auc"] = float(
          best_test_cls_entry["test_roc_auc"]
      )
      metrics_payload["held_out_test_roc_auc"] = float(
          best_test_cls_entry["test_roc_auc"]
      )
      metrics_payload["pr_auc"] = best_test_cls_entry.get("test_pr_auc")
      metrics_payload["mcc"] = best_test_cls_entry.get("test_mcc")
      metrics_payload["brier"] = best_test_cls_entry.get("test_brier")
      metrics_payload["held_out_test_classification"] = {
          "best_model": (
              f"{best_test_cls_entry['feature_set']}__{best_test_cls_entry['model']}"
          ),
          "roc_auc": float(best_test_cls_entry["test_roc_auc"]),
          "pr_auc": best_test_cls_entry.get("test_pr_auc"),
          "mcc": best_test_cls_entry.get("test_mcc"),
          "brier": best_test_cls_entry.get("test_brier"),
          "n_test": rep_n_test,
      }
    metrics_payload["models"] = models_dict
    if all_standardized_coefficients:
      metrics_payload["standardized_feature_coefficients"] = (
          all_standardized_coefficients
      )
    os.makedirs(
        os.path.dirname(os.path.abspath(args.output_metrics)) or ".",
        exist_ok=True,
    )
    with open(args.output_metrics, "w", encoding="utf-8") as f:
      json.dump(metrics_payload, f, indent=2)
    print(f"Saved metrics JSON deliverable to: {args.output_metrics}")


if __name__ == "__main__":
  sys.modules.setdefault("congeneric_series_ml", sys.modules[__name__])
  main()
