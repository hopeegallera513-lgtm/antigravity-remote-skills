# Dataset Scale Regimes (`small` / `medium` / `large`) & Full Configurability

`cheminformatics-ml` adapts its splitting protocol, inner validation strategy,
model capacity, kernel/GP sample guards, 3D conformer embedding, fingerprint
topology, and statistical equivalence margins across three explicit
dataset-scale regimes while keeping **every threshold and behavior 100%
configurable** via CLI flags and Python keyword arguments.

--------------------------------------------------------------------------------

## 1. Side-by-Side Regime Defaults (`--regime auto`)

By default (`--regime auto`), `scripts/regime_config.py` and
`scripts/congeneric_series_ml.py` resolve the active regime per target endpoint
from the number of valid labeled compounds $N$:

Modeling Dimension                               | `small` ($N < 100$)                                                                                                                                                                     | `medium` ($100 \le N < 1{,}000$)                                                                                                                                                                            | `large` ($N \ge 1{,}000$)                                                                                                                                                                                            | Primary Override Flags
:----------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------
**Sample Thresholds**                            | $N < \text{small\_n\_max}$ (`100`)                                                                                                                                                      | $100 \le N < 1{,}000$                                                                                                                                                                                       | $N \ge \text{large\_n\_min}$ (`1000`)                                                                                                                                                                                | `--regime`, `--small-n-max`, `--large-n-min`
**Outer Partition (`--split-method auto`)**      | Temporal cut if dated ($N_{\text{test}} = \max(5, \sqrt{N})$); else **Nested 5-Fold CV** ($N < 30$) or **`80/20` Scaffold** holdout ($30 \le N < 100$)                                  | Temporal cut if dated; else proportional **`80/20` Scaffold** holdout (`train/test`)                                                                                                                        | Temporal cut if dated; else 3-way **`80/10/10` Scaffold** (`train/val/test`)                                                                                                                                         | `--split-method`, `--nested-max-n`, `--test-split`, `--val-split`
**Inner Validation (`--cv-strategy auto`)**      | **LOOCV** ($N_{\text{train}} \le 30$) or **5-fold `scaffold_kfold`** ($N_{\text{train}} > 30$)                                                                                          | **5-fold `scaffold_kfold`** (`GroupKFold` / `StratifiedGroupKFold` on Bemis-Murcko cores)                                                                                                                   | **Held-out `val` split** (`1` fit per candidate; zero $K$-fold multiplication)                                                                                                                                       | `--cv-strategy`, `--n-splits`
**Built-In Model Zoo (`--model-capacity auto`)** | `RidgeCV` / `ElasticNetCV` (or `LogisticRegressionCV` / `ElasticNet Logistic`), `SVR`/`SVC (RBF)`, shallow `Random Forest` (`max_depth=3`), shallow `Gradient Boosting` (`max_depth=2`) | `RidgeCV` / `ElasticNetCV` (or `LogisticRegressionCV` / `ElasticNet Logistic`), `SVR`/`SVC (RBF)`, deeper `Random Forest` (`max_depth=10`), `Gradient Boosting` (`max_depth=4`), **`HistGradientBoosting`** | `RidgeCV` / `ElasticNetCV` (or `LogisticRegressionCV` / `ElasticNet Logistic`), **`HistGradientBoosting` (early stopping)**, full-depth `Random Forest`, plus `SVR`/`SVC (RBF)` when $N_{\text{train}} \le 10{,}000$ | `--model-capacity`, `--models`, `--custom-model`, `--no-default-models`
**Inner Hyperparameter Tuning**                  | Active inside outer nested folds ($N < 30$); off on single outer splits unless `--tune`                                                                                                 | **Enabled by default** (`GridSearchCV` over capacity-matched grids)                                                                                                                                         | Disabled by default (`--tune` runs single-fit grid selection on `val`)                                                                                                                                               | `--tune`, `--no-tune`
**Gaussian Process (`GP`) Scaling**              | Opt-in via `--include-gp` or custom GP spec                                                                                                                                             | Opt-in via `--include-gp` or custom GP spec                                                                                                                                                                 | **Permitted $> 3\text{K}$ up to $N_{\text{train}} \le 10{,}000$**; automatically skipped $> 10{,}000$ unless overridden                                                                                              | `--include-gp`, `--max-gp-samples` (default `10000`)
**Exact RBF `SVR` / `SVC` Guard**                | Included                                                                                                                                                                                | Included                                                                                                                                                                                                    | Included up to $N_{\text{train}} \le 10{,}000$; skipped $> 10{,}000$ unless overridden                                                                                                                               | `--max-svr-samples` (default `10000`)
**3D Conformer Descriptors (`--3d-mode auto`)**  | Opt-in on 2D SMILES (`--enable-3d`); auto-enabled on full 3D SDF                                                                                                                        | Opt-in on 2D SMILES (`--enable-3d`); auto-enabled on full 3D SDF                                                                                                                                            | **Auto-skipped** unless forced on (`--enable-3d`) or full 3D SDF                                                                                                                                                     | `--3d-mode auto\|on\|off`, `--enable-3d`, `--skip-3d`, `--max-3d-samples` (`0`)
**Morgan Fingerprint Topology**                  | `2048`-bit binary ECFP4 (`r=2`, `chirality=False`)                                                                                                                                      | `2048`-bit binary ECFP4 (`r=2`, `chirality=False`)                                                                                                                                                          | `2048`-bit binary ECFP4 (`r=2`, `chirality=False`)                                                                                                                                                                   | `--fp-bits`, `--fp-radius`, `--fp-chirality`, `--fp-counts`
**Tukey HSD Equivalence Margin**                 | `0.0` (pure statistical significance at $\alpha = 0.05$)                                                                                                                                | `0.02` MAE (`0.005` mean absolute probability error `\|y_i - p_hat_i\|` for classification)                                                                                                                 | `0.05` MAE (`0.01` mean absolute probability error `\|y_i - p_hat_i\|` for classification)                                                                                                                           | `--equivalence-margin`, `--tukey-alpha`

