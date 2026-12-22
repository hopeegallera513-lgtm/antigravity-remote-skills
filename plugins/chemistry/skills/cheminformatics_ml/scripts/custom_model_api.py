# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "rdkit",
#     "numpy",
#     "pandas",
#     "scipy",
#     "scikit-learn",
#     "joblib",
# ]
# ///
"""Composable model wrapper, classification, and uncertainty API for cheminformatics_ml.

Provides a lightweight, dependency-minimal interface so any user-suggested ML
architecture—tabular gradient-boosted trees (XGBoost, LightGBM, CatBoost),
Gaussian Processes, PLS, neural networks, custom molecular featurizers, or
SMILES-native graph/foundation models (Chemprop, MPNNs, pretrained embeddings)—
can plug directly into `congeneric_series_ml.py` and `predict_potency.py` under
identical leakage-free splits, paired Tukey HSD tiering, `.joblib` persistence,
and Tanimoto Applicability Domain (AD) safeguards.
"""

import argparse
from collections.abc import Callable, Mapping, Sequence
import copy
from dataclasses import dataclass, replace
import hashlib
import importlib
import importlib.util
import inspect
import os
import pickle
import re
import sys
import threading
import types
from typing import Any, Final
import warnings

import __main__
import joblib
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn import base as sklearn_base
from sklearn.base import BaseEstimator
from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    GradientBoostingClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_selection import VarianceThreshold
from sklearn.gaussian_process import (
    GaussianProcessClassifier,
    GaussianProcessRegressor,
)
from sklearn.gaussian_process.kernels import ConstantKernel, Matern
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    log_loss,
    matthews_corrcoef,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, KFold, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

TASK_TYPES: Final[tuple[str, ...]] = ("auto", "regression", "classification")
INPUT_MODES: Final[tuple[str, ...]] = ("tabular", "smiles")

_MODULE_LOAD_LOCK: Final[threading.RLock] = threading.RLock()
_REGISTERED_CUSTOM_MODULES: list[tuple[str, types.ModuleType]] = []

_POSITIVE_LABEL_TOKENS: Final[frozenset[str]] = frozenset({
    "1",
    "true",
    "yes",
    "y",
    "active",
    "pos",
    "positive",
    "hit",
    "toxic",
    "blocker",
    "inhibitor",
    "binder",
    "high",
    "soluble",
    "permeable",
    "stable",
})
_NEGATIVE_LABEL_TOKENS: Final[frozenset[str]] = frozenset({
    "0",
    "false",
    "no",
    "n",
    "inactive",
    "neg",
    "negative",
    "non-hit",
    "nontoxic",
    "non-toxic",
    "non-blocker",
    "non-inhibitor",
    "non-binder",
    "low",
    "insoluble",
    "impermeable",
    "unstable",
})
_CONTINUOUS_NAME_TOKENS: Final[tuple[str, ...]] = (
    "pki",
    "pic50",
    "pkd",
    "pec50",
    "pchembl",
    "ic50",
    "ki",
    "kd",
    "ec50",
    "dg",
    "deltag",
    "energy",
    "solubility",
    "logd",
    "logp",
    "LOGS".lower(),
    "clearance",
    "clint",
    "t1/2",
    "half_life",
)
_CENSORED_NUM_RE: Final[re.Pattern[str]] = re.compile(
    r"^(<=|>=|<|>|≤|≥|~|=)?\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)$"
)

