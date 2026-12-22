# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "numpy",
#     "pandas",
#     "rdkit",
# ]
# ///
"""Dataset scale regime resolution and configuration for cheminformatics_ml.

Defines three explicit sample-size regimes (`small`, `medium`, `large`) with
transparent, 100%-configurable CLI and Python overrides for outer partitioning,
inner cross-validation, model capacity, exact kernel/GP sample guards, 3D
conformer embedding, fingerprint topology, and Tukey HSD practical equivalence
margins:

- `small` (`N < small_n_max`, default `N < 100`):
  Nested K-fold CV (`N < nested_max_n`, default `< 30`) or adaptive scaffold /
  temporal holdout (`N >= 30`), LOOCV (`N_train <= 30`) or 5-fold scaffold CV,
  regularized shallow ensembles, 2D + fingerprint fast mode by default on 2D
  SMILES (`--enable-3d` or `--max-3d-samples` opts in; supplied 3D conformers
  auto-enable), and exact statistical Tukey HSD (`equivalence_margin = 0.0`).
- `medium` (`small_n_max <= N < large_n_min`, default `100 <= N < 1,000`):
  Proportional `80/20` scaffold or temporal holdout (avoiding `sqrt(N)` holdout
  collapse), 5-fold scaffold-grouped inner CV (`GroupKFold` /
  `StratifiedGroupKFold`), expanded tree depth + `HistGradientBoosting` + inner
  hyperparameter tuning, 3D descriptors opt-in (`max_3d_samples = 0` by
  default), and practical equivalence margin `0.02` (`0.005` for
  classification).
- `large` (`N >= large_n_min`, default `N >= 1,000`):
  Three-way `80/10/10` `train / val / test` scaffold or temporal partition with
  single-fit validation evaluation (`cv_strategy='val'`), `HistGradientBoosting`
  with early stopping + full-depth `RandomForest`, Gaussian Processes permitted
  above `3,000` up to `max_gp_samples` (`10,000`) and guarded above `10,000`
  (alongside `SVR`/`SVC` above `max_svr_samples = 10,000`), 3D conformer
  embedding skipped by default (`mode_3d='auto'`), and practical equivalence
  margin `0.05` (`0.01` for classification).
"""

import argparse
from dataclasses import asdict, dataclass
import gzip
import importlib
import json
import math
import sys
from typing import Any, Final

import pandas as pd

REGIME_CHOICES: Final[tuple[str, ...]] = ("auto", "small", "medium", "large")
MODEL_CAPACITY_CHOICES: Final[tuple[str, ...]] = (
    "auto",
    "small",
    "medium",
    "large",
)
MODE_3D_CHOICES: Final[tuple[str, ...]] = ("auto", "on", "off")
CV_STRATEGY_CHOICES: Final[tuple[str, ...]] = (
    "auto",
    "loo",
    "kfold",
    "scaffold_kfold",
    "val",
)

DEFAULT_SMALL_N_MAX: Final[int] = 100
DEFAULT_LARGE_N_MIN: Final[int] = 1000
DEFAULT_NESTED_MAX_N: Final[int] = 30
DEFAULT_AUTO_LOOCV_MAX_SAMPLES: Final[int] = 30
DEFAULT_EXPLICIT_LOOCV_MAX_SAMPLES: Final[int] = 40
DEFAULT_LARGE_COHORT_CV_FOLDS: Final[int] = 5
DEFAULT_MAX_3D_SAMPLES: Final[int] = 0
# Gaussian Process Cholesky factorization scales as O(N^3) time and O(N^2) RAM:
# tractable through 3K-10K molecules on modern CPUs, guarded strictly > 10,000.
DEFAULT_MAX_GP_SAMPLES: Final[int] = 10000
DEFAULT_MAX_SVR_SAMPLES: Final[int] = 10000
DEFAULT_MORGAN_FP_BITS: Final[int] = 2048
DEFAULT_MORGAN_FP_RADIUS: Final[int] = 2

