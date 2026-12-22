---
name: aef-embedding-projector
description: >-
  Projects 64-dimensional AlphaEarth Foundations satellite embeddings into 2D
  and 3D spaces for visualization and separability analysis. Use when analyzing
  tabular embeddings extracted from aef-vector-sampler or evaluating class or
  target separability via linear probes and PCA/UMAP/t-SNE. Don't use for
  extracting embeddings from Earth Engine or rendering spatial false-color RGB
  web maps.
metadata:
  publisher: google
---

# AEF Embedding Projector

Projects 64-dimensional AlphaEarth Foundations (AEF) satellite embeddings
(`A00`–`A63`) into 2D and 3D spaces and computes separability diagnostics.

## Prerequisites

1.  **`uv`**: Read the `uv` skill and follow its Setup instructions to ensure
    `uv` is installed and on PATH.
2.  **`aef-vector-sampler` Input Table**: Ingests `.csv` or `.parquet` tables
    containing `A00`–`A63` columns extracted via `aef-vector-sampler`. If the
    user provides raw spatial vector files (`.geojson`, `.shp`, `.gpkg`, `.kml`)
    or coordinate tables without `A00`–`A63`, run `aef-vector-sampler` first and
    pass the resulting CSV into `aef-embedding-projector`.

## Core Rules & Automated Behaviors

1.  **Use the Helper Script (`scripts/aef_embedding_projector.py`)**: Invoke the
    bundled CLI directly rather than writing custom `scikit-learn`, `umap`, or
    `matplotlib` code:
    -   **Target Column (`--color_by`, `--target_type`)**: Pass
        `--color_by <col>` to color points and evaluate separability on a
        specific column (e.g. `landcover`, `NDVI`, or an epoch column such as
        `aef_time_start` or `obs_year` on multi-year tables); if omitted, the
        script defaults to the first non-system user attribute column. When the
        target column uses integers (e.g. multi-class integer landcover codes
        vs. integer physical measurements like elevation), pass
        `--target_type categorical` or `--target_type continuous` explicitly.
2.  **Projection Methods**:
    -   **PCA (`--method pca`, default)**: Projects all rows via mean-centered
        SVD and reports per-axis and cumulative Explained Variance Ratios
        (`EVR`).
    -   **Manifold Projections (`umap`, `tsne`, `all`)**: Preserve non-linear
        neighborhood topology (randomly subsampling tables larger than
        `--max_samples 25000` rows before fitting and projecting, while
        preserving whole `Geometry_ID` groups on multi-epoch tables). Use
        `--method all` to compute PCA, UMAP, and t-SNE in a single pass.
3.  **Separability Diagnostics**: Automatically runs an intrinsic **64D Linear
    Probe** (5-fold cross-validated balanced logistic regression for categorical
    classes, compared against random and majority-class baselines) or **64D
    Ridge Regression Probe** (for continuous targets) on the full valid cohort
    prior to any `--max_samples` 2D/3D manifold subsampling, plus held-out test
    metrics when `--split_column` is provided. Integer code columns paired
    1-to-1 with a `<col>_name` companion column are automatically evaluated as
    categorical classes. Multi-epoch tables with repeating `Geometry_ID`s
    automatically use group-aware cross-validation (`GroupKFold` /
    `StratifiedGroupKFold`) and warn if `--split_column` shares groups between
    train and test. Rows with missing target values are retained in the
    projection and excluded from probe evaluation.
4.  **Interpreting Diagnostics**:
    -   **Strong 64D Probe + High 3D PCA Cumulative `EVR`**: Classes or
        continuous gradients separate cleanly along the dominant linear axes and
        remain visually distinct in 3D PCA.
    -   **Strong 64D Probe, but Low 3D PCA Cumulative `EVR`**: Target separation
        spans more than 3 orthogonal embedding axes—use `--method umap` or
        `--method all` to unfold non-linear neighborhood structure in 2D/3D
        while retaining all 64 dimensions (`A00`–`A63`) for downstream modeling.
    -   **Moderate 64D Linear Probe or Multi-Modal Classes**: Because the probe
        fits a single linear hyperplane per class, broad multi-modal classes
        (e.g., `"non-crop"` spanning water, desert, and forest) may score higher
        with non-linear ensembles (`rf` or `gtb`) in `aef-supervised-inference`.