# Intuition-based QSAR starting defaults and inner-CV search grids across
# dataset scale regimes (`small`, `medium`, `large`). These values are empirical
# heuristics (shallow trees and heavier shrinkage on small series to curb
# memorization, deeper trees and histogram boosting as sample counts grow), not
# theoretically optimal constants. Nested CV overrides the grid parameters per
# outer fold, and callers can supply custom estimators or grids via
# `--custom-model`.
CLASSIFICATION_INNER_PARAM_GRIDS: Final[dict[str, dict[str, list[Any]]]] = {
    "SVC (RBF)": {
        "C": [0.5, 2.0, 10.0],
        "gamma": ["scale", 0.01, 0.1],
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
_MEDIUM_CLASSIFICATION_INNER_PARAM_GRIDS: Final[
    dict[str, dict[str, list[Any]]]
] = {
    "SVC (RBF)": {
        "C": [0.5, 2.0, 10.0],
        "gamma": ["scale", 0.01, 0.1],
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
        "max_depth": [4, 6, 8],
        "l2_regularization": [0.1, 1.0, 5.0],
    },
}
_LARGE_CLASSIFICATION_INNER_PARAM_GRIDS: Final[
    dict[str, dict[str, list[Any]]]
] = {
    "SVC (RBF)": {
        "C": [1.0, 5.0],
        "gamma": ["scale", 0.01],
    },
    "Random Forest": {
        "max_depth": [12, None],
        "min_samples_leaf": [1, 2, 4],
    },
    "HistGradientBoosting": {
        "max_depth": [6, 8, 10],
        "learning_rate": [0.03, 0.05, 0.1],
        "l2_regularization": [0.1, 1.0, 5.0],
    },
}
_CLASSIFICATION_PARAM_GRIDS_BY_CAPACITY: Final[
    dict[str, dict[str, dict[str, list[Any]]]]
] = {
    "small": CLASSIFICATION_INNER_PARAM_GRIDS,
    "medium": _MEDIUM_CLASSIFICATION_INNER_PARAM_GRIDS,
    "large": _LARGE_CLASSIFICATION_INNER_PARAM_GRIDS,
}

_DEFAULT_CLASSIFIER_SEED: Final[int] = 42
_DEFAULT_ELASTICNET_L1_RATIOS: Final[tuple[float, ...]] = (0.15, 0.5, 0.85)
_DEFAULT_SVC_PARAMS: Final[dict[str, Any]] = {
    "C": 2.0,
    "gamma": "scale",
    "random_state": _DEFAULT_CLASSIFIER_SEED,
}
_DEFAULT_GP_NU: Final[float] = 1.5
_DEFAULT_GP_MAX_ITER_PREDICT: Final[int] = 100
_RF_CLASSIFIER_DEFAULTS_BY_CAPACITY: Final[dict[str, dict[str, Any]]] = {
    "small": {
        "n_estimators": 100,
        "max_depth": 3,
        "min_samples_split": 4,
        "class_weight": "balanced",
        "random_state": _DEFAULT_CLASSIFIER_SEED,
    },
    "medium": {
        "n_estimators": 200,
        "max_depth": 10,
        "min_samples_leaf": 2,
        "class_weight": "balanced",
        "random_state": _DEFAULT_CLASSIFIER_SEED,
    },
    "large": {
        "n_estimators": 300,
        "max_depth": None,
        "min_samples_leaf": 2,
        "class_weight": "balanced",
        "random_state": _DEFAULT_CLASSIFIER_SEED,
    },
}
_GB_CLASSIFIER_DEFAULTS_BY_CAPACITY: Final[dict[str, dict[str, Any]]] = {
    "small": {
        "n_estimators": 40,
        "max_depth": 2,
        "learning_rate": 0.05,
        "random_state": _DEFAULT_CLASSIFIER_SEED,
    },
    "medium": {
        "n_estimators": 150,
        "max_depth": 4,
        "learning_rate": 0.05,
        "subsample": 0.8,
        "random_state": _DEFAULT_CLASSIFIER_SEED,
    },
}
_HGB_CLASSIFIER_DEFAULTS_BY_CAPACITY: Final[dict[str, dict[str, Any]]] = {
    "medium": {
        "max_iter": 200,
        "max_depth": 6,
        "learning_rate": 0.05,
        "l2_regularization": 1.0,
        "class_weight": "balanced",
        "early_stopping": "auto",
        "random_state": _DEFAULT_CLASSIFIER_SEED,
    },
    "large": {
        "max_iter": 300,
        "max_depth": 8,
        "learning_rate": 0.05,
        "l2_regularization": 1.0,
        "class_weight": "balanced",
        "early_stopping": True,
        "random_state": _DEFAULT_CLASSIFIER_SEED,
    },
}


@dataclass(frozen=True)
class CustomModelSpec:
  """Declarative specification for benchmarking and persisting a custom model.

  Attributes:
    name: Human-readable model identifier shown in tables and bundle metadata.
    builder: Zero-argument callable returning a fresh unfitted estimator.
    input_mode: `"tabular"` for `(X, y)` estimators or `"smiles"` for estimators
      consuming raw SMILES sequences `(smiles, y)` (plus optional `x_extra`).
    task_type: `"auto"`, `"regression"`, or `"classification"`.
    preprocess: Whether to apply leakage-free imputation, variance filtering,
      and `StandardScaler` inside each training fold (`True` by default for
      tabular models; applies to `extra_cols` when `input_mode == "smiles"`).
    wrap_bounded: Whether to wrap regression estimators in `BoundedRegressor`.
      Defaults to `False` so custom estimators preserve native methods such as
      `predict(..., return_std=True)`.
    param_grid: Optional hyperparameter dictionary for leakage-free inner CV
      tuning inside nested cross-validation outer folds.
    feature_sets: Optional allowlist of tabular feature-set names (e.g.
      `("Morgan Circular FP",)`). `None` evaluates across all tabular sets.
    feature_set_name: Feature-set label reported when `input_mode == "smiles"`.
    extra_cols: Optional column names passed as `x_extra` alongside SMILES when
      `input_mode == "smiles"`.
    n_jobs_safe: Whether CV folds may fit this model concurrently across worker
      threads. `None` defaults to `True` for `"tabular"` and `False` for
      `"smiles"` (safe default for PyTorch/GPU/MPNN models).
    source_module_path: Optional `.py` path automatically populated when loaded
      via `--custom-model` so saved `.joblib` bundles re-import cleanly in
      separate inference processes.
  """

  name: str
  builder: Callable[[], Any]
  input_mode: str = "tabular"
  task_type: str = "auto"
  preprocess: bool = True
  wrap_bounded: bool = False
  param_grid: Mapping[str, Sequence[Any]] | None = None
  feature_sets: Sequence[str] | None = None
  feature_set_name: str = "SMILES Native"
  extra_cols: Sequence[str] = ()
  n_jobs_safe: bool | None = None
  source_module_path: str | None = None

  def __post_init__(self) -> None:
    if not str(self.name).strip():
      raise ValueError("CustomModelSpec.name must be a non-empty string.")
    if not callable(self.builder):
      raise TypeError(
          f"CustomModelSpec({self.name!r}).builder must be a zero-argument"
          f" callable; got {type(self.builder).__name__}."
      )
    if self.input_mode not in INPUT_MODES:
      raise ValueError(
          f"CustomModelSpec({self.name!r}).input_mode must be one of"
          f" {INPUT_MODES}; got {self.input_mode!r}."
      )
    if self.task_type not in TASK_TYPES:
      raise ValueError(
          f"CustomModelSpec({self.name!r}).task_type must be one of"
          f" {TASK_TYPES}; got {self.task_type!r}."
      )
    if self.input_mode == "smiles" and not str(self.feature_set_name).strip():
      raise ValueError(
          f"CustomModelSpec({self.name!r}).feature_set_name must be non-empty"
          " when input_mode='smiles'."
      )
    if self.input_mode == "tabular" and self.extra_cols:
      raise ValueError(
          f"CustomModelSpec({self.name!r}).extra_cols is only supported when"
          " input_mode='smiles'; for tabular models use --extra-cols or"
          " feature_sets."
      )

  @property
  def effective_n_jobs_safe(self) -> bool:
    if self.n_jobs_safe is not None:
      return bool(self.n_jobs_safe)
    return self.input_mode == "tabular"

  def matches_task(self, resolved_task: str) -> bool:
    return self.task_type in ("auto", resolved_task)

  def matches_feature_set(self, fset_name: str | None) -> bool:
    if self.feature_sets is None or fset_name is None:
      return True
    return fset_name in self.feature_sets


class BaseSmilesModel(BaseEstimator):
  """Base class for SMILES-native or graph/deep molecular estimators.

  Subclasses implement `fit(self, smiles, y, x_extra=None)` and
  `predict(self, smiles, x_extra=None)` (plus `predict_proba` for classifiers
  and optional `predict_with_std` for uncertainty-aware models).
  """

  def fit(
      self,
      smiles: Sequence[str],
      y: np.ndarray,
      x_extra: np.ndarray | None = None,
  ) -> "BaseSmilesModel":
    raise NotImplementedError("Subclasses must implement fit(smiles, y, ...).")

  def predict(
      self,
      smiles: Sequence[str],
      x_extra: np.ndarray | None = None,
  ) -> np.ndarray:
    raise NotImplementedError("Subclasses must implement predict(smiles, ...).")


class FeaturizerModelWrapper(BaseSmilesModel):
  """Pairs a custom SMILES featurizer function with any tabular estimator.

  Runs `featurizer` on input SMILES (concatenating `x_extra` when supplied),
  applies optional leakage-free imputation/variance-filtering/scaling strictly
  fit on the training fold, and delegates fitting, prediction, probabilities,
  and uncertainty (`return_std=True` or `predict_with_std`) to `estimator`.
  """

  def __init__(
      self,
      featurizer: Callable[..., np.ndarray],
      estimator: Any,
      *,
      scale_features: bool = True,
      variance_threshold: float = 0.0,
  ) -> None:
    self.featurizer = featurizer
    self.estimator = estimator
    self.scale_features = scale_features
    self.variance_threshold = variance_threshold
    self.col_means_: np.ndarray | None = None
    self.vt_: VarianceThreshold | None = None
    self.kept_indices_: np.ndarray | None = None
    self.scaler_: StandardScaler | None = None

  def set_params(self, **params: Any) -> "FeaturizerModelWrapper":
    est_sub = {
        k.split("__", 1)[1]: v
        for k, v in params.items()
        if k.startswith("estimator__")
    }
    top = {k: v for k, v in params.items() if not k.startswith("estimator__")}
    if top:
      super().set_params(**top)
    if est_sub:
      _apply_estimator_params(self.estimator, est_sub)
    return self

  def _compute_raw_matrix(
      self,
      smiles: Sequence[str],
      x_extra: np.ndarray | None = None,
  ) -> np.ndarray:
    smi_list = [str(s) for s in smiles]
    param_names = set(inspect.signature(self.featurizer).parameters)
    if x_extra is not None and "x_extra" in param_names:
      feat_mat = np.asarray(
          self.featurizer(smi_list, x_extra=x_extra), dtype=np.float64
      )
      if feat_mat.ndim == 1:
        feat_mat = feat_mat.reshape(-1, 1)
    else:
      feat_mat = np.asarray(self.featurizer(smi_list), dtype=np.float64)
      if feat_mat.ndim == 1:
        feat_mat = feat_mat.reshape(-1, 1)
      if x_extra is not None:
        extra_arr = np.asarray(x_extra, dtype=np.float64)
        if extra_arr.ndim == 1:
          extra_arr = extra_arr.reshape(-1, 1)
        feat_mat = np.hstack([feat_mat, extra_arr])
    return np.where(np.isinf(feat_mat), np.nan, feat_mat)

  def _fit_preprocess(self, x_raw: np.ndarray) -> np.ndarray:
    means = np.nanmean(x_raw, axis=0)
    self.col_means_ = np.where(np.isnan(means), 0.0, means)
    x_filt = np.where(np.isnan(x_raw), self.col_means_, x_raw)
    self.vt_ = None
    self.kept_indices_ = np.arange(x_filt.shape[1])
    if self.variance_threshold > 0.0:
      vt = VarianceThreshold(threshold=self.variance_threshold)
      x_filt = vt.fit_transform(x_filt)
      self.vt_ = vt
      self.kept_indices_ = vt.get_support(indices=True)
    self.scaler_ = StandardScaler() if self.scale_features else None
    return (
        self.scaler_.fit_transform(x_filt)
        if self.scaler_ is not None
        else x_filt
    )

  def _transform_preprocess(self, x_raw: np.ndarray) -> np.ndarray:
    if self.col_means_ is None:
      raise RuntimeError("FeaturizerModelWrapper must be fit before transform.")
    x_imp = np.where(np.isnan(x_raw), self.col_means_, x_raw)
    x_filt = (
        x_imp[:, self.kept_indices_]
        if (self.vt_ is not None and self.kept_indices_ is not None)
        else x_imp
    )
    return (
        self.scaler_.transform(x_filt) if self.scaler_ is not None else x_filt
    )

  def fit(
      self,
      smiles: Sequence[str],
      y: np.ndarray,
      x_extra: np.ndarray | None = None,
  ) -> "FeaturizerModelWrapper":
    x_proc = self._fit_preprocess(self._compute_raw_matrix(smiles, x_extra))
    self.estimator_ = (
        sklearn_base.clone(self.estimator)
        if hasattr(self.estimator, "get_params")
        else copy.deepcopy(self.estimator)
    )
    self.estimator_.fit(x_proc, y)
    return self

  def predict(
      self,
      smiles: Sequence[str],
      x_extra: np.ndarray | None = None,
  ) -> np.ndarray:
    x_proc = self._transform_preprocess(
        self._compute_raw_matrix(smiles, x_extra)
    )
    return np.asarray(
        self.estimator_.predict(x_proc), dtype=np.float64
    ).reshape(-1)

  def predict_proba(
      self,
      smiles: Sequence[str],
      x_extra: np.ndarray | None = None,
  ) -> np.ndarray:
    x_proc = self._transform_preprocess(
        self._compute_raw_matrix(smiles, x_extra)
    )
    if hasattr(self.estimator_, "predict_proba"):
      return np.asarray(self.estimator_.predict_proba(x_proc), dtype=np.float64)
    if hasattr(self.estimator_, "decision_function"):
      classes = getattr(self.estimator_, "classes_", None)
      if classes is not None and len(classes) == 1:
        is_pos = _is_positive_class_token(classes[0])
        col = np.ones((x_proc.shape[0], 1), dtype=np.float64)
        return (
            np.hstack([1.0 - col, col])
            if is_pos
            else np.hstack([col, 1.0 - col])
        )
      scores = np.asarray(
          self.estimator_.decision_function(x_proc), dtype=np.float64
      ).reshape(-1)
      if (
          classes is not None
          and len(classes) == 2
          and _is_positive_class_token(classes[0])
          and not _is_positive_class_token(classes[1])
      ):
        scores = -scores
      pos = expit(scores)
      return np.column_stack([1.0 - pos, pos])
    raise AttributeError(
        f"Wrapped estimator {type(self.estimator_).__name__} implements neither"
        " predict_proba nor decision_function."
    )

  @property
  def classes_(self) -> np.ndarray:
    if hasattr(self, "estimator_") and hasattr(self.estimator_, "classes_"):
      classes = np.asarray(self.estimator_.classes_)
      if not hasattr(self.estimator_, "predict_proba") and hasattr(
          self.estimator_, "decision_function"
      ):
        if len(classes) == 1:
          return np.array([0, 1])
        if (
            len(classes) == 2
            and _is_positive_class_token(classes[0])
            and not _is_positive_class_token(classes[1])
        ):
          return classes[::-1]
      return classes
    raise AttributeError(
        f"'{type(self).__name__}' object has no fitted 'classes_' attribute."
    )

  def supports_uncertainty(self) -> bool:
    target = getattr(self, "estimator_", self.estimator)
    return hasattr(target, "predict_with_std") or (
        hasattr(target, "predict") and _supports_return_std(target.predict)
    )

  def predict_with_std(
      self,
      smiles: Sequence[str],
      x_extra: np.ndarray | None = None,
  ) -> tuple[np.ndarray, np.ndarray]:
    x_proc = self._transform_preprocess(
        self._compute_raw_matrix(smiles, x_extra)
    )
    preds, stds = predict_with_uncertainty(
        self.estimator_, x_proc, input_mode="tabular", task_type="regression"
    )
    if stds is None:
      raise AttributeError(
          f"Wrapped estimator {type(self.estimator_).__name__} does not provide"
          " predictive uncertainty."
      )
    return preds, stds


class EnsembleUncertaintyWrapper(BaseEstimator):
  """Bootstrap or multi-seed ensemble wrapper adding `predict_with_std`.

  Wraps any tabular or SMILES-native estimator factory so models without native
  Bayesian variance (e.g., XGBoost, LightGBM, MLP, Ridge, or GNNs) emit
  empirical ensemble standard deviations (`Predicted_<target>_Std`).
  """

  def __init__(
      self,
      builder: Callable[..., Any],
      n_estimators: int = 5,
      *,
      bootstrap: bool = True,
      subsample_fraction: float = 1.0,
      input_mode: str = "tabular",
      task_type: str = "regression",
      random_state: int = 42,
  ) -> None:
    if n_estimators < 2:
      raise ValueError("EnsembleUncertaintyWrapper requires n_estimators >= 2.")
    if not (0.0 < subsample_fraction <= 1.0):
      raise ValueError(
          "EnsembleUncertaintyWrapper requires 0.0 < subsample_fraction <= 1.0."
      )
    self.builder = builder
    self.n_estimators = n_estimators
    self.bootstrap = bootstrap
    self.subsample_fraction = subsample_fraction
    self.input_mode = input_mode
    self.task_type = task_type
    self.random_state = random_state

  def _make_member(self, seed: int) -> Any:
    params = inspect.signature(self.builder).parameters
    if "seed" in params:
      return self.builder(seed=seed)
    if "random_state" in params:
      return self.builder(random_state=seed)
    est = self.builder()
    if hasattr(est, "get_params") and "random_state" in est.get_params(
        deep=False
    ):
      est.set_params(random_state=seed)
    return est

  def fit(
      self,
      X_or_smiles: Any,
      y: np.ndarray,
      x_extra: np.ndarray | None = None,
  ) -> "EnsembleUncertaintyWrapper":
    rng = np.random.default_rng(self.random_state)
    y_arr = np.asarray(y)
    n = len(y_arr)
    sample_size = (
        max(2, int(round(n * self.subsample_fraction)))
        if self.subsample_fraction < 1.0
        else n
    )
    self.estimators_: list[Any] = []
    for idx in range(self.n_estimators):
      seed = int(self.random_state + idx * 997)
      sample_idx = np.arange(n)
      if (self.bootstrap or sample_size < n) and n >= 4:
        for _ in range(10):
          if self.bootstrap:
            cand_idx = rng.integers(0, n, size=sample_size)
          else:
            cand_idx = rng.choice(n, size=sample_size, replace=False)
          if self.task_type != "classification" or len(
              np.unique(y_arr[cand_idx])
          ) == len(np.unique(y_arr)):
            sample_idx = cand_idx
            break
      member = self._make_member(seed)
      if self.input_mode == "smiles":
        smi_sub = [X_or_smiles[int(i)] for i in sample_idx]
        ext_sub = x_extra[sample_idx] if x_extra is not None else None
        fit_model_unified(
            member,
            smi_sub,
            y_arr[sample_idx],
            input_mode="smiles",
            x_extra=ext_sub,
            task_type=self.task_type,
        )
      else:
        x_arr = np.asarray(X_or_smiles)
        fit_model_unified(
            member,
            x_arr[sample_idx],
            y_arr[sample_idx],
            input_mode="tabular",
            task_type=self.task_type,
        )
      self.estimators_.append(member)
    return self

  def __getstate__(self) -> dict[str, Any]:
    state = dict(self.__dict__)
    builder_obj = state.get("builder")
    if builder_obj is not None and "estimators_" in state:
      try:
        pickle.dumps(builder_obj)
      except (pickle.PicklingError, AttributeError, TypeError):
        state["builder"] = None
    return state

  def _member_predictions(
      self,
      X_or_smiles: Any,
      x_extra: np.ndarray | None = None,
  ) -> np.ndarray:
    preds_list = []
    for member in self.estimators_:
      p, _ = predict_with_uncertainty(
          member,
          X_or_smiles,
          input_mode=self.input_mode,
          x_extra=x_extra,
          task_type=self.task_type,
      )
      preds_list.append(np.asarray(p, dtype=np.float64).reshape(-1))
    return np.vstack(preds_list)

  def predict_with_std(
      self,
      X_or_smiles: Any,
      x_extra: np.ndarray | None = None,
  ) -> tuple[np.ndarray, np.ndarray]:
    mat = self._member_predictions(X_or_smiles, x_extra=x_extra)
    mean_pred = np.mean(mat, axis=0)
    std_pred = np.std(mat, axis=0, ddof=1 if mat.shape[0] > 1 else 0)
    return mean_pred, std_pred

  def predict(
      self,
      X_or_smiles: Any,
      x_extra: np.ndarray | None = None,
  ) -> np.ndarray:
    mean_pred, _ = self.predict_with_std(X_or_smiles, x_extra=x_extra)
    if self.task_type == "classification":
      return (mean_pred >= 0.5).astype(np.int64)
    return mean_pred

  def predict_proba(
      self,
      X_or_smiles: Any,
      x_extra: np.ndarray | None = None,
  ) -> np.ndarray:
    mean_prob, _ = self.predict_with_std(X_or_smiles, x_extra=x_extra)
    pos = np.clip(mean_prob, 0.0, 1.0)
    return np.column_stack([1.0 - pos, pos])


def _collect_local_module_sources(
    obj: Any, explicit_path: str | None = None
) -> list[tuple[str, str]]:
  """Finds non-stdlib/non-site-packages `.py` modules referenced by `obj`."""
  found: dict[str, str] = {}
  seen_ids: set[int] = set()

  def _record_module(mod_name: str | None) -> None:
    if not mod_name or mod_name == "builtins":
      return
    mod = sys.modules.get(mod_name)
    mod_file = getattr(mod, "__file__", None) if mod is not None else None
    if mod_name == "__main__" and explicit_path:
      mod_file = explicit_path
    if not mod_file or not os.path.isfile(mod_file):
      return
    abs_file = os.path.abspath(mod_file)
    if "site-packages" in abs_file or "dist-packages" in abs_file:
      return
    base = os.path.basename(abs_file)
    if base in (
        "congeneric_series_ml.py",
        "predict_potency.py",
        "custom_model_api.py",
        "regime_config.py",
    ):
      return
    found[mod_name] = abs_file

  def _walk(item: Any, depth: int = 0) -> None:
    if item is None or depth > 6 or id(item) in seen_ids:
      return
    seen_ids.add(id(item))
    if isinstance(item, (list, tuple, set, frozenset)):
      for sub in list(item)[:16]:
        _walk(sub, depth + 1)
      return
    if isinstance(item, Mapping):
      for sub in list(item.values())[:16]:
        _walk(sub, depth + 1)
      return
    if inspect.isfunction(item) or inspect.isclass(item):
      _record_module(getattr(item, "__module__", None))
      return
    cls = type(item)
    _record_module(getattr(cls, "__module__", None))
    if hasattr(item, "__dict__"):
      for val in vars(item).values():
        _walk(val, depth + 1)

  _walk(obj)
  if explicit_path and os.path.isfile(explicit_path):
    abs_exp = os.path.abspath(explicit_path)
    if abs_exp not in found.values():
      for mod_name, mod in list(sys.modules.items()):
        mf = getattr(mod, "__file__", None)
        if mf and os.path.isfile(mf) and os.path.abspath(mf) == abs_exp:
          found[mod_name] = abs_exp
          break
  return sorted(found.items())


def _file_content_digest(abs_path: str) -> str:
  """Computes a short SHA-1 digest over `abs_path` and its current contents."""
  hasher = hashlib.sha1(abs_path.encode("utf-8"))
  hasher.update(b"\0")
  with open(abs_path, "rb") as fh:
    hasher.update(fh.read())
  return hasher.hexdigest()[:10]


def _load_module_into_sys(
    mod_name: str, mod_path: str
) -> types.ModuleType | None:
  """Loads `mod_path` thread-safely so pickle resolves classes under `mod_name`."""
  with _MODULE_LOAD_LOCK:
    if not os.path.isfile(mod_path):
      return None
    abs_path = os.path.abspath(mod_path)
    parent = os.path.dirname(abs_path)
    if parent and parent not in sys.path:
      sys.path.insert(0, parent)
    if mod_name == "__main__":
      helper_name = f"_custom_main_{_file_content_digest(abs_path)}"
      mod = sys.modules.get(helper_name)
      if mod is None:
        spec = importlib.util.spec_from_file_location(helper_name, abs_path)
        if spec is None or spec.loader is None:
          return None
        mod = importlib.util.module_from_spec(spec)
        sys.modules[helper_name] = mod
        try:
          spec.loader.exec_module(mod)
        except Exception:
          sys.modules.pop(helper_name, None)
          raise
      for attr_name, attr_val in vars(mod).items():
        if not attr_name.startswith("__") and not hasattr(__main__, attr_name):
          setattr(__main__, attr_name, attr_val)
      return mod

    existing = sys.modules.get(mod_name)
    if existing is not None:
      return existing
    spec = importlib.util.spec_from_file_location(mod_name, abs_path)
    if spec is None or spec.loader is None:
      return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    try:
      spec.loader.exec_module(mod)
    except Exception:
      sys.modules.pop(mod_name, None)
      raise
    return mod


class PortableCustomEstimator(BaseEstimator):
  """Pickle-portable envelope for custom estimators defined in local scripts.

  When an estimator class or featurizer function is defined in a scratch `.py`
  file (or `__main__`), standard `joblib.load` in a separate
  `predict_potency.py`
  process would fail with `ModuleNotFoundError` or `AttributeError`. This
  wrapper stores the source module path alongside the serialized estimator bytes
  and re-imports the module automatically during unpickling.
  """

  def __init__(
      self,
      estimator: Any,
      source_module_path: str | None = None,
  ) -> None:
    self.estimator = estimator
    self.source_module_path = source_module_path

  def __getstate__(self) -> dict[str, Any]:
    sources = _collect_local_module_sources(
        self.estimator, explicit_path=self.source_module_path
    )
    try:
      estimator_bytes = pickle.dumps(self.estimator)
    except (pickle.PicklingError, AttributeError, TypeError) as exc:
      raise pickle.PicklingError(
          f"Cannot serialize custom estimator {type(self.estimator).__name__}"
          f" ({exc}). Define custom classes and featurizer functions at module"
          " top level (`def ...`) rather than as `<lambda>` or nested closures."
      ) from exc
    return {
        "source_module_path": self.source_module_path,
        "module_sources": sources,
        "estimator_bytes": estimator_bytes,
    }

  def __setstate__(self, state: dict[str, Any]) -> None:
    self.source_module_path = state.get("source_module_path")
    with _MODULE_LOAD_LOCK:
      for mod_name, mod_path in state.get("module_sources", ()):
        loaded_mod = _load_module_into_sys(mod_name, mod_path)
        if loaded_mod is None and mod_name not in sys.modules:
          orig_base = os.path.basename(mod_path) if mod_path else ""
          fallback_mod = next(
              (
                  reg_mod
                  for reg_path, reg_mod in reversed(_REGISTERED_CUSTOM_MODULES)
                  if os.path.basename(reg_path) == orig_base
              ),
              None,
          )
          if fallback_mod is None and _REGISTERED_CUSTOM_MODULES:
            fallback_mod = _REGISTERED_CUSTOM_MODULES[-1][1]
          if fallback_mod is not None and mod_name != "__main__":
            sys.modules[mod_name] = fallback_mod
    try:
      self.estimator = pickle.loads(state["estimator_bytes"])
    except (ModuleNotFoundError, AttributeError) as exc:
      hint_path = self.source_module_path or "<wrapper.py>"
      raise RuntimeError(
          f"Could not unpickle custom estimator ({type(exc).__name__}: {exc})."
          " Ensure any third-party package is provided via `uv run --with"
          f" <pkg>` and pass `--custom-module {hint_path}` if the wrapper file"
          " was moved."
      ) from exc

  def fit(self, *args: Any, **kwargs: Any) -> "PortableCustomEstimator":
    self.estimator.fit(*args, **kwargs)
    return self

  def predict(self, *args: Any, **kwargs: Any) -> Any:
    return self.estimator.predict(*args, **kwargs)

  def __getattr__(self, name: str) -> Any:
    if name.startswith("__") and name.endswith("__"):
      raise AttributeError(name)
    est = self.__dict__.get("estimator")
    if est is None:
      raise AttributeError(
          f"'{type(self).__name__}' object has no attribute {name!r}"
      )
    return getattr(est, name)


def maybe_wrap_portable(
    estimator: Any, source_module_path: str | None = None
) -> Any:
  """Wraps `estimator` in `PortableCustomEstimator` only if it uses local modules."""
  if isinstance(estimator, PortableCustomEstimator):
    return estimator
  sources = _collect_local_module_sources(
      estimator, explicit_path=source_module_path
  )
  if sources:
    return PortableCustomEstimator(
        estimator, source_module_path=source_module_path or sources[0][1]
    )
  return estimator


def unwrap_custom_estimator(model: Any) -> Any:
  """Unwraps `PortableCustomEstimator` (and `BoundedRegressor` if present)."""
  cur = model
  visited: set[int] = set()
  while id(cur) not in visited:
    visited.add(id(cur))
    if isinstance(cur, PortableCustomEstimator):
      cur = cur.estimator
    elif type(cur).__name__ == "BoundedRegressor" and hasattr(cur, "estimator"):
      cur = cur.estimator
    else:
      break
  return cur


def register_custom_module(module_ref: str) -> types.ModuleType:
  """Imports a `.py` file or dotted module path and exposes its public symbols."""
  cleaned = module_ref.strip()
  if not cleaned:
    raise ValueError("Empty custom module reference.")
  with _MODULE_LOAD_LOCK:
    if (
        cleaned.endswith(".py")
        or os.path.sep in cleaned
        or os.path.isfile(cleaned)
    ):
      abs_path = os.path.abspath(cleaned)
      if not os.path.isfile(abs_path):
        raise FileNotFoundError(
            f"Custom model module file not found: {abs_path!r}"
        )
      stem = re.sub(
          r"\W+", "_", os.path.splitext(os.path.basename(abs_path))[0]
      )
      digest = _file_content_digest(abs_path)
      mod_name = f"custom_ml_{stem}_{digest}"
      mod = _load_module_into_sys(mod_name, abs_path)
      if mod is None:
        raise ImportError(f"Could not load Python module from {abs_path!r}.")
      _REGISTERED_CUSTOM_MODULES.append((abs_path, mod))
      for attr_name, attr_val in vars(mod).items():
        if not attr_name.startswith("__") and not hasattr(__main__, attr_name):
          setattr(__main__, attr_name, attr_val)
      return mod
    mod = importlib.import_module(cleaned)
    mod_file = getattr(mod, "__file__", None) or cleaned
    _REGISTERED_CUSTOM_MODULES.append((str(mod_file), mod))
    return mod


def _coerce_symbol_to_specs(
    target_obj: Any,
    *,
    default_name: str,
    source_path: str | None,
) -> list[CustomModelSpec]:
  """Converts a loaded symbol (spec, list, dict, class, factory) into specs."""
  if isinstance(target_obj, CustomModelSpec):
    specs = [target_obj]
  elif isinstance(target_obj, Mapping):
    specs = []
    for k, v in target_obj.items():
      key_name = str(k)
      if isinstance(v, CustomModelSpec):
        specs.append(v)
      elif inspect.isclass(v) or callable(v) or hasattr(v, "fit"):
        sub_specs = _coerce_symbol_to_specs(
            v, default_name=key_name, source_path=source_path
        )
        if len(sub_specs) == 1:
          specs.append(replace(sub_specs[0], name=key_name))
        else:
          specs.extend(sub_specs)
      else:
        raise TypeError(
            f"Unsupported entry {k!r}: {type(v).__name__} in CUSTOM_MODELS."
        )
  elif isinstance(target_obj, Sequence) and not isinstance(
      target_obj, (str, bytes)
  ):
    specs = []
    for idx, item in enumerate(target_obj):
      specs.extend(
          _coerce_symbol_to_specs(
              item,
              default_name=f"{default_name}_{idx+1}",
              source_path=source_path,
          )
      )
  elif inspect.isclass(target_obj):
    mode = "smiles" if issubclass(target_obj, BaseSmilesModel) else "tabular"
    specs = [
        CustomModelSpec(
            name=target_obj.__name__, builder=target_obj, input_mode=mode
        )
    ]
  elif callable(target_obj):
    result = target_obj()
    if isinstance(result, (CustomModelSpec, Sequence, Mapping)) and not hasattr(
        result, "fit"
    ):
      specs = _coerce_symbol_to_specs(
          result, default_name=default_name, source_path=source_path
      )
    elif hasattr(result, "fit"):
      mode = "smiles" if isinstance(result, BaseSmilesModel) else "tabular"
      fn_name = getattr(target_obj, "__name__", default_name)
      clean_name = (
          type(result).__name__
          if fn_name in ("<lambda>", "build_model", "make_model")
          else fn_name
      )
      specs = [
          CustomModelSpec(name=clean_name, builder=target_obj, input_mode=mode)
      ]
    else:
      raise TypeError(
          f"Callable {target_obj!r} returned {type(result).__name__}, which is"
          " neither a CustomModelSpec collection nor an estimator with .fit()."
      )
  elif hasattr(target_obj, "fit"):
    mode = "smiles" if isinstance(target_obj, BaseSmilesModel) else "tabular"
    specs = [
        CustomModelSpec(
            name=type(target_obj).__name__,
            builder=lambda proto=target_obj: sklearn_base.clone(proto),
            input_mode=mode,
        )
    ]
  else:
    raise TypeError(
        f"Cannot convert {type(target_obj).__name__} into CustomModelSpec."
    )

  if source_path:
    specs = [
        replace(s, source_module_path=s.source_module_path or source_path)
        for s in specs
    ]
  return specs


def load_custom_model_specs(spec_refs: Sequence[str]) -> list[CustomModelSpec]:
  """Loads one or more `--custom-model` references (`file.py[:Symbol]` or `mod:Symbol`)."""
  loaded: list[CustomModelSpec] = []
  for raw_ref in spec_refs:
    if not raw_ref or not raw_ref.strip():
      continue
    ref = raw_ref.strip()
    mod_part = ref
    sym_part: str | None = None
    if ":" in ref:
      left, right = ref.rsplit(":", 1)
      if (
          left
          and right
          and os.path.sep not in right
          and not right.endswith(".py")
      ):
        mod_part, sym_part = left, right

    mod = register_custom_module(mod_part)
    mod_file = getattr(mod, "__file__", None)
    source_path = (
        os.path.abspath(mod_file)
        if (mod_file and os.path.isfile(mod_file))
        else None
    )

    if sym_part:
      if not hasattr(mod, sym_part):
        raise AttributeError(
            f"Symbol {sym_part!r} not found in custom model module"
            f" {mod_part!r}."
        )
      target = getattr(mod, sym_part)
      default_name = sym_part
    else:
      target = None
      for candidate_attr in (
          "CUSTOM_MODELS",
          "CUSTOM_MODEL",
          "get_custom_models",
          "build_custom_models",
      ):
        if hasattr(mod, candidate_attr):
          target = getattr(mod, candidate_attr)
          break
      if target is None:
        raise AttributeError(
            f"Module {mod_part!r} must define `CUSTOM_MODELS`"
            " (`list[CustomModelSpec]`), `get_custom_models()`, or be"
            " referenced with an explicit `:Symbol` suffix."
        )
      default_name = os.path.splitext(os.path.basename(mod_part))[0]

    loaded.extend(
        _coerce_symbol_to_specs(
            target, default_name=default_name, source_path=source_path
        )
    )
  return loaded


def load_model_bundle(
    bundle_path: str,
    custom_modules: Sequence[str] | None = None,
) -> dict[str, Any]:
  """Loads a `.joblib` QSAR model bundle, pre-registering optional custom modules."""
  for mod_ref in custom_modules or ():
    register_custom_module(mod_ref)
  try:
    bundle = joblib.load(bundle_path)
  except ModuleNotFoundError as exc:
    missing_pkg = getattr(exc, "name", str(exc))
    raise ModuleNotFoundError(
        f"Bundle {bundle_path!r} requires Python module {missing_pkg!r}."
        f" Re-run with `uv run --with {missing_pkg} ...` or pass"
        " `--custom-module <path/to/wrapper.py>` if it is a local module."
    ) from exc
  if not isinstance(bundle, dict) or "model" not in bundle:
    raise ValueError(
        f"Invalid QSAR model bundle at {bundle_path!r}: expected a dict"
        " containing key 'model'."
    )
  return bundle


def infer_task_type(
    series: pd.Series,
    requested_task: str = "auto",
    target_col: str = "target",
) -> str:
  """Resolves `'regression'` vs `'classification'` from `requested_task` and data."""
  task = requested_task.strip().lower()
  if task not in TASK_TYPES:
    raise ValueError(
        f"Invalid task_type {requested_task!r}; expected one of {TASK_TYPES}."
    )
  if task != "auto":
    return task

  non_null = [v for v in pd.Series(series).tolist() if not pd.isna(v)]
  if not non_null:
    return "regression"

  if all(isinstance(v, (bool, np.bool_)) for v in non_null):
    return "classification"

  str_vals = [str(v).strip() for v in non_null]
  has_non_numeric_text = any(
      _CENSORED_NUM_RE.match(sv) is None for sv in str_vals
  )
  if has_non_numeric_text:
    unique_norm = {sv.lower() for sv in str_vals if sv}
    if len(unique_norm) == 2:
      return "classification"
    return "regression"

  # Pure numeric values: treat exact {0, 1} binary columns as classification
  # unless the column name explicitly names a continuous potency/energy scale.
  t_low = str(target_col).lower()
  if any(tok in t_low for tok in _CONTINUOUS_NAME_TOKENS):
    return "regression"

  has_inequality = any(
      sv.startswith(("<", ">", "≤", "≥", "~")) for sv in str_vals
  )
  if has_inequality:
    return "regression"

  num_vals = []
  for v in non_null:
    if isinstance(v, (bool, np.bool_)):
      return "classification"
    m = _CENSORED_NUM_RE.match(str(v).strip())
    if m is None:
      return "regression"
    num_vals.append(float(m.group(2)))
  uniq_nums = set(num_vals)
  if uniq_nums == {0.0, 1.0} and len(num_vals) >= 4:
    return "classification"
  return "regression"


def parse_classification_target_series(
    series: pd.Series,
    target_col: str = "target",
    positive_label: Any = None,
) -> tuple[np.ndarray, np.ndarray, list[Any]]:
  """Parses a binary classification target column into `{0.0, 1.0}` and `class_labels`.

  Args:
    series: Raw pandas Series of binary target labels (`0/1`, `False/True`, or
      two-class strings such as `'active'`/`'inactive'`).
    target_col: Column name for error diagnostics.
    positive_label: Optional explicit label to map to positive class `1`.

  Returns:
    Tuple `(y_binary, keep_mask, class_labels)` where `class_labels` is
    `[neg_label, pos_label]`, `y_binary` has `0.0` / `1.0` on retained rows
    (`np.nan` on missing rows), and `keep_mask` marks non-missing rows.

  Raises:
    ValueError: If fewer than 2 or more than 2 distinct non-null classes exist.
  """
  raw_list = pd.Series(series).tolist()
  n = len(raw_list)
  keep_mask = np.zeros(n, dtype=bool)
  cleaned: list[Any] = [None] * n

  all_bool = True
  all_zero_one = True
  present_vals: list[Any] = []

  for i, val in enumerate(raw_list):
    if pd.isna(val):
      continue
    if isinstance(val, str) and not val.strip():
      continue
    keep_mask[i] = True
    if isinstance(val, (bool, np.bool_)):
      norm_val: Any = bool(val)
      all_zero_one = False
    elif isinstance(val, (int, np.integer)):
      norm_val = int(val)
      all_bool = False
      if norm_val not in (0, 1):
        all_zero_one = False
    elif isinstance(val, (float, np.floating)):
      all_bool = False
      if not np.isfinite(val):
        raise ValueError(
            f"Non-finite classification label {val!r} at row {i} in"
            f" '{target_col}'."
        )
      if float(val) in (0.0, 1.0):
        norm_val = int(round(float(val)))
      else:
        all_zero_one = False
        norm_val = (
            int(round(float(val))) if float(val).is_integer() else float(val)
        )
    else:
      all_bool = False
      text = str(val).strip()
      if text in ("0", "0.0"):
        norm_val = 0
      elif text in ("1", "1.0"):
        norm_val = 1
      else:
        all_zero_one = False
        norm_val = text
    cleaned[i] = norm_val
    present_vals.append(norm_val)

  if not present_vals:
    raise ValueError(
        f"Classification target '{target_col}' contains 0 non-null labels."
    )

  if all_bool:
    uniq = {bool(v) for v in present_vals}
    if len(uniq) != 2:
      raise ValueError(
          f"Binary classification target '{target_col}' must contain both"
          f" classes in training data; found only {sorted(uniq)!r}."
      )
    if positive_label is None or positive_label in (
        True,
        1,
        1.0,
        "true",
        "True",
        "1",
    ):
      class_labels: list[Any] = [False, True]
      pos_key: Any = True
    elif positive_label in (False, 0, 0.0, "false", "False", "0"):
      class_labels = [True, False]
      pos_key = False
    else:
      raise ValueError(
          f"positive_label={positive_label!r} not found in '{target_col}'"
          " boolean classes [False, True]."
      )
  elif all_zero_one:
    uniq_int = {int(v) for v in present_vals}
    if len(uniq_int) != 2:
      raise ValueError(
          f"Binary classification target '{target_col}' must contain both 0 and"
          f" 1 in training data; found only {sorted(uniq_int)!r}."
      )
    if positive_label is None or positive_label in (1, 1.0, "1", "1.0", True):
      class_labels = [0, 1]
      pos_key = 1
    elif positive_label in (0, 0.0, "0", "0.0", False):
      class_labels = [1, 0]
      pos_key = 0
    else:
      raise ValueError(
          f"positive_label={positive_label!r} not found in '{target_col}'"
          " binary classes [0, 1]."
      )
  else:
    canonical_by_lower: dict[str, Any] = {}
    for v in present_vals:
      key = str(v).strip().lower()
      if key not in canonical_by_lower:
        canonical_by_lower[key] = v
    if len(canonical_by_lower) != 2:
      raise ValueError(
          f"Binary classification target '{target_col}' requires exactly 2"
          f" distinct classes; found {len(canonical_by_lower)}:"
          f" {list(canonical_by_lower.values())!r}."
      )
    keys = list(canonical_by_lower.keys())
    if positive_label is not None:
      pos_cand = (
          int(round(float(positive_label)))
          if isinstance(positive_label, (float, np.floating))
          and float(positive_label).is_integer()
          else positive_label
      )
      pos_low = str(pos_cand).strip().lower()
      if pos_low not in canonical_by_lower:
        raise ValueError(
            f"positive_label={positive_label!r} not found in '{target_col}'"
            f" classes {list(canonical_by_lower.values())!r}."
        )
      neg_low = keys[0] if keys[1] == pos_low else keys[1]
    else:
      pos_matches = [k for k in keys if k in _POSITIVE_LABEL_TOKENS]
      neg_matches = [k for k in keys if k in _NEGATIVE_LABEL_TOKENS]
      if len(pos_matches) == 1:
        pos_low = pos_matches[0]
        neg_low = keys[0] if keys[1] == pos_low else keys[1]
      elif len(neg_matches) == 1:
        neg_low = neg_matches[0]
        pos_low = keys[0] if keys[1] == neg_low else keys[1]
      else:
        sorted_keys = sorted(keys)
        neg_low, pos_low = sorted_keys[0], sorted_keys[1]
    class_labels = [canonical_by_lower[neg_low], canonical_by_lower[pos_low]]
    pos_key = pos_low

  y_bin = np.full(n, np.nan, dtype=np.float64)
  for i, keep in enumerate(keep_mask):
    if not keep:
      continue
    v = cleaned[i]
    if all_bool or all_zero_one:
      y_bin[i] = 1.0 if v == pos_key else 0.0
    else:
      y_bin[i] = 1.0 if str(v).strip().lower() == pos_key else 0.0
  return y_bin, keep_mask, class_labels


def _label_matches(val: Any, target_lbl: Any) -> bool:
  """Matches a candidate label `val` against `target_lbl` across numeric/str promotions."""
  if isinstance(target_lbl, (bool, np.bool_)):
    if isinstance(val, (bool, np.bool_)):
      return bool(val) is bool(target_lbl)
    if isinstance(val, (int, float, np.number)) and np.isfinite(val):
      return abs(float(val) - (1.0 if target_lbl else 0.0)) < 1e-9
    return str(val).strip().lower() == ("true" if target_lbl else "false")
  if isinstance(target_lbl, (int, float, np.number)):
    target_f = float(target_lbl)
    if isinstance(val, (bool, np.bool_)):
      return target_f in (0.0, 1.0) and (1.0 if val else 0.0) == target_f
    if isinstance(val, (int, float, np.number)):
      return bool(np.isfinite(val)) and abs(float(val) - target_f) < 1e-9
    sval = str(val).strip().lower()
    if target_f in (0.0, 1.0) and sval in ("false", "true"):
      return (1.0 if sval == "true" else 0.0) == target_f
    m = _CENSORED_NUM_RE.match(sval)
    if m is not None and m.group(1) is None:
      return abs(float(m.group(2)) - target_f) < 1e-9
    return False
  return str(val).strip().lower() == str(target_lbl).strip().lower()


def encode_classification_targets(
    series: pd.Series,
    class_labels: Sequence[Any],
    target_col: str = "target",
) -> tuple[np.ndarray, np.ndarray]:
  """Encodes a holdout/full target Series using pre-established `class_labels`."""
  if len(class_labels) != 2:
    raise ValueError(
        f"class_labels must have length 2; got {list(class_labels)!r}."
    )
  neg_lbl, pos_lbl = class_labels[0], class_labels[1]
  both_non_numeric_str = (
      isinstance(neg_lbl, str)
      and isinstance(pos_lbl, str)
      and (
          _CENSORED_NUM_RE.match(neg_lbl.strip()) is None
          and _CENSORED_NUM_RE.match(pos_lbl.strip()) is None
      )
  )

  raw_list = pd.Series(series).tolist()
  n = len(raw_list)
  y_bin = np.full(n, np.nan, dtype=np.float64)
  keep_mask = np.zeros(n, dtype=bool)

  for i, val in enumerate(raw_list):
    if pd.isna(val) or (isinstance(val, str) and not val.strip()):
      continue
    if _label_matches(val, neg_lbl):
      y_bin[i] = 0.0
      keep_mask[i] = True
    elif _label_matches(val, pos_lbl):
      y_bin[i] = 1.0
      keep_mask[i] = True
    elif (
        both_non_numeric_str
        and isinstance(val, (int, float, np.number))
        and not isinstance(val, (bool, np.bool_))
        and float(val) in (0.0, 1.0)
    ):
      y_bin[i] = float(int(round(float(val))))
      keep_mask[i] = True
    else:
      raise ValueError(
          f"Unrecognized class label {val!r} at row {i} in '{target_col}';"
          f" expected one of {list(class_labels)!r}."
      )
  return y_bin, keep_mask


def safe_classification_stats(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, float]:
  """Computes ROC-AUC, PR-AUC, MCC, Balanced Accuracy, Brier, and Log-Loss safely."""
  if len(y_true) == 0 or len(y_prob) == 0:
    return {
        "roc_auc": 0.0,
        "pr_auc": 0.0,
        "mcc": 0.0,
        "balanced_acc": 0.0,
        "brier": 0.0,
        "log_loss": 0.0,
    }
  y_t = np.asarray(y_true, dtype=np.float64).reshape(-1)
  y_p = np.clip(np.asarray(y_prob, dtype=np.float64).reshape(-1), 0.0, 1.0)
  mask = np.isfinite(y_t) & np.isfinite(y_p)
  y_t = y_t[mask]
  y_p = y_p[mask]
  if len(y_t) == 0:
    return {
        "roc_auc": 0.0,
        "pr_auc": 0.0,
        "mcc": 0.0,
        "balanced_acc": 0.0,
        "brier": 0.0,
        "log_loss": 0.0,
    }

  y_int = (y_t >= 0.5).astype(np.int64)
  y_cls = (y_p >= threshold).astype(np.int64)
  brier = float(np.mean((y_t - y_p) ** 2))
  ll = float(log_loss(y_int, np.clip(y_p, 1e-7, 1.0 - 1e-7), labels=[0, 1]))

  has_both_classes = len(np.unique(y_int)) >= 2
  if has_both_classes:
    roc_auc = float(roc_auc_score(y_int, y_p))
    pr_auc = float(average_precision_score(y_int, y_p))
    bal_acc = float(balanced_accuracy_score(y_int, y_cls))
  else:
    roc_auc = float("nan")
    pr_auc = float("nan")
    bal_acc = float(np.mean(y_int == y_cls))

  with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    mcc = float(matthews_corrcoef(y_int, y_cls)) if len(y_int) >= 2 else 0.0
  if np.isnan(mcc):
    mcc = 0.0

  return {
      "roc_auc": roc_auc,
      "pr_auc": pr_auc,
      "mcc": mcc,
      "balanced_acc": bal_acc,
      "brier": brier,
      "log_loss": ll,
  }


class AdaptiveLogisticClassifier(BaseEstimator):
  """Regularized logistic classifier that adapts inner CV to tiny class counts."""

  def __init__(
      self,
      penalty: str = "l2",
      l1_ratios: Sequence[float] | None = None,
      random_state: int = _DEFAULT_CLASSIFIER_SEED,
  ) -> None:
    self.penalty = penalty
    self.l1_ratios = l1_ratios
    self.random_state = random_state

  def fit(self, X: np.ndarray, y: np.ndarray) -> "AdaptiveLogisticClassifier":
    y_int = np.asarray(y, dtype=np.int64)
    classes, counts = np.unique(y_int, return_counts=True)
    if len(classes) < 2:
      self.model_: Any = DummyClassifier(strategy="prior").fit(X, y_int)
      return self

    min_count = int(np.min(counts))
    is_enet = self.penalty == "elasticnet"
    max_iter = 3000 if is_enet else 2000
    modern = (
        "use_legacy_attributes" in inspect.signature(
            LogisticRegressionCV
        ).parameters
    )
    with warnings.catch_warnings():
      warnings.simplefilter("ignore", category=ConvergenceWarning)
      if min_count >= 2:
        cv_kw: dict[str, Any] = {
            "Cs": 10 if is_enet else 15,
            "cv": min(3, min_count),
            "scoring": "neg_log_loss",
            "class_weight": "balanced",
            "max_iter": max_iter,
            "random_state": self.random_state,
        }
        if modern:
          cv_kw.update(
              solver="saga" if is_enet else "lbfgs",
              l1_ratios=(
                  tuple(self.l1_ratios or _DEFAULT_ELASTICNET_L1_RATIOS)
                  if is_enet
                  else (0.0,)
              ),
              use_legacy_attributes=False,
          )
        elif is_enet:
          cv_kw.update(
              penalty="elasticnet",
              solver="saga",
              l1_ratios=list(self.l1_ratios or _DEFAULT_ELASTICNET_L1_RATIOS),
          )
        else:
          cv_kw["penalty"] = "l2"
        self.model_ = LogisticRegressionCV(**cv_kw)
      else:
        lr_kw: dict[str, Any] = {
            "C": 1.0,
            "class_weight": "balanced",
            "max_iter": max_iter,
            "random_state": self.random_state,
        }
        if modern:
          if is_enet:
            lr_kw.update(solver="saga", l1_ratio=0.5)
          else:
            lr_kw["l1_ratio"] = 0.0
        elif is_enet:
          lr_kw.update(penalty="elasticnet", solver="saga", l1_ratio=0.5)
        else:
          lr_kw["penalty"] = "l2"
        self.model_ = LogisticRegression(**lr_kw)
      self.model_.fit(X, y_int)
    return self

  def predict(self, X: np.ndarray) -> np.ndarray:
    return self.model_.predict(X)

  def predict_proba(self, X: np.ndarray) -> np.ndarray:
    return self.model_.predict_proba(X)

  @property
  def classes_(self) -> np.ndarray:
    return np.asarray(self.model_.classes_)

  @property
  def coef_(self) -> np.ndarray:
    return self.model_.coef_


class AdaptiveSVCClassifier(BaseEstimator):
  """Calibrated RBF SVC classifier adapting inner calibration CV to small N."""

  def __init__(
      self,
      C: float = 2.0,
      gamma: Any = "scale",
      random_state: int = _DEFAULT_CLASSIFIER_SEED,
  ) -> None:
    self.C = C
    self.gamma = gamma
    self.random_state = random_state

  def fit(self, X: np.ndarray, y: np.ndarray) -> "AdaptiveSVCClassifier":
    y_int = np.asarray(y, dtype=np.int64)
    classes, counts = np.unique(y_int, return_counts=True)
    if len(classes) < 2:
      self.model_: Any = DummyClassifier(strategy="prior").fit(X, y_int)
      return self
    min_count = int(np.min(counts))
    base_svc = SVC(
        C=self.C,
        kernel="rbf",
        gamma=self.gamma,
        class_weight="balanced",
        random_state=self.random_state,
    )
    if min_count >= 2:
      cal_kwargs: dict[str, Any] = {"cv": min(3, min_count)}
      if "ensemble" in inspect.signature(CalibratedClassifierCV).parameters:
        cal_kwargs["ensemble"] = False
      self.model_ = CalibratedClassifierCV(base_svc, **cal_kwargs)
      self.model_.fit(X, y_int)
    else:
      self.model_ = base_svc.fit(X, y_int)
    return self

  def predict(self, X: np.ndarray) -> np.ndarray:
    return self.model_.predict(X)

  def predict_proba(self, X: np.ndarray) -> np.ndarray:
    if hasattr(self.model_, "predict_proba"):
      return self.model_.predict_proba(X)
    scores = np.asarray(
        self.model_.decision_function(X), dtype=np.float64
    ).reshape(-1)
    pos = expit(scores)
    return np.column_stack([1.0 - pos, pos])

  @property
  def classes_(self) -> np.ndarray:
    return np.asarray(self.model_.classes_)


def is_gaussian_process_estimator(estimator: Any) -> bool:
  """Returns True if `estimator` (or a wrapped inner model) is an exact GP."""
  cur = estimator
  for _ in range(6):
    if isinstance(cur, (GaussianProcessRegressor, GaussianProcessClassifier)):
      return True
    nxt = getattr(cur, "estimator", None)
    if nxt is None:
      nxt = getattr(cur, "base_estimator", None)
    if nxt is None or nxt is cur:
      break
    cur = nxt
  return False


def get_classification_param_grids(
    model_capacity: str = "small",
) -> dict[str, dict[str, list[Any]]]:
  """Returns capacity-appropriate inner parameter grids for classifiers."""
  cap = model_capacity.strip().lower()
  grid_map = _CLASSIFICATION_PARAM_GRIDS_BY_CAPACITY.get(
      cap, _LARGE_CLASSIFICATION_INNER_PARAM_GRIDS
  )
  return copy.deepcopy(grid_map)


def build_default_classification_models(
    n_train: int,
    n_jobs: int = 1,
    *,
    model_capacity: str = "small",
    include_gp: bool = False,
    max_gp_samples: int = 10000,
    max_svr_samples: int = 10000,
    warn_skipped: bool = False,
) -> dict[str, Any]:
  """Constructs the scale-aware binary classification baseline zoo."""
  cap = model_capacity.strip().lower()
  eff_cap = cap if cap in _RF_CLASSIFIER_DEFAULTS_BY_CAPACITY else "large"
  models: dict[str, Any] = {
      "LogisticRegressionCV": AdaptiveLogisticClassifier(
          penalty="l2", random_state=_DEFAULT_CLASSIFIER_SEED
      ),
      "ElasticNet Logistic": AdaptiveLogisticClassifier(
          penalty="elasticnet",
          l1_ratios=_DEFAULT_ELASTICNET_L1_RATIOS,
          random_state=_DEFAULT_CLASSIFIER_SEED,
      ),
  }
  if n_train <= max_svr_samples:
    models["SVC (RBF)"] = AdaptiveSVCClassifier(**_DEFAULT_SVC_PARAMS)
  elif warn_skipped:
    print(
        f"Notice: skipping 'SVC (RBF)' because N_train={n_train:,} exceeds"
        f" max_svr_samples={max_svr_samples:,} (pass --max-svr-samples to"
        " override).",
        file=sys.stderr,
    )

  models["Random Forest"] = RandomForestClassifier(
      **_RF_CLASSIFIER_DEFAULTS_BY_CAPACITY[eff_cap],
      n_jobs=n_jobs,
  )
  if eff_cap in _GB_CLASSIFIER_DEFAULTS_BY_CAPACITY:
    models["Gradient Boosting"] = GradientBoostingClassifier(
        **_GB_CLASSIFIER_DEFAULTS_BY_CAPACITY[eff_cap]
    )
  if eff_cap in _HGB_CLASSIFIER_DEFAULTS_BY_CAPACITY:
    models["HistGradientBoosting"] = HistGradientBoostingClassifier(
        **_HGB_CLASSIFIER_DEFAULTS_BY_CAPACITY[eff_cap]
    )

  if include_gp:
    if n_train <= max_gp_samples:
      models["GP (Matern)"] = GaussianProcessClassifier(
          kernel=ConstantKernel(1.0) * Matern(nu=_DEFAULT_GP_NU),
          random_state=_DEFAULT_CLASSIFIER_SEED,
          max_iter_predict=_DEFAULT_GP_MAX_ITER_PREDICT,
      )
    elif warn_skipped:
      print(
          f"Notice: skipping 'GP (Matern)' because N_train={n_train:,} exceeds"
          f" max_gp_samples={max_gp_samples:,} (O(N^3) Cholesky guard; pass"
          " --max-gp-samples to override).",
          file=sys.stderr,
      )
  return models


def _call_smiles_method(
    method: Callable[..., Any],
    smiles: Sequence[str],
    x_extra: np.ndarray | None = None,
    **kwargs: Any,
) -> Any:
  """Calls `method(smiles, ...)` passing `x_extra` only if accepted/needed."""
  sig = inspect.signature(method)
  params = list(sig.parameters.values())
  pos_params = [
      p
      for p in params
      if p.kind in (
          inspect.Parameter.POSITIONAL_ONLY,
          inspect.Parameter.POSITIONAL_OR_KEYWORD,
      )
  ]
  has_varargs = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params)
  has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params)
  param_names = {p.name for p in params}
  if x_extra is not None:
    if "x_extra" in param_names or has_varkw:
      return method(smiles, x_extra=x_extra, **kwargs)
    if (
        len(pos_params) >= 2
        and pos_params[1].default is inspect.Parameter.empty
        and pos_params[1].name not in kwargs
        and pos_params[1].name != "return_std"
    ) or has_varargs:
      return method(smiles, x_extra, **kwargs)
  return method(smiles, **kwargs)