# Practical equivalence margins on paired |y - y_hat| for Tukey HSD tiering:
# 0.05 pIC50 (~12% IC50 shift) sits well inside biochemical assay replicate
# variability (~0.15-0.30 log units), preventing overpowered large-N splits of
# practically tied models while keeping small-N behavior unchanged (0.0).
DEFAULT_EQUIV_MARGIN_SMALL: Final[float] = 0.0
DEFAULT_EQUIV_MARGIN_MEDIUM_REG: Final[float] = 0.02
DEFAULT_EQUIV_MARGIN_MEDIUM_CLS: Final[float] = 0.005
DEFAULT_EQUIV_MARGIN_LARGE_REG: Final[float] = 0.05
DEFAULT_EQUIV_MARGIN_LARGE_CLS: Final[float] = 0.01


def parse_equivalence_margin(
    value: str | float | int | None,
    *,
    regime: str,
    task_type: str = "regression",
) -> float:
  """Resolves `'auto'` or a numeric equivalence margin for Tukey HSD tiering.

  Args:
    value: `'auto'`, `None`, or a non-negative float / numeric string.
    regime: Resolved scale regime (`'small'`, `'medium'`, or `'large'`).
    task_type: `'regression'` or `'classification'`.

  Returns:
    Non-negative equivalence margin in endpoint error units.

  Raises:
    ValueError: If `value` is negative, non-finite, or unparseable.
  """
  if value is None or (
      isinstance(value, str) and value.strip().lower() == "auto"
  ):
    is_cls = task_type == "classification"
    if regime == "small":
      return DEFAULT_EQUIV_MARGIN_SMALL
    if regime == "medium":
      return (
          DEFAULT_EQUIV_MARGIN_MEDIUM_CLS
          if is_cls
          else DEFAULT_EQUIV_MARGIN_MEDIUM_REG
      )
    if regime == "large":
      return (
          DEFAULT_EQUIV_MARGIN_LARGE_CLS
          if is_cls
          else DEFAULT_EQUIV_MARGIN_LARGE_REG
      )
    raise ValueError(f"Unknown resolved regime: {regime!r}")

  if isinstance(value, bool):
    raise ValueError(
        "equivalence_margin must be 'auto' or a non-negative float; got"
        f" {value!r}."
    )
  try:
    parsed = float(value)
  except (TypeError, ValueError) as exc:
    raise ValueError(
        "equivalence_margin must be 'auto' or a non-negative float; got"
        f" {value!r}."
    ) from exc
  if not math.isfinite(parsed) or parsed < 0.0:
    raise ValueError(
        f"equivalence_margin must be finite and >= 0.0; got {parsed!r}."
    )
  return parsed


def resolve_3d_featurization(
    n_samples: int,
    *,
    mode_3d: str = "auto",
    skip_3d: bool = False,
    enable_3d: bool = False,
    max_3d_samples: int = DEFAULT_MAX_3D_SAMPLES,
    has_supplied_3d: bool = False,
    pure_smiles_only: bool = False,
) -> tuple[bool, str]:
  """Resolves whether 3D ETKDGv3/MMFF94 conformer descriptors should be computed.

  Args:
    n_samples: Number of parseable molecules in the input table.
    mode_3d: `'auto'`, `'on'`, or `'off'`.
    skip_3d: Legacy `--skip-3d` boolean override forcing `'off'`.
    enable_3d: Explicit `--enable-3d` boolean override forcing `'on'`.
    max_3d_samples: Maximum molecule count for automatic 3D embedding when
      `mode_3d == 'auto'` (`0` disables automatic 2D-SMILES embedding unless
      `has_supplied_3d` is True).
    has_supplied_3d: True when all valid input rows carry supplied 3D SDF
      conformers.
    pure_smiles_only: True when only SMILES-native models with zero tabular
      columns are active, in which case tabular/3D descriptors are unneeded.

  Returns:
    Tuple `(compute_3d, effective_mode)` where `effective_mode` is `'auto'`,
    `'on'`, or `'off'`.

  Raises:
    ValueError: If conflicting flags or invalid parameters are supplied.
  """
  if skip_3d and enable_3d:
    raise ValueError("Cannot specify both --skip-3d and --enable-3d.")
  if isinstance(max_3d_samples, bool) or max_3d_samples < 0:
    raise ValueError(
        "max_3d_samples must be a non-negative integer; got"
        f" {max_3d_samples!r}."
    )
  norm_mode = str(mode_3d).strip().lower()
  if norm_mode not in MODE_3D_CHOICES:
    raise ValueError(
        f"3d_mode must be one of {MODE_3D_CHOICES}; got {mode_3d!r}."
    )
  if enable_3d and norm_mode == "off":
    raise ValueError("Cannot combine --enable-3d with --3d-mode off.")
  if skip_3d and norm_mode == "on":
    raise ValueError("Cannot combine --skip-3d with --3d-mode on.")
  if pure_smiles_only or skip_3d:
    return False, "off"
  if enable_3d or norm_mode == "on":
    return True, "on"
  if norm_mode == "off":
    return False, "off"
  return (
      bool(
          has_supplied_3d
          or (max_3d_samples > 0 and n_samples <= max_3d_samples)
      ),
      "auto",
  )


