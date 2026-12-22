# Model Persistence, Feature Attribution Visuals, and Forward Inference Guide

This reference guide documents the model serialization standards, automated
feature attribution plotting, and forward potency inference protocols for
`cheminformatics-ml`.

--------------------------------------------------------------------------------

## 1. Model Persistence & Production "Max-Data" Retraining

When benchmarking congeneric series via `congeneric_series_ml.py`:

-   **Winning Architecture Selection**: The engine evaluates built-in and
    pluggable `--custom-model` candidate architectures (tabular `(X, y)`
    estimators, custom molecular featurizers, SMILES-native/GNN models, binary
    classifiers, and uncertainty-aware regressors) across active feature sets
    using leakage-free CV or nested holdouts.
-   **Max-Data Retraining Invariant**: In discovery projects, model evaluation
    determines the optimal inductive bias and regularization strength. Once the
    winning architecture is identified, the engine fits a fresh preprocessor (if
    `preprocess=True`) and retrains that exact architecture on **100% of the
    available labeled data** (`train + val + test` combined). Both the benchmark
    and the production model come from the same architecture factory, so they
    can never diverge.
-   **Self-Contained Model Bundles (`.joblib`)**: Persistence is **opt-in**:
    pass `--model_dir <dir>` to write bundles. Without it, no model files are
    created and the benchmark leaves the working directory clean.
    -   `<target>_maxdata_model.joblib`: retrained on 100% of labeled data, for
        production prospective screening.
    -   `<target>_best_cv_model.joblib`: the winning benchmark model, fitted on
        the training split only, preserving cross-validation statistics.
-   **Bundle Architecture**:

    ```python
    bundle = {
        "model": trained_estimator,          # Fitted model (wrapped in PortableCustomEstimator for local custom classes)
        "preprocessor": fitted_preprocessor, # LeakageFreePreprocessor, or None when preprocess=False / pure SMILES
        "feature_set": best_feature_set,     # e.g. "2D Descriptors", "Morgan Circular FP", or custom SMILES set name
        "feature_cols": list_of_raw_columns, # Required tabular/extra columns ([] for pure SMILES models)
        "kept_feature_names": kept_names,    # Features surviving variance filtering
        "target": target_name,               # Endpoint name (e.g. "pIC50", "pKi", "Active")
        "model_name": algorithm_name,        # e.g. "ElasticNetCV", "XGBoost", "GP_Matern"
        "task_type": task_type,              # "regression" or "classification"
        "input_mode": input_mode,            # "tabular" or "smiles"
        "class_labels": class_labels,        # [neg_label, pos_label] for classification, else None
        "is_fingerprint": bool,
        "featurizer_config": {               # Exact featurization parameters replayed by predict_potency.py
            "fp_bits": 2048,
            "fp_radius": 2,
            "fp_chirality": False,
            "fp_counts": False,
            "compute_3d": False,
        },
        "is_p_scale": bool,                  # True only for continuous negative-log molar affinities;
                                             # always False for classification.
        "training_range": [y_min, y_max],    # Observed continuous label range, or None for classification.
        "training_stats": {
            "n_samples": n_obs,
            "cv_r2": cv_r2,                  # Populated for regression (cv_roc_auc / test_roc_auc added for classification)
            "test_r2": test_r2,
        },
        "training_smiles": list_of_training_smiles, # Retained for provenance and legacy fallback
        "training_fp_bytes": list_of_packed_bytes,  # Compact ExplicitBitVect.ToBinary() fingerprints for fast AD checks
    }
    ```
-   **Portability**: bundles are written so that `load_model_bundle` (and plain
    `joblib.load`) works in fresh processes. Built-in `__main__` classes are
    re-pointed to their importable module names, and user-supplied custom
    classes loaded from external `.py` files are wrapped in
    `PortableCustomEstimator`, which records the source `.py` path and
    automatically reloads the module during unpickling (with
    `--custom-module <moved_path.py>` on `predict_potency.py` as an explicit
    relocation override).

### CLI Execution

```bash
uv run scripts/congeneric_series_ml.py \
  --input_csv series.csv \
  --smiles_col SMILES \
  --target_col pKi \
  --model_dir models \
  --plot_feature_importance
```

--------------------------------------------------------------------------------

## 2. Visual Feature Attribution Protocol (No ASCII Tables)