def fit_model_unified(
    model: Any,
    X_or_smiles: Any,
    y: np.ndarray,
    *,
    input_mode: str = "tabular",
    x_extra: np.ndarray | None = None,
    task_type: str = "regression",
) -> Any:
  """Fits either a tabular `(X, y)` or SMILES-native `(smiles, y)` estimator."""
  y_fit = (
      np.asarray(y, dtype=np.int64)
      if task_type == "classification"
      else np.asarray(y, dtype=np.float64)
  )
  inner = (
      model.estimator if isinstance(model, PortableCustomEstimator) else model
  )
  with joblib.parallel_config(backend="threading"):
    if input_mode == "smiles":
      smi_list = [str(s) for s in X_or_smiles]
      sig = inspect.signature(inner.fit)
      params = list(sig.parameters.values())
      pos_params = [
          p
          for p in params
          if p.kind in (
              inspect.Parameter.POSITIONAL_ONLY,
              inspect.Parameter.POSITIONAL_OR_KEYWORD,
          )
      ]
      has_varargs = any(
          p.kind == inspect.Parameter.VAR_POSITIONAL for p in params
      )
      has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params)
      param_names = {p.name for p in params}
      if x_extra is not None:
        if "x_extra" in param_names or has_varkw:
          inner.fit(smi_list, y_fit, x_extra=x_extra)
        elif (
            len(pos_params) >= 3
            and pos_params[2].default is inspect.Parameter.empty
        ) or has_varargs:
          inner.fit(smi_list, y_fit, x_extra)
        else:
          inner.fit(smi_list, y_fit)
      else:
        inner.fit(smi_list, y_fit)
    else:
      inner.fit(X_or_smiles, y_fit)
  return model