@dataclass(frozen=True, kw_only=True)
class RegimeConfig:
  """Resolved dataset-scale regime and modeling configuration for one endpoint.

  Attributes:
    regime: Active dataset-scale tier (`'small'`, `'medium'`, or `'large'`).
    requested_regime: Caller-requested regime (`'auto'`, `'small'`, `'medium'`,
      or `'large'`).
    n_samples: Labeled observation count for the target endpoint.
    small_n_max: Exclusive upper sample-count bound for the `'small'` regime.
    large_n_min: Inclusive lower sample-count bound for the `'large'` regime.
    nested_max_n: Exclusive sample-count ceiling for automatic nested CV in
      `'small'`.
    split_strategy: Outer data-partitioning strategy (`'scaffold'`, `'time'`,
      `'random'`, `'nested'`, `'custom'`, or `'none'`).
    test_ratio: Held-out test fraction in `[0.0, 1.0)`, or `0.0` when unused.
    val_ratio: Held-out validation fraction in `[0.0, 1.0)`, or `0.0` when
      unused.
    cv_strategy: Inner model-selection protocol (`'loo'`, `'kfold'`,
      `'scaffold_kfold'`, or `'val'`).
    cv_folds: Fold count for inner K-Fold or outer nested CV.
    model_capacity: Candidate estimator capacity tier (`'small'`, `'medium'`, or
      `'large'`).
    tune_hyperparameters: Whether inner grid-search tuning is enabled.
    compute_3d: Whether 3D conformer descriptors are computed for this run.
    mode_3d: Effective 3D descriptor mode (`'auto'`, `'on'`, or `'off'`).
    max_3d_samples: Maximum molecule count for automatic 3D conformer embedding.
    include_gp: Whether exact Gaussian Process baselines are enabled.
    max_gp_samples: Maximum training sample count for exact Gaussian Process
      models.
    max_svr_samples: Maximum training sample count for exact RBF SVR and SVC
      models.
    equivalence_margin: Non-negative practical equivalence margin for Tukey HSD
      tiering, in endpoint error units.
    fp_bits: Morgan fingerprint bit-vector length.
    fp_radius: Morgan fingerprint topological radius.
    fp_chirality: Whether Morgan fingerprints encode tetrahedral and E/Z
      chirality.
    fp_counts: Whether Morgan fingerprints store substructure counts rather than
      binary bits.
  """

  regime: str
  requested_regime: str
  n_samples: int
  small_n_max: int
  large_n_min: int
  nested_max_n: int
  split_strategy: str
  test_ratio: float
  val_ratio: float
  cv_strategy: str
  cv_folds: int
  model_capacity: str
  tune_hyperparameters: bool
  compute_3d: bool
  mode_3d: str
  max_3d_samples: int
  include_gp: bool
  max_gp_samples: int
  max_svr_samples: int
  equivalence_margin: float
  fp_bits: int
  fp_radius: int
  fp_chirality: bool
  fp_counts: bool

  def to_dict(self) -> dict[str, Any]:
    """Returns a JSON-serializable dictionary of all resolved regime settings."""
    return asdict(self)


def _require_min_int(name: str, val: int, min_val: int) -> int:
  if isinstance(val, bool) or val < min_val:
    raise ValueError(f"{name} must be an int >= {min_val}; got {val!r}.")
  return int(val)


def _require_unit_fraction(name: str, val: float | None) -> float | None:
  if val is None:
    return None
  if isinstance(val, bool) or not math.isfinite(val) or val < 0.0 or val >= 1.0:
    raise ValueError(f"{name} must lie in [0.0, 1.0); got {val!r}.")
  return float(val)