--------------------------------------------------------------------------------

## 2. Scientific & Computational Rationale Across Scales

1.  **Preventing Holdout Collapse in Medium & Large Datasets**:
    -   In `small` congeneric series (`30 <= N < 100`), scaffold splits enforce
        a `20%` floor (`80/20` split; the `max(6, sqrt(N))` floor only exceeds
        `20%` when `--split-method scaffold` is forced for `N < 30`), while
        temporal splits use `N_test = max(5, round(sqrt(N)))`. Extrapolating
        `sqrt(N)` to `N = 2,500` would hold out only 50 molecules (2%), leaving
        98% in training and under-sampling unseen scaffolds.
    -   `medium` ($100 \le N < 1{,}000$) switches to a proportional `80/20`
        scaffold or temporal split, and `large` ($N \ge 1{,}000$) switches to a
        strict 3-way `80/10/10` (`train / val / test`) scaffold or temporal
        partition with zero Murcko core overlap across all three splits.
2.  **Scaffold-Grouped Inner CV (`scaffold_kfold`) vs. Single-Fit Validation
    (`val`)**:
    -   Random inner `KFold` on medium congeneric datasets leaks identical
        scaffolds across inner folds, rewarding over-parameterized trees during
        model selection even when the outer test split is scaffold-disjoint.
        `scaffold_kfold` uses `GroupKFold` (or `StratifiedGroupKFold` for binary
        classification) grouped by Bemis-Murcko scaffolds whenever enough
        distinct scaffolds exist.
    -   At $N \ge 1{,}000$, a dedicated $10\%$ scaffold-disjoint `val` split
        ($N_{\text{val}} \ge 100$) provides low-variance model selection and
        validation-set hyperparameter selection in **1 fit per candidate**
        rather than $5\times$ refitting.
3.  **Gaussian Process (`> 3K` Supported, `> 10K` Guarded) & Kernel Scaling**:
    -   Exact Gaussian Process Cholesky factorization
        (`GaussianProcessRegressor` / `GaussianProcessClassifier`) scales as
        $\mathcal{O}(N^3)$ compute and $\mathcal{O}(N^2)$ memory. Modern
        multi-core CPUs handle $N = 3{,}000\text{--}10{,}000$ comfortably
        (`10K x 10K` float64 kernel matrix $\approx 800\text{ MB}$), so GP
        models (both `--include-gp` and custom GP `CustomModelSpec` wrappers)
        are **permitted above 3,000 up to `--max-gp-samples 10000`** and
        automatically skipped with an explicit notice only when
        $N_{\text{train}} > 10{,}000$ (including during `maxdata` full-dataset
        retraining if $N_{\text{total}} > \text{max\_gp\_samples}$). Raise
        `--max-gp-samples` explicitly if higher limits are desired.