def _supports_return_std(predict_fn: Callable[..., Any]) -> bool:
  """Returns True if `predict_fn` explicitly declares `return_std`."""
  try:
    sig = inspect.signature(predict_fn)
  except (TypeError, ValueError):
    return False
  return "return_std" in sig.parameters


def model_supports_uncertainty(
    model: Any, *, task_type: str = "regression"
) -> bool:
  """Returns True if `model` emits predictive standard deviations."""
  raw_target = (
      model.estimator if isinstance(model, PortableCustomEstimator) else model
  )
  if (
      hasattr(raw_target, "predict_with_std")
      and getattr(raw_target, "supports_uncertainty", lambda: True)()
  ):
    return True
  if task_type != "classification" and hasattr(raw_target, "predict"):
    return _supports_return_std(raw_target.predict)
  return False


def _is_positive_class_token(cls_val: Any) -> bool:
  """Returns True if `cls_val` represents binary positive class `1` / `True`."""
  if isinstance(cls_val, (bool, np.bool_)):
    return bool(cls_val) is True
  if isinstance(cls_val, (int, float, np.number)):
    return bool(np.isfinite(cls_val)) and abs(float(cls_val) - 1.0) < 1e-9
  return str(cls_val).strip().lower() in _POSITIVE_LABEL_TOKENS