def resolve_regime_config(
    n_samples: int,
    *,
    regime: str = "auto",
    small_n_max: int = DEFAULT_SMALL_N_MAX,
    large_n_min: int = DEFAULT_LARGE_N_MIN,
    nested_max_n: int = DEFAULT_NESTED_MAX_N,
    split_method: str = "auto",
    has_custom_split_col: bool = False,
    has_custom_val_split: bool = False,
    has_time_cutoff: bool = False,
    has_temporal_coverage: bool = False,
    n_dated: int = 0,
    test_split: float | None = None,
    val_split: float | None = None,
    cv_strategy: str = "auto",
    n_splits: int | None = None,
    model_capacity: str = "auto",
    tune: bool | None = None,
    compute_3d: bool | None = None,
    mode_3d: str = "auto",
    max_3d_samples: int = DEFAULT_MAX_3D_SAMPLES,
    has_supplied_3d: bool = False,
    include_gp: bool = False,
    max_gp_samples: int = DEFAULT_MAX_GP_SAMPLES,
    max_svr_samples: int = DEFAULT_MAX_SVR_SAMPLES,
    equivalence_margin: str | float | int | None = "auto",
    task_type: str = "regression",
    fp_bits: int = DEFAULT_MORGAN_FP_BITS,
    fp_radius: int = DEFAULT_MORGAN_FP_RADIUS,
    fp_chirality: bool = False,
    fp_counts: bool = False,
) -> RegimeConfig:
  """Resolves the active scale regime and all modeling defaults / overrides.

  Every parameter set to `'auto'` or `None` adapts to the resolved regime
  (`small`, `medium`, or `large`), while any explicit value overrides that
  specific knob without altering orthogonal regime defaults.

  Args:
    n_samples: Number of labeled observations for the active target endpoint.
    regime: `'auto'`, `'small'`, `'medium'`, or `'large'`.
    small_n_max: Upper exclusive sample-count boundary for `small` (`N <
      small_n_max`).
    large_n_min: Lower inclusive sample-count boundary for `large` (`N >=
      large_n_min`).
    nested_max_n: Upper exclusive sample-count boundary for automatic nested CV
      in `small` (`N < nested_max_n`).
    split_method: Requested outer split strategy (`'auto'`, `'scaffold'`,
      `'time'`, `'random'`, `'nested'`, `'custom'`, or `'none'`).
    has_custom_split_col: True when a pre-assigned `--split-col` is active.
    has_custom_val_split: True when `--split-col` explicitly includes `'val'`.
    has_time_cutoff: True when `--time-cutoff` was supplied.
    has_temporal_coverage: True when `>= 80%` of rows have `>= 2` valid dates.
    n_dated: Count of valid dated rows (used for small-N temporal test sizing).
    test_split: Explicit held-out test fraction (`0.0` for pure CV), or `None`.
    val_split: Explicit held-out validation fraction, or `None`.
    cv_strategy: Inner validation strategy (`'auto'`, `'loo'`, `'kfold'`,
      `'scaffold_kfold'`, or `'val'`).
    n_splits: Explicit inner CV fold count, or `None` (`5` in `small`/`medium`,
      `3` in `large`).
    model_capacity: Candidate zoo capacity tier (`'auto'`, `'small'`,
      `'medium'`, or `'large'`).
    tune: Explicit inner hyperparameter tuning toggle, or `None` (regime
      default).
    compute_3d: Whether 3D descriptors are active for this run.
    mode_3d: Resolved 3D mode (`'auto'`, `'on'`, `'off'`).
    max_3d_samples: Auto-3D molecule threshold.
    include_gp: Whether to add built-in Gaussian Process baseline up to
      `max_gp_samples`.
    max_gp_samples: Maximum training sample count allowed for exact Gaussian
      Process models (`10,000` by default; `> 3,000` is permitted).
    max_svr_samples: Maximum training sample count allowed for exact RBF `SVR` /
      `SVC` (`10,000` by default).
    equivalence_margin: `'auto'` or non-negative float for Tukey HSD tiering.
    task_type: `'regression'` or `'classification'`.
    fp_bits: Morgan fingerprint bit width.
    fp_radius: Morgan fingerprint topological radius.
    fp_chirality: Whether Morgan fingerprints encode tetrahedral/E-Z chirality.
    fp_counts: Whether Morgan fingerprints store substructure counts instead of
      binary bits.

  Returns:
    Frozen `RegimeConfig` instance capturing all resolved settings.

  Raises:
    ValueError: If thresholds, split fractions, or enum choices are invalid.
  """
  _require_min_int("small_n_max", small_n_max, 4)
  if isinstance(large_n_min, bool) or large_n_min <= small_n_max:
    raise ValueError(
        f"large_n_min ({large_n_min}) must be strictly greater than"
        f" small_n_max ({small_n_max})."
    )
  _require_min_int("nested_max_n", nested_max_n, 2)
  _require_min_int("max_gp_samples", max_gp_samples, 0)
  _require_min_int("max_svr_samples", max_svr_samples, 0)
  _require_min_int("fp_bits", fp_bits, 1)
  _require_min_int("fp_radius", fp_radius, 0)

  req_regime = str(regime).strip().lower()
  if req_regime not in REGIME_CHOICES:
    raise ValueError(f"regime must be one of {REGIME_CHOICES}; got {regime!r}.")
  if req_regime == "auto":
    if n_samples < small_n_max:
      resolved_regime = "small"
    elif n_samples < large_n_min:
      resolved_regime = "medium"
    else:
      resolved_regime = "large"
  else:
    resolved_regime = req_regime

  req_cap = str(model_capacity).strip().lower()
  if req_cap not in MODEL_CAPACITY_CHOICES:
    raise ValueError(
        f"model_capacity must be one of {MODEL_CAPACITY_CHOICES}; got"
        f" {model_capacity!r}."
    )
  resolved_capacity = resolved_regime if req_cap == "auto" else req_cap

  req_cv = str(cv_strategy).strip().lower()
  if req_cv not in CV_STRATEGY_CHOICES:
    raise ValueError(
        f"cv_strategy must be one of {CV_STRATEGY_CHOICES}; got"
        f" {cv_strategy!r}."
    )

  resolved_folds = (
      _require_min_int("n_splits", n_splits, 2)
      if n_splits is not None
      else (3 if resolved_regime == "large" else 5)
  )
  _require_unit_fraction("test_split", test_split)
  _require_unit_fraction("val_split", val_split)

  # Outer partitioning strategy
  norm_split = str(split_method).strip().lower()
  if has_custom_split_col:
    chosen_split = "custom"
  elif norm_split != "auto":
    chosen_split = norm_split
  elif test_split is not None and test_split == 0.0:
    chosen_split = "none"
  elif has_time_cutoff or has_temporal_coverage:
    chosen_split = "time"
  elif resolved_regime == "small" and n_samples < nested_max_n:
    chosen_split = "nested"
  else:
    chosen_split = "scaffold"

  # Resolve test_ratio and val_ratio
  if chosen_split in ("nested", "custom", "none"):
    resolved_val_ratio = 0.0
    resolved_test_ratio = 0.0
  else:
    if val_split is not None:
      resolved_val_ratio = float(val_split)
    elif resolved_regime == "large" and chosen_split in ("scaffold", "time"):
      resolved_val_ratio = 0.10
    else:
      resolved_val_ratio = 0.0

    if test_split is not None and test_split > 0.0:
      resolved_test_ratio = float(test_split)
    elif chosen_split == "random":
      resolved_test_ratio = 0.20
    elif resolved_regime == "small":
      if chosen_split == "time":
        denom = max(1, n_dated if n_dated > 0 else n_samples)
        n_te = max(5, min(int(0.35 * denom), int(round(math.sqrt(denom)))))
        resolved_test_ratio = min(0.50, float(n_te) / float(denom))
      else:
        denom = max(1, n_samples)
        n_te = max(6, min(int(0.35 * denom), int(round(math.sqrt(denom)))))
        resolved_test_ratio = max(0.20, float(n_te) / float(denom))
        resolved_test_ratio = min(0.35, resolved_test_ratio)
    elif resolved_regime == "medium":
      resolved_test_ratio = 0.20
    else:
      resolved_test_ratio = 0.10 if resolved_val_ratio > 0.0 else 0.20

    if resolved_val_ratio + resolved_test_ratio >= 0.95:
      raise ValueError(
          f"Combined val_split ({resolved_val_ratio:.3f}) + test_split"
          f" ({resolved_test_ratio:.3f}) leaves insufficient training data"
          " (< 5%). Reduce --val-split or --test-split."
      )

  has_val_partition = resolved_val_ratio > 0.0 or (
      chosen_split == "custom" and has_custom_val_split
  )
  n_train_est = (
      n_samples
      if chosen_split in ("nested", "none", "custom")
      else max(
          2,
          int(
              round(
                  n_samples * (1.0 - resolved_val_ratio - resolved_test_ratio)
              )
          ),
      )
  )

  # Inner validation protocol
  if req_cv == "val" and not has_val_partition:
    raise ValueError(
        "cv_strategy='val' requires a non-empty validation partition (pass"
        " --val-split 0.10 or supply a 'val' label in --split-col)."
    )
  if req_cv != "auto":
    resolved_cv = req_cv
  elif has_val_partition:
    resolved_cv = "val"
  elif resolved_regime == "small" and n_train_est <= max(nested_max_n, 30):
    resolved_cv = "loo"
  elif chosen_split == "random":
    resolved_cv = "kfold"
  else:
    resolved_cv = "scaffold_kfold"

  resolved_tune = (
      bool(tune)
      if tune is not None
      else (resolved_regime == "medium" or chosen_split == "nested")
  )
  resolved_margin = parse_equivalence_margin(
      equivalence_margin, regime=resolved_regime, task_type=task_type
  )

  if compute_3d is None:
    resolved_compute_3d, resolved_mode_3d = resolve_3d_featurization(
        n_samples,
        mode_3d=mode_3d,
        max_3d_samples=max_3d_samples,
        has_supplied_3d=has_supplied_3d,
    )
  else:
    resolved_compute_3d = bool(compute_3d)
    resolved_mode_3d = mode_3d

  return RegimeConfig(
      regime=resolved_regime,
      requested_regime=req_regime,
      n_samples=int(n_samples),
      small_n_max=int(small_n_max),
      large_n_min=int(large_n_min),
      nested_max_n=int(nested_max_n),
      split_strategy=chosen_split,
      test_ratio=round(resolved_test_ratio, 6),
      val_ratio=round(resolved_val_ratio, 6),
      cv_strategy=resolved_cv,
      cv_folds=resolved_folds,
      model_capacity=resolved_capacity,
      tune_hyperparameters=resolved_tune,
      compute_3d=resolved_compute_3d,
      mode_3d=resolved_mode_3d,
      max_3d_samples=int(max_3d_samples),
      include_gp=bool(include_gp),
      max_gp_samples=int(max_gp_samples),
      max_svr_samples=int(max_svr_samples),
      equivalence_margin=resolved_margin,
      fp_bits=int(fp_bits),
      fp_radius=int(fp_radius),
      fp_chirality=bool(fp_chirality),
      fp_counts=bool(fp_counts),
  )