4.  **Practical Equivalence Margin in Tukey HSD Tiering**:
    -   With $N_{\text{val}} \ge 100\text{--}1{,}000$, paired residual tests
        gain enough statistical power to flag a $0.01\text{ log-unit}$ MAE
        difference ($\approx 2\%$ $\text{IC}_{50}$ shift, an order of magnitude
        smaller than typical $\sim 0.15\text{--}0.30\text{ pIC}_{50}$
        biochemical assay noise) as $p < 0.05$.
    -   `--equivalence-margin auto` absorbs models whose paired mean absolute
        error lies within `0.02` (`medium`) or `0.05` (`large`) of the top model
        into `Tier A`, while keeping `0.0` in `small` and allowing
        `--equivalence-margin 0.0` anywhere for strict statistical significance.
5.  **Persisted Featurizer Config & Compact Binary Applicability Domain**:
    -   Saved `.joblib` bundles record `featurizer_config` (`fp_bits`,
        `fp_radius`, `fp_chirality`, `fp_counts`, `compute_3d`) alongside
        compact `training_fp_bytes` (`ExplicitBitVect.ToBinary()`), so
        `predict_potency.py` automatically reproduces non-default fingerprint
        settings (e.g., chirality-aware count ECFP6) and evaluates Tanimoto
        applicability domains without re-parsing thousands of training SMILES on
        every inference call.

--------------------------------------------------------------------------------

## 3. Complete CLI & Python Configuration Reference

Every regime boundary and downstream decision can be overridden independently
(setting any flag overrides **only** that setting while keeping all other regime
defaults intact):

Parameter / Flag                                         | Values / Default                                                 | Description
:------------------------------------------------------- | :--------------------------------------------------------------- | :----------
`--regime`                                               | `auto` (default), `small`, `medium`, `large`                     | Force a specific scale regime regardless of $N$, or infer automatically from thresholds.
`--small-n-max`                                          | `int` (default `100`)                                            | Exclusive upper sample-count boundary for `small` ($N < \text{small\_n\_max}$).
`--large-n-min`                                          | `int` (default `1000`)                                           | Inclusive lower sample-count boundary for `large` ($N \ge \text{large\_n\_min}$).
`--nested-max-n`                                         | `int` (default `30`)                                             | Exclusive upper sample-count boundary for automatic outer nested CV in `small`.
`--split-method`                                         | `auto`, `scaffold`, `time`, `nested`, `random`, `custom`, `none` | Outer dataset partitioning method.
`--test-split`                                           | `float` in `[0.0, 1.0)` (default `None` = regime auto)           | Explicit held-out test fraction (`0.0` runs full CV with no holdout).
`--val-split`                                            | `float` in `[0.0, 1.0)` (default `0.10` in `large`, else `0.0`)  | Explicit held-out validation fraction for 3-way `train / val / test` partitioning.
`--cv-strategy`                                          | `auto`, `loo`, `kfold`, `scaffold_kfold`, `val`                  | Inner model-selection / CV protocol (`val` requires `--val-split > 0` or `'val'` in `--split-col`).
`--n-splits` (`--cv_folds` in `congeneric_series_ml.py`) | `int >= 2` (default `5` in `small`/`medium`, `3` in `large`)     | Number of inner CV folds when `cv_strategy` is `kfold` or `scaffold_kfold` (`regime_config.py` accepts `--n-splits` / `--n_splits`).
`--model-capacity`                                       | `auto`, `small`, `medium`, `large`                               | Tree depth, ensemble size, and `HistGradientBoosting` inclusion for built-in models.
`--tune` / `--no-tune`                                   | tri-state (`None` = regime auto)                                 | Force-enable or disable inner hyperparameter search for built-in nonlinear estimators.
`--include-gp`                                           | flag (default `False`)                                           | Add built-in Matérn-3/2 ($\nu = 1.5$) Gaussian Process baseline (emits `Prediction_Std` for regression).
`--max-gp-samples`                                       | `int` (default `10000`)                                          | Maximum training sample count permitted for exact GP estimators (built-in and custom).
`--max-svr-samples`                                      | `int` (default `10000`)                                          | Maximum training sample count permitted for exact RBF `SVR` / `SVC` baselines.
`--3d-mode`                                              | `auto` (default), `on`, `off`                                    | Policy for 3D ETKDGv3/MMFF94 shape descriptors (`--enable-3d` aliases `on`; `--skip-3d` aliases `off`).
`--max-3d-samples`                                       | `int` (default `0`)                                              | Maximum 2D-SMILES molecule count for automatic 3D conformer embedding when `--3d-mode auto` (`0` = opt-in via `--enable-3d` unless full 3D SDF poses are supplied).
`--fp-bits`                                              | `int` (default `2048`)                                           | Bit length for Morgan circular fingerprints (persisted in bundle `featurizer_config`).
`--fp-radius`                                            | `int` (default `2`)                                              | Bond radius for Morgan circular fingerprints (`2` = ECFP4, `3` = ECFP6).
`--fp-chirality` / `--no-fp-chirality`                   | flag (default `False`)                                           | Encode tetrahedral $(R)/(S)$ and $(E)/(Z)$ stereochemistry in Morgan fingerprints.
`--fp-counts`                                            | flag (default `False`)                                           | Use count-based Morgan fingerprints (`GetCountFingerprint`) instead of binary bits.
`--feature-sets`                                         | comma-separated str (default `None` = all enabled)               | Filter built-in/hybrid feature sets (`2D Descriptors`, `2D + 3D Shape`, `Morgan Circular FP`, or shorthands `2d`, `3d`, `fp`).
`--equivalence-margin`                                   | `auto` (default) or float $\ge 0.0$                              | Practical paired-error margin for Tukey HSD `Tier A` equivalence (`0.0` = pure statistical test).
`--tukey-alpha`                                          | `float` (default `0.05`)                                         | Family-wise error rate $\alpha$ for Tukey HSD model tiering.