def _extract_positive_proba(probs_raw: Any, model_obj: Any) -> np.ndarray:
  """Extracts `P(y=1)` from `predict_proba` output, handling `(N, 1)` & `classes_`."""
  probs_arr = np.asarray(probs_raw, dtype=np.float64)
  if probs_arr.ndim != 2:
    return probs_arr.reshape(-1)

  classes = getattr(model_obj, "classes_", None)
  if classes is None and hasattr(model_obj, "estimator_"):
    classes = getattr(model_obj.estimator_, "classes_", None)

  if classes is not None:
    cls_list = list(classes)
    if len(cls_list) == probs_arr.shape[1]:
      pos_indices = [
          idx for idx, c in enumerate(cls_list) if _is_positive_class_token(c)
      ]
      if len(pos_indices) == 1:
        return probs_arr[:, pos_indices[0]]
      if probs_arr.shape[1] == 1:
        return np.zeros(probs_arr.shape[0], dtype=np.float64)

  if probs_arr.shape[1] >= 2:
    return probs_arr[:, 1]
  return probs_arr[:, 0]


def predict_with_uncertainty(
    model: Any,
    X_or_smiles: Any,
    *,
    input_mode: str = "tabular",
    x_extra: np.ndarray | None = None,
    task_type: str = "regression",
) -> tuple[np.ndarray, np.ndarray | None]:
  """Runs prediction (and optional uncertainty `std`) for tabular or SMILES models.

  Supports:
  - Custom `model.predict_with_std(...) -> (preds, stds)`
  - Scikit-learn `model.predict(..., return_std=True) -> (preds, stds)` (e.g.,
    `GaussianProcessRegressor`, `BayesianRidge`, `ARDRegression`)
  - Binary classification positive-class probabilities via `predict_proba` (or
    `decision_function` passed through `expit` when `predict_proba` is absent).

  Args:
    model: Fitted estimator (tabular or SMILES-native).
    X_or_smiles: Feature matrix `X` (`input_mode="tabular"`) or sequence of
      SMILES strings (`input_mode="smiles"`).
    input_mode: `"tabular"` or `"smiles"`.
    x_extra: Optional auxiliary numeric matrix for hybrid SMILES models.
    task_type: `"regression"` or `"classification"`.

  Returns:
    Tuple `(predictions, std_or_none)` where `predictions` is a 1D `float64`
    array (continuous values for regression, positive-class probabilities in
    `[0, 1]` for classification) and `std_or_none` is a 1D `float64` array of
    non-negative standard deviations when available, else `None`.
  """
  raw_target = (
      model.estimator if isinstance(model, PortableCustomEstimator) else model
  )
  inputs = (
      [str(s) for s in X_or_smiles] if input_mode == "smiles" else X_or_smiles
  )

  if (
      hasattr(raw_target, "predict_with_std")
      and getattr(raw_target, "supports_uncertainty", lambda: True)()
  ):
    if input_mode == "smiles":
      mean_raw, std_raw = _call_smiles_method(
          raw_target.predict_with_std, inputs, x_extra=x_extra
      )
    else:
      mean_raw, std_raw = raw_target.predict_with_std(inputs)
    preds = np.asarray(mean_raw, dtype=np.float64).reshape(-1)
    stds = np.maximum(0.0, np.asarray(std_raw, dtype=np.float64).reshape(-1))
    if task_type == "classification":
      preds = np.clip(preds, 0.0, 1.0)
    return preds, stds

  if task_type == "classification":
    if hasattr(raw_target, "predict_proba"):
      probs_raw = (
          _call_smiles_method(raw_target.predict_proba, inputs, x_extra=x_extra)
          if input_mode == "smiles"
          else raw_target.predict_proba(inputs)
      )
      pos_prob = _extract_positive_proba(probs_raw, raw_target)
      return np.clip(pos_prob, 0.0, 1.0), None

    if hasattr(raw_target, "decision_function"):
      scores_raw = (
          _call_smiles_method(
              raw_target.decision_function, inputs, x_extra=x_extra
          )
          if input_mode == "smiles"
          else raw_target.decision_function(inputs)
      )
      scores = np.asarray(scores_raw, dtype=np.float64).reshape(-1)
      classes = getattr(raw_target, "classes_", None)
      if (
          classes is not None
          and len(classes) == 2
          and _is_positive_class_token(classes[0])
          and not _is_positive_class_token(classes[1])
      ):
        scores = -scores
      return np.clip(expit(scores), 0.0, 1.0), None

    pred_raw = (
        _call_smiles_method(raw_target.predict, inputs, x_extra=x_extra)
        if input_mode == "smiles"
        else raw_target.predict(inputs)
    )
    return (
        np.clip(np.asarray(pred_raw, dtype=np.float64).reshape(-1), 0.0, 1.0),
        None,
    )

  # Regression path: check `return_std=True` on inner estimator if not bounded.
  if _supports_return_std(raw_target.predict):
    mean_raw, std_raw = (
        _call_smiles_method(
            raw_target.predict, inputs, x_extra=x_extra, return_std=True
        )
        if input_mode == "smiles"
        else raw_target.predict(inputs, return_std=True)
    )
    preds = np.asarray(mean_raw, dtype=np.float64).reshape(-1)
    stds = np.maximum(0.0, np.asarray(std_raw, dtype=np.float64).reshape(-1))
    return preds, stds

  pred_raw = (
      _call_smiles_method(model.predict, inputs, x_extra=x_extra)
      if input_mode == "smiles"
      else model.predict(inputs)
  )
  return np.asarray(pred_raw, dtype=np.float64).reshape(-1), None


