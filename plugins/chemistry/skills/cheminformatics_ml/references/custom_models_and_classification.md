# Pluggable Custom ML Models, Binary Classification, and Predictive Uncertainty

`cheminformatics-ml` is model-agnostic: any estimator or neural/graph/Bayesian
architecture requested by the user can be benchmarked head-to-head inside the
exact same leakage-free splitting (temporal, Bemis-Murcko scaffold, or nested
cross-validation), paired block-centered Tukey HSD statistical tiering, max-data
`.joblib` bundle persistence, and Tanimoto Applicability Domain (AD) prospective
scoring pipeline (`predict_potency.py`).

Third-party libraries (`xgboost`, `lightgbm`, `catboost`, `chemprop`, `torch`,
`gpytorch`, etc.) are kept out of the core skill's default PEP 723 header so
standard runs stay lightweight; pass `--with <pkg>` to `uv run` when executing a
custom wrapper that requires an external package.

--------------------------------------------------------------------------------

## 1. End-to-End CLI Workflow (`--custom-model`)

Write a small Python wrapper module (for example `/tmp/user_models.py`) that
exposes `CUSTOM_MODELS` (a `CustomModelSpec` or list of `CustomModelSpec`
instances) or `get_custom_models()`.

1.  **Validate the wrapper contract before benchmarking**:

    ```bash
    PYTHONPATH="$(uv run ../rdkit_general/scripts/skill_paths.py)${PYTHONPATH:+:$PYTHONPATH}" \
      uv run --with xgboost scripts/custom_model_api.py \
      --inspect /tmp/user_models.py
    ```

2.  **Benchmark alongside (or instead of) the built-in baselines and persist the
    winning bundle**:

    ```bash
    PYTHONPATH="$(uv run ../rdkit_general/scripts/skill_paths.py)${PYTHONPATH:+:$PYTHONPATH}" \
      uv run --with xgboost scripts/congeneric_series_ml.py \
      --input-csv series.csv \
      --smiles-col SMILES \
      --target-col pIC50 \
      --custom-model /tmp/user_models.py \
      --model-dir models \
      --output-csv benchmark_summary.csv \
      --output-predictions cv_predictions.csv \
      --output-metrics metrics.json
    ```

    -   Add `--no-default-models` to evaluate **only** the user-requested custom
        models (skipping the built-in regime baseline zoo — `5` models in
        `small`, `6` in `medium` with `HistGradientBoosting`, and `4`–`5` in
        `large` depending on `--max-svr-samples`, plus optional `GP (Matern)`
        via `--include-gp`; 3D conformer embedding is also automatically skipped
        when all active custom models are pure SMILES-only models without
        `extra_cols`).
    -   Pass `--models "XGBoost,RidgeCV"` to restrict evaluation to an explicit
        comma-separated allowlist of model names.
    -   Repeat `--custom-model <path.py[:Symbol]>` to combine multiple model
        files in one run.

3.  **Run prospective scoring + Tanimoto Applicability Domain checks**:

    ```bash
    PYTHONPATH="$(uv run ../rdkit_general/scripts/skill_paths.py)${PYTHONPATH:+:$PYTHONPATH}" \
      uv run --with xgboost scripts/predict_potency.py \
      --model-path models/pIC50_maxdata_model.joblib \
      --input-csv virtual_library.csv \
      --smiles-col SMILES \
      --output-csv scored_virtual_library.csv
    ```

    `PortableCustomEstimator` records the wrapper file path inside the `.joblib`
    bundle so `predict_potency.py` automatically re-imports
    `/tmp/user_models.py` in fresh processes. If the `.py` file was moved to a
    new path after bundle creation, pass
    `--custom-module /new/path/user_models.py` to `predict_potency.py`.

--------------------------------------------------------------------------------

## 2. `CustomModelSpec` Contract

```python
from custom_model_api import CustomModelSpec
```

