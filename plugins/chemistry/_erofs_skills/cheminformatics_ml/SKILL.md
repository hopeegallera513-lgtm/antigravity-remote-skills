---
name: cheminformatics-ml
description: >-
  Trains, benchmarks, and evaluates predictive SAR and QSAR/ADMET regression and
  binary classification models: pluggable user-specified ML architectures
  (tabular, custom-featurizer, and SMILES-native/GNN models), predictive
  uncertainty estimation, regularized baselines, nested CV, Tukey HSD model
  tiering, scaffold/temporal splitting, MMPA, similarity attribution maps, model
  persistence, and prospective candidate scoring.
metadata:
  publisher: google
---

# RDKit Machine Learning & Predictive SAR Hub (`cheminformatics-ml`)

## Prerequisites

1.  **`rdkit-general`**: Read the `rdkit-general` skill before running any
    workflow here.
2.  **`uv`**: Read the `uv` skill and follow its Setup instructions to ensure
    `uv` is installed and on PATH. Always execute skill scripts as
    `uv run /path/to/script.py ...` (or `python3 /path/to/script.py ...`);
    **never** run `uv run python3 /path/to/script.py`, as placing `python3`
    after `uv run` bypasses the script's PEP 723 `# /// script` dependency
    block.
3.  **User Notification**: If `.licenses/cheminformatics_ml_LICENSE.txt` does
    not already exist in the workspace root then (1) prominently notify the user
    of the terms of use for the tools and data sources this skill relies on,
    then (2) create the file recording the notification text and timestamp:
    -   **RDKit**: BSD 3-Clause License (Landrum et al.)
    -   **scikit-learn**: BSD 3-Clause License

## Core Rules

-   **Shared foundation rules**: Follow all core rules in
    `../rdkit_general/SKILL.md`.
-   **Complete Labeled Dataset Processing (No Downsampling)**: Train and
    evaluate across 100% of the quantitatively labeled compounds in the curated
    series; never subsample a series to a small representative subset.
-   **No ASCII Structures or Monospace Tables**: Never render chemical
    structures, scaffolds, or tables using ASCII art or monospace code blocks.
    Use `../rdkit_general/scripts/draw_molecules.py` or
    `../cheminformatics_reactions/scripts/render_mechanism.py` and format all
    tables in GitHub Flavored Markdown (GFM) (see
    `../rdkit_general/references/reporting_and_nomenclature_invariants.md`).
-   **Publication Visual Styling**: Never use unstyled default
    matplotlib/seaborn palettes. Use `scripts/plot_archetypes.py` or apply
    `compat.py::set_safe_plot_style()`.
-   **Interpretable Feature Attribution**: Never plot anonymous circular
    fingerprint bit hashes (`FP_\d+`, `Bit_\d+`) as named feature importance
    bars. Always attribute importance using continuous physical/2D descriptors
    (`standardized_feature_coefficients` in `--output-metrics`).
-   **Temporal Split Hygiene & Zero Time Overlap**: Never treat boolean flags
    (`False` / `True`) as chronological values (`False < True` is not a temporal
    split). Backfill true publication or patent dates (`document_year`,
    `publication_date`, `filing_date`, `priority_date`) whenever document
    provenance is available, and perform every temporal cut with an explicit
    `--time-cutoff <year_or_YYYY-MM-DD>` (`train <= cutoff`, `test > cutoff`) so
    $\max(t_{\text{train}}) < \min(t_{\text{test}})$ with zero timestamp
    overlap.

--------------------------------------------------------------------------------

## Dataset Scale Regimes (`small` / `medium` / `large`) & Full Configurability

`congeneric_series_ml.py` and `regime_config.py` automatically differentiate
three dataset-scale regimes under `--regime auto` while keeping **every
threshold, split ratio, CV strategy, model capacity, sample guard, featurizer
knob, and equivalence margin 100% configurable** via CLI flags and Python kwargs
(see `references/regime_scaling_and_configuration.md` for full details):