-   **Mandatory High-Resolution Plots**: Feature importance / attribution must
    always be presented as an embedded visual plot
    (`![Feature Attribution](...)`), never as raw ASCII text tables inside code
    blocks.
-   **Universal Attribution Engine**: the method is chosen from what the fitted
    model actually exposes:
    -   **Linear Models (RidgeCV, ElasticNetCV)**: standardized regression
        coefficients ($\beta$), colored by directional effect (positive in
        emerald green, negative in red).
    -   **Tree Models (Random Forest, Gradient Boosting)**: mean decrease in
        impurity (MDI / Gini importance).
    -   **Kernel & Non-Linear Estimators (SVR RBF, TabFM)**: permutation feature
        importance, measuring held-out `val`/`test` (when $\ge 10$ rows exist,
        else `train`, capped at 500 rows) $R^2$ degradation for regression or
        ROC-AUC / `-brier` degradation for classification when each feature is
        shuffled.
-   **Opt-in Execution**: pass `--plot_feature_importance` with no value to
    write `feature_importance_<target>.png` in the current directory, or supply
    an explicit path. With multiple `--target_col` endpoints an explicit path is
    suffixed per target so plots do not overwrite each other. The chosen
    attribution method is printed in the axis label and plot title, and the
    markdown embed line is emitted on stdout. If no attribution can be computed
    for the winning model, a warning is printed to stderr and no plot is written
    — an empty plot is never produced.

--------------------------------------------------------------------------------

## 3. Forward Potency Scoring (`predict_potency.py`)

To score novel designed analogs, virtual screening hits, or prospective series
without refitting models:

### CLI Execution

```bash
uv run scripts/predict_potency.py \
  --model_path models/pKi_maxdata_model.joblib \
  --input_csv candidate_designs.csv \
  --smiles_col SMILES \
  --output_csv scored_candidates.csv \
  --min_tanimoto 0.40
```

### Protocol & Safeguards:

1.  **Authoritative Featurization**: Extracts features using the exact pipeline
    (`compute_molecular_features`) used during model training.
2.  **Pipeline Preprocessing**: Applies the fitted preprocessor from the bundle
    without recomputing training-fold statistics.
3.  **Physical Bounds Safeguards**: When the bundle records `is_p_scale: true`,
    clips predictions to the thermodynamic / aqueous diffusion window $[0.0,
    15.0]$ and flags sub-molecular fragments ($\le 2$ heavy atoms) as
    `OUT_OF_DOMAIN` (`In_Applicability_Domain=False`) without overwriting their
    predicted value (clamping $< 2$ heavy atoms to $\le 1.5$ occurs during
    benchmarking in `congeneric_series_ml.py`). Non-p-scale endpoints are left
    completely unconstrained, so a nanomolar or percent-inhibition endpoint is
    never silently crushed into the p-scale window.
4.  **Applicability Domain (AD) Verification**:
    -   For every query molecule, calculates maximum Tanimoto similarity
        ($S_{\max}$) against all molecules in `training_smiles` using Morgan
        circular fingerprints (radius=2, 2048 bits).
    -   If $S_{\max} < 0.40$ (or `--min_tanimoto`), flags the compound as
        out-of-domain in the output CSV and prints an explicit warning.
5.  **Label Extrapolation Flagging**: when the bundle carries `training_range`
    (regression endpoints), adds `Extrapolated_Beyond_Train` and
    `Training_Range` columns marking predictions that fall outside the observed
    label span. This is orthogonal to the AD check: a compound can be
    structurally in-domain yet predicted at a potency never observed in
    training.
6.  **Classification & Predictive Uncertainty Columns**:
    -   For binary classification bundles (`task_type == "classification"`),
        emits `Predicted_<target>` using the original training class labels
        (`class_labels`) alongside positive-class probabilities in
        `Predicted_Prob_<target>`.
    -   When the saved model supplies predictive uncertainty (`return_std=True`,
        `predict_with_std`, or `EnsembleUncertaintyWrapper`), appends
        `Predicted_<target>_Std` while keeping the standard output schema
        unchanged for deterministic models.
7.  **Output Deliverables**: Generates `scored_candidates.csv` containing
    predictions (plus optional probability or uncertainty columns), maximum
    Tanimoto similarities, applicability domain flags, and — for continuous
    endpoints with `training_range` — the extrapolation flags above.