--------------------------------------------------------------------------------

## 4. CLI & Python Recipes

### A. Preview Resolved Regime Settings Before Training (`regime_config.py`)

Use `scripts/regime_config.py` to inspect how any sample size $N$ or CSV file
resolves under default or custom flags:

```bash
# Inspect human-readable regime banner for N = 4,500 with GP enabled (>3K allowed, <=10K):
uv run scripts/regime_config.py --n-samples 4500 --include-gp

# Emit machine-readable JSON for custom regime boundaries and 5-fold scaffold CV:
uv run scripts/regime_config.py \
    --input-csv series.csv \
    --small-n-max 80 \
    --large-n-min 800 \
    --cv-strategy scaffold_kfold \
    --json
```

### B. Large-Scale Benchmark ($N \ge 1{,}000$) with Stereochemical Count Fingerprints

```bash
uv run scripts/congeneric_series_ml.py \
    --input-csv large_ht_screen.csv \
    --smiles-col SMILES \
    --target-col pIC50 \
    --include-gp \
    --fp-radius 3 \
    --fp-chirality \
    --fp-counts \
    --equivalence-margin 0.0 \
    --model-dir models/ht_screen \
    --output-csv ht_summary.csv \
    --output-predictions ht_preds.csv \
    --output-metrics ht_metrics.json \
    --plot-parity ht_parity.png
```

`predict_potency.py` automatically reads `featurizer_config` (`fp_radius=3`,
`fp_chirality=True`, `fp_counts=True`, `compute_3d=False`) and
`training_fp_bytes` from `models/ht_screen/pIC50_maxdata_model.joblib` with zero
extra flags required.

### C. Python API (`resolve_regime_config` & `run_congeneric_benchmark`)

```python
from regime_config import resolve_3d_featurization, resolve_regime_config

compute_3d, mode_3d = resolve_3d_featurization(4500, mode_3d="auto")
cfg = resolve_regime_config(
    4500,
    regime="auto",
    include_gp=True,
    max_gp_samples=10000,
    compute_3d=compute_3d,
    mode_3d=mode_3d,
    fp_chirality=True,
)
# cfg.regime == "large", cfg.val_ratio == 0.1, cfg.test_ratio == 0.1,
# cfg.cv_strategy == "val", cfg.include_gp is True (4,500 <= 10,000)
```