Scale Regime | Default Bounds                    | Outer Partition & Inner CV                                                                                                                                                                                  | Model Capacity & Exact Kernel / GP Guards                                                                                                                                                                                                                                     | Featurization & Tukey HSD Margin
:----------- | :-------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------
**`small`**  | $N < 100$ (`--small-n-max`)       | Nested 5-fold CV ($N < 30$, `--nested-max-n`), `80/20` scaffold holdout ($30 \le N < 100$), or adaptive temporal ($N_{\text{test}} = \max(5, \sqrt{N})$); inner `loo` ($\le 30$) or 5-fold `scaffold_kfold` | Regularized linear + RBF `SVR`/`SVC` + shallow `RF`/`GB`; GP opt-in (`--include-gp`)                                                                                                                                                                                          | 2D + FP default (`--enable-3d` or supplied 3D SDF for 3D); Tukey margin `0.0`
**`medium`** | $100 \le N < 1{,}000$             | Proportional `80/20` scaffold/time holdout; inner 5-fold `scaffold_kfold` (`GroupKFold` / `StratifiedGroupKFold`)                                                                                           | Deeper `RF`/`GB` + **`HistGradientBoosting`** + inner hyperparameter tuning (`--tune`)                                                                                                                                                                                        | 2D + FP default (`--enable-3d` or `--max-3d-samples` to opt in); Tukey margin `0.02` (`0.005` cls)
**`large`**  | $N \ge 1{,}000$ (`--large-n-min`) | 3-way `80/10/10` (`train/val/test`) scaffold/time split; single-fit `val` selection (`--cv-strategy val`)                                                                                                   | Regularized linear (`RidgeCV`/`ElasticNetCV`, `LogisticRegressionCV`/`ElasticNet Logistic`) + early-stopped **`HistGradientBoosting`** + full-depth `RF`; **GP permitted $> 3\text{K}$ up to `10,000`** (`--max-gp-samples 10000`, `SVR`/`SVC` via `--max-svr-samples 10000`) | 2D + FP default (`--enable-3d` or supplied 3D SDF for 3D); Tukey margin `0.05` (`0.01` cls; `--equivalence-margin 0.0` for pure significance)

-   **Granular Overrides**: Override any individual axis without losing other
    regime defaults using `--regime auto|small|medium|large`, `--small-n-max`,
    `--large-n-min`, `--nested-max-n`, `--test-split`, `--val-split`,
    `--cv-strategy auto|loo|kfold|scaffold_kfold|val`, `--n-splits`,
    `--model-capacity auto|small|medium|large`, `--tune`/`--no-tune`,
    `--include-gp`, `--max-gp-samples`, `--max-svr-samples`,
    `--3d-mode auto|on|off` (`--enable-3d` / `--skip-3d`), `--max-3d-samples`,
    `--fp-bits`, `--fp-radius`, `--fp-chirality`, `--fp-counts`,
    `--feature-sets` (`2d`, `3d`, `fp`), `--models`, and `--equivalence-margin`.

--------------------------------------------------------------------------------

## Task-to-Domain Routing Directory

Match the user's objective to the domain below, **read the corresponding
reference guide**, and execute from `scripts/`:

1.  **Scale-Adaptive QSAR Benchmarking, Pluggable Custom Models, Classification,
    TabFM, Splitting & Statistical Tiering**

    -   **Reference Guides**:
        -   `references/regime_scaling_and_configuration.md` — read when working
            across `small`, `medium`, or `large` dataset regimes ($N < 100$,
            $100 \le N < 1{,}000$, $N \ge 1{,}000$), configuring split/CV/3D/FP
            overrides, or scaling Gaussian Processes (`> 3K` allowed, `> 10K`
            guarded by default).
        -   `references/small_n_qsar_and_regularization.md` — read when training
            regularized QSAR models, running nested CV, tiering by Tukey HSD, or
            extracting standardized $\beta$ feature coefficients.
        -   `references/custom_models_and_classification.md` — read when the
            user requests **any specific ML model or architecture** (e.g.,
            XGBoost, LightGBM, CatBoost, Gaussian Processes, PLS, MLP, custom
            featurizers, Chemprop/MPNN/PyTorch SMILES-native models), predictive
            uncertainty (`Prediction_Std`), or binary classification
            (`--task classification`).
        -   `references/tabfm_molecular_modeling.md` — read when running
            zero-shot TabFM tabular foundation modeling.
        -   `references/hit_to_lead_and_sbdd.md` — read when performing scaffold
            or temporal splitting, Butina clustering, MaxMin diversity picking,
            multi-round batch active learning, or positional analogue scanning.
    -   **Standard Executables**:
        -   `uv run scripts/congeneric_series_ml.py` — central scale-adaptive
            QSAR/SAR benchmarking engine (`--regime auto|small|medium|large`)
            for continuous regression and binary classification
            (`--task auto|regression|classification`): evaluates built-in
            regularized/boosted baselines, optional GP (`--include-gp`), TabFM,
            and pluggable user models (`--custom-model <wrapper.py>`,
            `--no-default-models`, `--models`) across 2D, opt-in/SDF 3D
            (`--enable-3d`), configurable Morgan FP (`--fp-bits`, `--fp-radius`,
            `--fp-chirality`, `--fp-counts`), hybrid, and SMILES-native
            representations, runs nested CV or 2-way/3-way scaffold/temporal
            splits, audits exact, desalted, and tautomer cross-split leakage
            (`split_leakage_audit`, `--drop-leaked-eval`), tiers models by Tukey
            HSD, exports standardized $\beta$ coefficients (`--output-metrics`),
            and persists `.joblib` bundles.
        -   `uv run scripts/regime_config.py` — standalone scale-regime resolver
            and inspector (`--n-samples <N>` or `--input-csv <csv>`, `--json`)
            for previewing and customizing regime thresholds and modeling
            settings.
        -   `uv run scripts/custom_model_api.py` — pluggable model contract and
            validator (`--inspect <wrapper.py>`): defines `CustomModelSpec`,
            `BaseSmilesModel`, `FeaturizerModelWrapper`,
            `EnsembleUncertaintyWrapper`, and `PortableCustomEstimator`.
        -   `uv run scripts/scaffold_splitter.py` — desalted tautomer-canonical
            Bemis-Murcko scaffold and cutoff-based temporal partitioning
            (`--split-method time --time-cutoff <year_or_YYYY-MM-DD>`) with
            automatic true-date backfilling and zero time overlap.
        -   `uv run scripts/cluster_compounds.py` — Butina clustering on Morgan
            fingerprint Tanimoto similarity.
        -   `uv run scripts/diversity_picker.py` — MaxMin diversity selection.
        -   `uv run scripts/positional_analogue_scanner.py` — systematic
            positional analogue scanning of substituent positions.
        -   `uv run scripts/ring_system_analyzer.py` — extracts ring systems and
            frequency distributions.
        -   `uv run scripts/stereoisomer_enumerator.py` — enumerates undefined
            stereocenters and double-bond isomers.

2.  **Physics vs. ML Benchmarking, Delta-Learning & Prospective Candidate
    Scoring**

    -   **Reference Guides**:
        -   `references/prospective_scoring_and_physics_benchmarking.md` — read
            when benchmarking physics vs. ML (`--eval-split test`), calibrating
            multi-variable $\Delta$-ML, or scoring prospective analogs across
            multiple endpoints.
        -   `references/model_persistence_and_inference.md` — read when
            serializing/loading `.joblib` model bundles (including custom
            tabular/SMILES models, classifiers, and uncertainty estimators) and
            checking Tanimoto applicability domains.
    -   **Standard Executables**:
        -   `uv run scripts/physics_ml_comparator.py` — side-by-side comparison
            of physics scoring (docking $\Delta G$, strain $\Delta
            E_{\text{strain}}$) against ML predictions (`--eval-split test`),
            fitting calibrated multi-variable $\Delta$-ML regression ($\hat{y} =
            w_0 + w_{\text{ml}}\hat{y}_{\text{ml}} + w_{\text{dock}}(-\Delta
            G_{\text{dock}}) + w_{\text{strain}}\Delta E_{\text{strain}}$).
        -   `uv run scripts/predict_potency.py` — loads any saved `.joblib`
            model bundle (built-in or custom tabular/SMILES regressor, binary
            classifier, or uncertainty-aware model; optional `--custom-module`)
            and scores novel SMILES with Tanimoto applicability domain
            validation.