def format_regime_banner(cfg: RegimeConfig) -> str:
  """Formats a readable multi-line summary of the active scale regime."""
  regime_src = (
      f"auto (thresholds: small < {cfg.small_n_max}, large >="
      f" {cfg.large_n_min})"
      if cfg.requested_regime == "auto"
      else f"explicit (--regime {cfg.requested_regime})"
  )
  if cfg.split_strategy in ("scaffold", "time", "random"):
    tr_pct = max(0.0, 1.0 - cfg.val_ratio - cfg.test_ratio) * 100.0
    if cfg.val_ratio > 0.0:
      split_desc = (
          f"{cfg.split_strategy} (train/val/test ="
          f" {tr_pct:.0f}/{cfg.val_ratio*100:.0f}/{cfg.test_ratio*100:.0f}%)"
      )
    else:
      split_desc = (
          f"{cfg.split_strategy} (train/test ="
          f" {tr_pct:.0f}/{cfg.test_ratio*100:.0f}%)"
      )
  else:
    split_desc = cfg.split_strategy

  cv_desc = (
      "held-out val split (1 fit/model)"
      if cfg.cv_strategy == "val"
      else (
          "LOOCV"
          if cfg.cv_strategy == "loo"
          else f"{cfg.cv_folds}-fold {cfg.cv_strategy}"
      )
  )
  gp_desc = (
      f"enabled (guarded > {cfg.max_gp_samples:,})"
      if cfg.include_gp
      else f"opt-in via --include-gp (allowed <= {cfg.max_gp_samples:,})"
  )
  fp_desc = (
      f"{cfg.fp_bits}-bit {'count' if cfg.fp_counts else 'binary'} Morgan"
      f" (r={cfg.fp_radius}, chirality={cfg.fp_chirality})"
  )
  return (
      f"[Dataset Scale Regime] {cfg.regime.upper()} (N = {cfg.n_samples:,};"
      f" {regime_src})\n"
      f"  - Outer Partition & Inner CV : {split_desc} | inner={cv_desc}\n"
      f"  - Model Capacity & Scaling   : capacity={cfg.model_capacity},"
      f" tune={cfg.tune_hyperparameters}, GP={gp_desc},"
      f" max_svr={cfg.max_svr_samples:,}\n"
      f"  - Featurization & Tiering    : 3D={cfg.compute_3d}"
      f" (mode={cfg.mode_3d}, max_3d={cfg.max_3d_samples}), {fp_desc},"
      f" tukey_margin={cfg.equivalence_margin:.4g}"
  )