5.  **Visualization Palettes (`--palette`, `--vis_min`, `--vis_max`)**: Consult
    [references/palettes.md](references/palettes.md) before running the script
    and pass a comma-separated hex `--palette` ordered to match the sorted
    distinct values of `--color_by` for all thematic land-cover classes (e.g.,
    water, forest, agriculture, urban, sand, rock, soil) and continuous
    biophysical variables (with optional `--vis_min` and `--vis_max` bounds;
    each defaults independently to the 2nd or 98th target percentile). When
    `--color_by` is a `<col>_name` column paired 1-to-1 with a
    `<col>`/`<col>_code` companion column, order `--palette` by the sorted
    companion code (numeric-first, then string) rather than alphabetical name
    order. Omit `--palette` only for arbitrary or high-cardinality
    non-land-cover categories (such as taxonomic species or genera), which use a
    deterministic qualitative palette.

## CLI Reference

```bash
uv run scripts/aef_embedding_projector.py \
    --input <csv_or_parquet> \
    [--method {pca,umap,tsne,all}] \
    [--dims {2,3}] \
    [--color_by <col>] \
    [--target_type {auto,categorical,continuous}] \
    [--palette <hex_csv>] \
    [--vis_min <float>] \
    [--vis_max <float>] \
    [--split_column <col>] \
    [--no-diagnostics] \
    [--max_samples <int>] \
    [--random_state <int>] \
    [--title <str>] \
    --output <dest.json>
```

-   `--input` (`-i`): Input `.csv` or `.parquet` path containing `A00`–`A63`.
-   `--method` (`-m`): `pca` (default), `umap`, `tsne`, or `all`.
-   `--dims` (`-d`): Output dimensions (`3` default, or `2`).
-   `--color_by` (`-c`): Target/metadata column for coloring and diagnostics
    (auto-detected if omitted; case-insensitive).
-   `--target_type`: Target evaluation mode (`auto` default, `categorical`, or
    `continuous`).
-   `--palette`: Comma-separated 6-digit hex colors (`#RRGGBB`) for
    `--color_by`; see [references/palettes.md](references/palettes.md).
-   `--vis_min`: Minimum display bound for continuous `--color_by` targets
    (defaults to 2nd percentile).
-   `--vis_max`: Maximum display bound for continuous `--color_by` targets
    (defaults to 98th percentile).
-   `--split_column`: Train/test split column (auto-detects `split`).
-   `--no-diagnostics`: Skip 64D linear/Ridge probe separability diagnostics.
-   `--max_samples`: Maximum samples for manifold projection (`25000` default).
-   `--random_state`: Random seed for reproducibility (`42` default).
-   `--title`: Custom plot title for the projection manifest.
-   `--output` (`-o`): Explicit destination `.json` path in the user's workspace
    for the projection manifest. Never write output files inside the skill
    directory to avoid polluting the version-controlled skill package with user
    artifacts.

## Recommended Agent Workflows

Always pass an explicit `--output <dest.json>` path in the user's workspace to
write the JSON projection manifest for the visualization sidecar. In your final
response, report the output path, sample count, PCA Explained Variance Ratios,
and separability metrics (vs. Random and Majority baselines), and recommend the
appropriate next step.

1.  **Default 3D PCA & Separability Baseline (`--color_by`)**:

    ```bash
    uv run scripts/aef_embedding_projector.py --input <input.csv> --method pca --dims 3 --color_by <target_col> --output <output_manifest.json>
    ```

2.  **Multi-Method Comparison (`--method all`)**:

    ```bash
    uv run scripts/aef_embedding_projector.py --input <input.csv> --method all --dims 3 --color_by <target_col> --output <output_manifest.json>
    ```

3.  **Held-Out Benchmark Split Evaluation (`--split_column`)**:

    ```bash
    uv run scripts/aef_embedding_projector.py --input <benchmark.csv> --color_by <target_col> --split_column <split_col> --output <output_eval.json>
    ```