Key fields on `CustomModelSpec`:

-   `name` (`str`): Unique display name in benchmark tables, Tukey HSD tiers,
    and saved bundles (e.g., `"XGBoost"`, `"GP_Matern"`, `"Chemprop_MPNN"`).
-   `builder` (`Callable[[], Any]`): Zero-argument factory returning a **fresh
    unfitted** estimator on every call (mandatory so outer/inner CV folds and
    100%-data refits never share state).
-   `input_mode` (`"tabular"` | `"smiles"`, default `"tabular"`):
    -   `"tabular"`: Estimator consumes `(X, y)` feature matrices across the
        active feature sets (`2D Descriptors`, `Morgan Circular FP`, `Hybrid`,
        etc., or a subset listed in `feature_sets=("2D Descriptors",)`).
    -   `"smiles"`: Estimator subclasses `BaseSmilesModel` (or wraps a custom
        featurizer via `FeaturizerModelWrapper`) and consumes
        `fit(smiles_list, y, x_extra=...)` directly on canonical SMILES strings,
        with optional `extra_cols=("MW", "cLogP")` tabular side-features.
-   `task_type` (`"auto"` | `"regression"` | `"classification"`, default
    `"auto"`): Guards against accidentally running a regressor on a binary
    classification target or vice versa.
-   `preprocess` (`bool`, default `True`): When `True`, applies fold-isolated
    mean imputation (`np.nanmean`), variance filtering, and `StandardScaler`.
    Set `preprocess=False` for NaN-aware gradient boosted trees (`XGBoost`,
    `LightGBM`, `CatBoost`, `HistGradientBoostingRegressor`) that operate best
    on raw unscaled descriptors.
-   `wrap_bounded` (`bool`, default `False`): When set to `True`, wraps tabular
    regressors in `BoundedRegressor`, clipping predictions to empirical training
    bounds `[y_min - 2*std_y, y_max + 2*std_y]` (and further clipping to
    `P_SCALE_BOUNDS = (0.0, 14.0)` when `is_p_scale=True`; inference-time
    clipping in `predict_potency.py` uses `[0.0, 15.0]`). Defaults to `False`
    (and is automatically bypassed whenever an estimator natively emits
    predictive uncertainty via `return_std=True` or `predict_with_std`) so
    native methods and standard deviations remain intact.
-   `param_grid` (`dict[str, Sequence[Any]] | None`, default `None`):
    Hyperparameter search grid tuned via inner cross-validation during nested CV
    (`--split-method nested`) and `full_model` fitting, or via single-fit
    validation selection (`_select_tabular_params_on_val` /
    `_select_smiles_params_on_val`) when a held-out `val` split is present
    (`retrain_on_all_data()` then reuses those selected `best_params` directly).
-   `n_jobs_safe` (`bool | None`, default `None`): Defaults to `True` for
    tabular estimators and `False` for `input_mode="smiles"`. Set `False` for
    GPU/PyTorch/OMP models that must not be executed concurrently across outer
    CV threads.

--------------------------------------------------------------------------------

## 3. Reference Wrapper Templates

### Template A: Third-Party Gradient Boosting (`XGBoost` / `LightGBM` / `CatBoost`)

```python
from custom_model_api import CustomModelSpec
from xgboost import XGBRegressor

CUSTOM_MODELS = [
    CustomModelSpec(
        name="XGBoost",
        builder=lambda: XGBRegressor(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_lambda=1.0,
            random_state=42,
            n_jobs=1,
            verbosity=0,
        ),
        input_mode="tabular",
        task_type="regression",
        preprocess=False,
        param_grid={
            "max_depth": [3, 5],
            "learning_rate": [0.03, 0.1],
            "reg_lambda": [1.0, 5.0],
        },
    ),
]
```

### Template B: Predictive Uncertainty (`GaussianProcessRegressor` & `EnsembleUncertaintyWrapper`)