def main() -> None:
  """CLI inspector to preview resolved regime parameters for a dataset or N."""
  parser = argparse.ArgumentParser(
      description=(
          "Inspect resolved dataset-scale regime settings (small / medium /"
          " large) and overrides for cheminformatics_ml."
      )
  )
  parser.add_argument(
      "--n-samples",
      "--n_samples",
      dest="n_samples",
      type=int,
      default=None,
      help="Explicit labeled sample count N to resolve.",
  )
  parser.add_argument(
      "--input-csv",
      "--input_csv",
      dest="input_csv",
      type=str,
      default=None,
      help="Optional CSV path to count rows from when --n-samples is omitted.",
  )
  parser.add_argument(
      "--regime",
      choices=list(REGIME_CHOICES),
      default="auto",
      help="Scale regime override (default: auto).",
  )
  parser.add_argument(
      "--small-n-max",
      "--small_n_max",
      dest="small_n_max",
      type=int,
      default=DEFAULT_SMALL_N_MAX,
  )
  parser.add_argument(
      "--large-n-min",
      "--large_n_min",
      dest="large_n_min",
      type=int,
      default=DEFAULT_LARGE_N_MIN,
  )
  parser.add_argument(
      "--nested-max-n",
      "--nested_max_n",
      dest="nested_max_n",
      type=int,
      default=DEFAULT_NESTED_MAX_N,
  )
  parser.add_argument(
      "--split-method",
      "--split_method",
      dest="split_method",
      default="auto",
  )
  parser.add_argument(
      "--test-split",
      "--test_split",
      dest="test_split",
      type=float,
      default=None,
  )
  parser.add_argument(
      "--val-split", "--val_split", dest="val_split", type=float, default=None
  )
  parser.add_argument(
      "--cv-strategy",
      "--cv_strategy",
      dest="cv_strategy",
      choices=list(CV_STRATEGY_CHOICES),
      default="auto",
  )
  parser.add_argument(
      "--n-splits", "--n_splits", dest="n_splits", type=int, default=None
  )
  parser.add_argument(
      "--model-capacity",
      "--model_capacity",
      dest="model_capacity",
      choices=list(MODEL_CAPACITY_CHOICES),
      default="auto",
  )
  parser.add_argument(
      "--tune",
      dest="tune",
      action=argparse.BooleanOptionalAction,
      default=None,
  )
  parser.add_argument(
      "--3d-mode",
      "--3d_mode",
      dest="mode_3d",
      choices=list(MODE_3D_CHOICES),
      default="auto",
  )
  parser.add_argument(
      "--enable-3d",
      "--enable_3d",
      dest="enable_3d",
      action="store_true",
      default=False,
  )
  parser.add_argument(
      "--skip-3d",
      "--skip_3d",
      dest="skip_3d",
      action="store_true",
      default=False,
  )
  parser.add_argument(
      "--max-3d-samples",
      "--max_3d_samples",
      dest="max_3d_samples",
      type=int,
      default=DEFAULT_MAX_3D_SAMPLES,
  )
  parser.add_argument(
      "--include-gp",
      "--include_gp",
      dest="include_gp",
      action="store_true",
      default=False,
  )
  parser.add_argument(
      "--max-gp-samples",
      "--max_gp_samples",
      dest="max_gp_samples",
      type=int,
      default=DEFAULT_MAX_GP_SAMPLES,
  )
  parser.add_argument(
      "--max-svr-samples",
      "--max_svr_samples",
      dest="max_svr_samples",
      type=int,
      default=DEFAULT_MAX_SVR_SAMPLES,
  )
  parser.add_argument(
      "--fp-bits",
      "--fp_bits",
      dest="fp_bits",
      type=int,
      default=DEFAULT_MORGAN_FP_BITS,
  )
  parser.add_argument(
      "--fp-radius",
      "--fp_radius",
      dest="fp_radius",
      type=int,
      default=DEFAULT_MORGAN_FP_RADIUS,
  )
  parser.add_argument(
      "--fp-chirality",
      "--fp_chirality",
      dest="fp_chirality",
      action=argparse.BooleanOptionalAction,
      default=False,
  )
  parser.add_argument(
      "--fp-counts",
      "--fp_counts",
      dest="fp_counts",
      action="store_true",
      default=False,
  )
  parser.add_argument(
      "--equivalence-margin",
      "--equivalence_margin",
      dest="equivalence_margin",
      default="auto",
  )
  parser.add_argument(
      "--task",
      "--task-type",
      dest="task_type",
      choices=["regression", "classification"],
      default="regression",
  )
  parser.add_argument(
      "--json",
      action="store_true",
      default=False,
      help="Emit resolved RegimeConfig as JSON.",
  )
  args = parser.parse_args()

  has_supplied_3d = False
  if args.n_samples is not None:
    n_obs = args.n_samples
  elif args.input_csv is not None:
    lower_in = str(args.input_csv).lower()
    if lower_in.endswith((".sdf", ".sd", ".sdf.gz", ".sd.gz")):
      chem_mod = importlib.import_module("rdkit.Chem")
      n_obs = 0
      n_3d = 0
      if lower_in.endswith((".sdf.gz", ".sd.gz")):
        with gzip.open(args.input_csv, "rb") as gz_handle:
          for mol in chem_mod.ForwardSDMolSupplier(gz_handle, removeHs=False):
            if mol is not None:
              n_obs += 1
              if mol.GetNumConformers() > 0 and mol.GetConformer().Is3D():
                n_3d += 1
      else:
        for mol in chem_mod.SDMolSupplier(args.input_csv, removeHs=False):
          if mol is not None:
            n_obs += 1
            if mol.GetNumConformers() > 0 and mol.GetConformer().Is3D():
              n_3d += 1
      has_supplied_3d = n_obs > 0 and n_3d == n_obs
    else:
      n_obs = len(pd.read_csv(args.input_csv))
  else:
    print(
        "Error: provide either --n-samples <N> or --input-csv <path.csv>.",
        file=sys.stderr,
    )
    sys.exit(1)

  comp_3d, eff_3d = resolve_3d_featurization(
      n_obs,
      mode_3d=args.mode_3d,
      skip_3d=args.skip_3d,
      enable_3d=args.enable_3d,
      max_3d_samples=args.max_3d_samples,
      has_supplied_3d=has_supplied_3d,
  )
  cfg = resolve_regime_config(
      n_obs,
      regime=args.regime,
      small_n_max=args.small_n_max,
      large_n_min=args.large_n_min,
      nested_max_n=args.nested_max_n,
      split_method=args.split_method,
      test_split=args.test_split,
      val_split=args.val_split,
      cv_strategy=args.cv_strategy,
      n_splits=args.n_splits,
      model_capacity=args.model_capacity,
      tune=args.tune,
      compute_3d=comp_3d,
      mode_3d=eff_3d,
      max_3d_samples=args.max_3d_samples,
      include_gp=args.include_gp,
      max_gp_samples=args.max_gp_samples,
      max_svr_samples=args.max_svr_samples,
      equivalence_margin=args.equivalence_margin,
      task_type=args.task_type,
      fp_bits=args.fp_bits,
      fp_radius=args.fp_radius,
      fp_chirality=args.fp_chirality,
      fp_counts=args.fp_counts,
  )
  if args.json:
    print(json.dumps(cfg.to_dict(), indent=2))
  else:
    print(format_regime_banner(cfg))


if __name__ == "__main__":
  main()