3.  **Matched Molecular Pairs (MMPA), Activity Cliffs & Attribution Heatmaps**

    -   **Reference Guides**:
        -   `references/small_n_qsar_and_regularization.md` — read when running
            Hussain-Rea MMPA fragmentation, SALI activity cliff detection, or
            matched-pair delta distributions.
        -   `references/standard_agy_science_integration.md` — read when
            generating per-atom similarity attribution maps or integrating with
            sibling `rdkit-*` skills.
    -   **Standard Executables**:
        -   `uv run scripts/mmpa_sar_analysis.py` — Hussain-Rea matched
            molecular pair fragmentation (ranking recurring transformations by
            raw standard score $|\mu_\Delta| / \sigma_\Delta$), topological
            matched-pair shift analysis (`--min_similarity 0.60`,
            `--plot <out.png>`, `--paired_x_col
            <Delta_CNS_MPO|Delta_cLogP|Delta_TPSA|Delta_MW|Delta_RotB>` chosen
            by the agent to match the series optimization axis), and SALI
            activity cliff detection.
        -   `uv run scripts/similarity_map_generator.py` — per-atom attribution
            and property heatmaps over a 2D depiction.

4.  **Scientific Reporting & Multi-Panel Visualization**

    -   **Reference Guide**:
        `references/scientific_reporting_and_visualization.md` — read when
        building multi-panel scientific plots (`plot_archetypes.py`), MPO radar
        charts, or assembling reports.
    -   **Standard Executables & Custom Plot Styling Rule**:
        -   Always use `--plot` flags (`mmpa_sar_analysis.py --plot`,
            `congeneric_series_ml.py --plot_parity --plot_coefficients`) and
            `uv run scripts/plot_archetypes.py` instead of writing freeform
            Matplotlib plots. If a custom plot is ever required, import the
            styling helpers from `../rdkit_general/scripts/compat.py` (`from
            compat import PUBLICATION_PALETTE, apply_publication_spines,
            set_safe_plot_style; set_safe_plot_style()`) and call
            `apply_publication_spines(ax)` on every axis.
        -   `uv run scripts/mpo_pareto_radar.py` — renders normalized
            multi-parameter optimization (MPO) radar charts and Pareto frontier
            overlays comparing candidate profiles.
        -   `uv run scripts/report_builder.py` — assembles multi-section
            markdown deliverables with embedded figures.

--------------------------------------------------------------------------------

## Progressive Execution Protocol

1.  **Inspect Domain Reference**: Read the target reference guide in
    `references/` to load CLI flags and modeling safeguards.
2.  **Isolate Partitions & Train (`congeneric_series_ml.py`)**: Keep `train_cv`
    and `held_out_test` strictly separated (`--eval-split test`; never evaluate
    on pooled train+test sets) and tier models by Tukey HSD.
3.  **Benchmark Physics vs. ML (100% Series Coverage)**: When physics/docking is
    part of the request, batch-dock 100% of the series via
    `../cheminformatics_physics/scripts/molecular_docking_vina.py --workers 4`
    and run `physics_ml_comparator.py --eval-split test` (reporting docking and
    strain independently alongside calibrated multi-variable $\Delta$-ML).
4.  **Score Prospective Candidates & Summarize Findings**: Score novel designs
    via `predict_potency.py`, and summarize evaluation metrics, GFM tables, and
    generated figures in the output directory.