def _expand_param_grid(
    param_grid: Mapping[str, Sequence[Any]],
) -> list[dict[str, Any]]:
  """Expands a parameter grid mapping into deterministic Cartesian dicts."""
  keys = list(param_grid.keys())
  if not keys:
    return []
  combos: list[dict[str, Any]] = [{}]
  for k in keys:
    vals = list(param_grid[k])
    if not vals:
      continue
    combos = [{**c, k: v} for c in combos for v in vals]
  return combos


def _apply_estimator_params(est: Any, params: Mapping[str, Any]) -> None:
  """Sets hyperparameters on `est` across sklearn and plain custom classes."""
  while isinstance(est, PortableCustomEstimator):
    est = est.estimator
  if hasattr(est, "set_params"):
    try:
      est.set_params(**params)
      return
    except (ValueError, TypeError, AttributeError):
      pass
  for pk, pv in params.items():
    if "__" in pk:
      prefix, rest = pk.split("__", 1)
      sub = getattr(est, prefix, None)
      if sub is not None:
        _apply_estimator_params(sub, {rest: pv})
        continue
    setattr(est, pk, pv)


def tune_smiles_model(
    builder: Callable[[], Any],
    param_grid: Mapping[str, Sequence[Any]] | None,
    smiles: Sequence[str],
    y: np.ndarray,
    *,
    x_extra: np.ndarray | None = None,
    task_type: str = "regression",
    max_inner_splits: int = 4,
    source_module_path: str | None = None,
) -> tuple[Any, dict[str, Any]]:
  """Leakage-free inner K-fold hyperparameter search for SMILES-native models."""
  combos = _expand_param_grid(param_grid) if param_grid else []
  n = len(y)
  if not combos or n < 4:
    est = builder()
    fit_model_unified(
        est,
        smiles,
        y,
        input_mode="smiles",
        x_extra=x_extra,
        task_type=task_type,
    )
    return maybe_wrap_portable(est, source_module_path), {
        "inner_search": "none",
        "params": {},
    }

  n_splits = max(2, min(max_inner_splits, n // 2))
  if task_type == "classification":
    y_int = np.asarray(y, dtype=np.int64)
    _, counts = np.unique(y_int, return_counts=True)
    min_cls = int(np.min(counts)) if len(counts) >= 2 else 0
    if min_cls < 2:
      est = builder()
      fit_model_unified(
          est,
          smiles,
          y_int,
          input_mode="smiles",
          x_extra=x_extra,
          task_type="classification",
      )
      return maybe_wrap_portable(est, source_module_path), {
          "inner_search": "none",
          "params": {},
      }
    inner_splits = list(
        StratifiedKFold(
            n_splits=min(n_splits, min_cls), shuffle=True, random_state=42
        ).split(np.zeros(n), y_int)
    )
  else:
    inner_splits = list(
        KFold(n_splits=n_splits, shuffle=True, random_state=42).split(
            np.zeros(n)
        )
    )

  best_params: dict[str, Any] = combos[0]
  best_score = -float("inf")
  for params in combos:
    oof = np.zeros(n, dtype=np.float64)
    for tr_idx, val_idx in inner_splits:
      cand = builder()
      _apply_estimator_params(cand, params)
      smi_tr = [smiles[int(i)] for i in tr_idx]
      smi_val = [smiles[int(i)] for i in val_idx]
      ext_tr = x_extra[tr_idx] if x_extra is not None else None
      ext_val = x_extra[val_idx] if x_extra is not None else None
      fit_model_unified(
          cand,
          smi_tr,
          y[tr_idx],
          input_mode="smiles",
          x_extra=ext_tr,
          task_type=task_type,
      )
      preds_val, _ = predict_with_uncertainty(
          cand,
          smi_val,
          input_mode="smiles",
          x_extra=ext_val,
          task_type=task_type,
      )
      oof[val_idx] = preds_val
    if task_type == "classification":
      stats = safe_classification_stats(y, oof)
      score = (
          stats["roc_auc"] if np.isfinite(stats["roc_auc"]) else -stats["brier"]
      )
    else:
      score = -float(np.mean((np.asarray(y, dtype=np.float64) - oof) ** 2))
    if score > best_score:
      best_score = score
      best_params = params

  winner = builder()
  _apply_estimator_params(winner, best_params)
  fit_model_unified(
      winner,
      smiles,
      y,
      input_mode="smiles",
      x_extra=x_extra,
      task_type=task_type,
  )
  return maybe_wrap_portable(winner, source_module_path), {
      "inner_search": f"grid ({len(inner_splits)}-fold)",
      "params": best_params,
  }


class _UnifiedTabularScorer:
  """Picklable callable scorer avoiding sklearn 1.6+ classifier/regressor tags."""

  def __init__(self, task_type: str) -> None:
    self.task_type = task_type

  def __call__(
      self, estimator: Any, x_val: np.ndarray, y_val: np.ndarray
  ) -> float:
    preds, _ = predict_with_uncertainty(
        estimator,
        x_val,
        input_mode="tabular",
        task_type=self.task_type,
    )
    if self.task_type == "classification":
      stats = safe_classification_stats(y_val, preds)
      return (
          stats["roc_auc"] if np.isfinite(stats["roc_auc"]) else -stats["brier"]
      )
    diff = np.asarray(y_val, dtype=np.float64).reshape(-1) - preds
    return -float(np.mean(diff**2))


def tune_tabular_classifier_or_custom(
    model: Any,
    grid: Mapping[str, Sequence[Any]] | None,
    x: np.ndarray,
    y: np.ndarray,
    *,
    task_type: str = "regression",
    max_inner_splits: int = 5,
    n_jobs: int = 1,
    source_module_path: str | None = None,
) -> tuple[Any, dict[str, Any]]:
  """Runs inner hyperparameter search for tabular custom models or classifiers."""
  raw_model = (
      model.estimator if isinstance(model, PortableCustomEstimator) else model
  )
  if not grid or len(y) < 4:
    fit_model_unified(
        raw_model, x, y, input_mode="tabular", task_type=task_type
    )
    return maybe_wrap_portable(raw_model, source_module_path), {
        "inner_search": "none",
        "params": {},
    }

  n_splits = max(2, min(max_inner_splits, len(y) // 2))
  if task_type == "classification":
    y_fit = np.asarray(y, dtype=np.int64)
    _, counts = np.unique(y_fit, return_counts=True)
    min_cls = int(np.min(counts)) if len(counts) >= 2 else 0
    if min_cls < 2:
      fit_model_unified(
          raw_model, x, y_fit, input_mode="tabular", task_type="classification"
      )
      return maybe_wrap_portable(raw_model, source_module_path), {
          "inner_search": "none",
          "params": {},
      }
    cv_obj: Any = StratifiedKFold(
        n_splits=min(n_splits, min_cls), shuffle=True, random_state=42
    )
  else:
    y_fit = np.asarray(y, dtype=np.float64)
    cv_obj = KFold(n_splits=n_splits, shuffle=True, random_state=42)

  is_bounded = type(raw_model).__name__ == "BoundedRegressor" and hasattr(
      raw_model, "estimator"
  )
  resolved_grid = {
      (
          f"estimator__{k}"
          if is_bounded and not k.startswith("estimator__")
          else k
      ): list(v)
      for k, v in grid.items()
  }
  inner_target = raw_model.estimator if is_bounded else raw_model
  if not hasattr(raw_model, "get_params") or not hasattr(
      inner_target, "get_params"
  ):
    combos = _expand_param_grid(resolved_grid)
    splits = list(cv_obj.split(x, y_fit))
    scorer = _UnifiedTabularScorer(task_type)
    best_params = combos[0]
    best_score = -float("inf")
    for params in combos:
      fold_scores = []
      for tr_idx, val_idx in splits:
        cand = copy.deepcopy(raw_model)
        _apply_estimator_params(cand, params)
        fit_model_unified(
            cand,
            x[tr_idx],
            y_fit[tr_idx],
            input_mode="tabular",
            task_type=task_type,
        )
        fold_scores.append(scorer(cand, x[val_idx], y_fit[val_idx]))
      mean_sc = float(np.mean(fold_scores))
      if mean_sc > best_score:
        best_score = mean_sc
        best_params = params
    winner = copy.deepcopy(raw_model)
    _apply_estimator_params(winner, best_params)
    fit_model_unified(
        winner, x, y_fit, input_mode="tabular", task_type=task_type
    )
    return maybe_wrap_portable(winner, source_module_path), {
        "inner_search": f"grid ({cv_obj.n_splits}-fold)",
        "params": best_params,
    }

  grid_model = raw_model
  orig_n_jobs: Any = None
  restore_n_jobs = False
  if n_jobs > 1 and hasattr(inner_target, "get_params"):
    inner_params = inner_target.get_params(deep=False)
    if "n_jobs" in inner_params:
      orig_n_jobs = inner_params["n_jobs"]
      restore_n_jobs = True
      grid_model = sklearn_base.clone(raw_model)
      if is_bounded:
        grid_model.estimator.set_params(n_jobs=1)
      else:
        grid_model.set_params(n_jobs=1)

  search = GridSearchCV(
      grid_model,
      resolved_grid,
      cv=cv_obj,
      scoring=_UnifiedTabularScorer(task_type),
      n_jobs=n_jobs,
      refit=True,
  )
  with warnings.catch_warnings():
    warnings.simplefilter("ignore", category=ConvergenceWarning)
    if n_jobs > 1:
      with joblib.parallel_backend("threading", n_jobs=n_jobs):
        search.fit(x, y_fit)
    else:
      search.fit(x, y_fit)
  best_est = search.best_estimator_
  if (
      restore_n_jobs
      and "n_jobs" not in search.best_params_
      and "estimator__n_jobs" not in search.best_params_
  ):
    best_inner = best_est.estimator if is_bounded else best_est
    best_inner.set_params(n_jobs=orig_n_jobs)
  return maybe_wrap_portable(best_est, source_module_path), {
      "inner_search": f"grid ({cv_obj.n_splits}-fold)",
      "params": search.best_params_,
  }


def main() -> None:
  """CLI validator to inspect `--custom-model` wrapper specifications."""
  sys.modules.setdefault("custom_model_api", sys.modules[__name__])
  scripts_dir = os.path.dirname(os.path.abspath(__file__))
  if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)
  parser = argparse.ArgumentParser(
      description=(
          "Validate and inspect custom ML model wrapper specifications for"
          " cheminformatics_ml."
      )
  )
  parser.add_argument(
      "--inspect",
      "--custom-model",
      "--custom_model",
      dest="inspect_refs",
      action="append",
      required=True,
      help=(
          "Path to a custom model Python file or module[:Symbol] (repeatable)."
      ),
  )
  args = parser.parse_args()
  specs = load_custom_model_specs(args.inspect_refs)
  print(f"Validated {len(specs)} CustomModelSpec definition(s):")
  for idx, spec in enumerate(specs, 1):
    instance = spec.builder()
    eff_task = (
        "classification" if spec.task_type == "classification" else "regression"
    )
    has_std = model_supports_uncertainty(instance, task_type=eff_task)
    print(
        f"  {idx}. {spec.name} -> {type(instance).__name__}"
        f" (input_mode={spec.input_mode}, task_type={spec.task_type},"
        f" preprocess={spec.preprocess}, uncertainty={has_std})"
    )


if __name__ == "__main__":
  main()