Models that expose `predict(X, return_std=True)` (such as
`GaussianProcessRegressor` or `BayesianRidge`) or `predict_with_std(...)`
automatically populate:

-   `Test_Mean_Pred_Std` (or `Mean_Pred_Std` on pure-CV runs without a holdout
    test split) in `ml_benchmark_summary.csv`,
-   `Prediction_Std` in `--output-predictions`, and
-   `Predicted_<target>_Std` in `predict_potency.py` (for active-learning
    acquisition functions such as Upper Confidence Bound or Expected
    Improvement).

Any deterministic tabular or SMILES model can also be endowed with bootstrap /
multi-seed epistemic uncertainty via `EnsembleUncertaintyWrapper`:

```python
from custom_model_api import CustomModelSpec, EnsembleUncertaintyWrapper
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

CUSTOM_MODELS = [
    CustomModelSpec(
        name="GP_Matern",
        builder=lambda: GaussianProcessRegressor(
            kernel=ConstantKernel(1.0) * Matern(nu=1.5) + WhiteKernel(0.1),
            normalize_y=True,
            random_state=42,
        ),
        input_mode="tabular",
        task_type="regression",
    ),
    CustomModelSpec(
        name="Bagged_ExtraTrees_UQ",
        builder=lambda: EnsembleUncertaintyWrapper(
            builder=lambda: ExtraTreesRegressor(n_estimators=64),
            n_estimators=10,
            subsample_fraction=0.85,
            input_mode="tabular",
            task_type="regression",
            random_state=42,
        ),
        input_mode="tabular",
        task_type="regression",
    ),
]
```

### Template C: Custom Molecular Featurizer (`FeaturizerModelWrapper`)

When the user supplies a custom featurization function
`Sequence[str] -> np.ndarray` (e.g., topological torsions, Avalon/MACCS keys, 3D
pharmacophore histograms, or pretrained chemical language model embeddings)
paired with any `(X, y)` estimator:

```python
from custom_model_api import CustomModelSpec, FeaturizerModelWrapper
import numpy as np
from rdkit import Chem
from rdkit.Chem import MACCSkeys
from sklearn.svm import SVR


def maccs_featurizer(smiles_list):
  rows = []
  for smi in smiles_list:
    mol = Chem.MolFromSmiles(str(smi))
    bits = MACCSkeys.GenMACCSKeys(mol) if mol is not None else [0] * 167
    rows.append(np.asarray(bits, dtype=np.float64))
  return np.vstack(rows)


CUSTOM_MODELS = [
    CustomModelSpec(
        name="MACCS_SVR",
        builder=lambda: FeaturizerModelWrapper(
            featurizer=maccs_featurizer,
            estimator=SVR(kernel="rbf", C=3.0),
        ),
        input_mode="smiles",
        task_type="regression",
        feature_set_name="MACCS 166-Key FP",
        param_grid={"estimator__C": [1.0, 3.0, 10.0]},
    ),
]
```

### Template D: SMILES-Native / Graph / Deep Models (`BaseSmilesModel`)

Subclass `BaseSmilesModel` to wrap message-passing neural networks (Chemprop /
D-MPNN), fine-tuned SMILES transformers, or hybrid graph + physical-descriptor
architectures (`extra_cols`). Override `predict_proba` for binary classifiers or
`predict_with_std` when the model provides uncertainty:

```python
from custom_model_api import BaseSmilesModel, CustomModelSpec
import numpy as np


class CustomGraphOrFoundationModel(BaseSmilesModel):

  def __init__(self, hidden_dim: int = 128, lr: float = 1e-3):
    self.hidden_dim = hidden_dim
    self.lr = lr

  def fit(self, smiles, y, x_extra=None):
    # Train GNN / MPNN / PyTorch module on `smiles` (+ optional `x_extra` array)
    self._fitted_mean = float(np.mean(y))
    return self

  def predict(self, smiles, x_extra=None):
    return np.full(len(smiles), self._fitted_mean, dtype=np.float64)


CUSTOM_MODELS = [
    CustomModelSpec(
        name="Custom_MPNN",
        builder=lambda: CustomGraphOrFoundationModel(hidden_dim=128, lr=1e-3),
        input_mode="smiles",
        task_type="regression",
        feature_set_name="Molecular Graph + 2D",
        extra_cols=("MW", "cLogP", "TPSA"),
        preprocess=True,
        n_jobs_safe=False,
        param_grid={"hidden_dim": [64, 128]},
    ),
]
```

--------------------------------------------------------------------------------

## 4. Binary Classification (`--task classification` / `--task auto`)

`congeneric_series_ml.py` and `predict_potency.py` natively support binary
activity/ADMET classification (e.g., `Active`/`Inactive`, `True`/`False`,
`1`/`0`, hERG blocker flags, Ames mutagenicity, BBB penetration):

-   **Task Inference & Explicit Override**: `--task auto` (default) infers
    `"classification"` when a column contains boolean/string binary labels
    (`active`/`inactive`, `pos`/`neg`, `yes`/`no`, `true`/`false`) or integer
    `{0, 1}` values, while keeping continuous numeric potency columns on
    `"regression"`. Pass `--task classification` or `--task regression` to force
    the mode explicitly.
-   **Built-In Regularized Classification Zoo**: `LogisticRegressionCV`,
    `ElasticNet Logistic`, `SVC (RBF)`, `Random Forest`, `Gradient Boosting`
    (`small`/`medium`), `HistGradientBoosting` (`medium`/`large`), optional
    `GP (Matern)` (`GaussianProcessClassifier` via `--include-gp`), and optional
    `TabFM` (`TabFMClassifier`). `LogisticRegressionCV`, `ElasticNet Logistic`,
    `SVC (RBF)`, `Random Forest`, and `HistGradientBoosting` set
    `class_weight="balanced"`, and inner validation adapts by regime (stratified
    K-fold, `StratifiedGroupKFold` for `scaffold_kfold`, or single-fit `val` in
    `large`).
-   **Metrics & Tukey HSD Tiering**:
    -   Reports `ROC_AUC`, `PR_AUC` (average precision), `MCC` (Matthews
        correlation coefficient), `Balanced_Acc`, and `Brier` score across CV
        and held-out test splits.
    -   Block-centered paired Tukey HSD (`tukey_hsd_model_tiers`) compares
        per-compound absolute probability errors $|y_i - \hat{p}_i|$ across
        models to assign `Tier A`, `Tier B`, etc.
    -   `--plot-parity <out.png>` renders a two-panel **ROC + Precision-Recall**
        diagnostic figure instead of a regression scatter plot.
-   **Prospective Classification Scoring (`predict_potency.py`)**:
    -   Preserves the dataset's original negative/positive class labels
        (`class_labels`, e.g., `["inactive", "active"]`) in
        `Predicted_<target>`, emits positive-class probabilities in
        `Predicted_Prob_<target>` (calibrated via `CalibratedClassifierCV` for
        `AdaptiveSVCClassifier`, and raw `predict_proba` or
        `expit(decision_function)` for other classifiers), never applies p-scale
        $[0, 15]$ clamping, and computes identical Morgan Tanimoto Applicability
        Domain tiers.

--------------------------------------------------------------------------------

## 5. Programmatic Python Library Usage

When orchestrating custom sweeps or active-learning loops from a Python script,
import the benchmarking, tiering, persistence, and scoring primitives directly:

```python
from congeneric_series_ml import (
    build_feature_sets,
    compute_molecular_features,
    run_congeneric_benchmark,
    save_model_bundles,
    tukey_hsd_model_tiers,
)
from custom_model_api import CustomModelSpec, load_model_bundle
from predict_potency import score_candidate_dataframe
```
