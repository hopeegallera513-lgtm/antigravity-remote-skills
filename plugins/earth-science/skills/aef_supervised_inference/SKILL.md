---
name: aef-supervised-inference
description: >-
  Use when the user wants to train a supervised classifier or regressor (Random
  Forest, Gradient Tree Boost, kNN, or centroid) on labeled AlphaEarth
  Foundations (AEF) satellite embeddings in Earth Engine, evaluate validation
  accuracy, and map continuous or categorical predictions and confidence (e.g.
  land cover, crop type, species, biomass, tree cover, or evapotranspiration).
  Don't use for unsupervised false-color RGB maps or 2D/3D embedding scatter
  plots.
metadata:
  publisher: google
---

# AEF Supervised Inference

Trains server-side Earth Engine classifiers and regressors (`ee.Classifier`) on
64-dimensional AlphaEarth Foundations (AEF) embeddings (`A00`–`A63`), computes
server-side validation metrics, and renders interactive prediction, confidence,
and ground-truth sample map layers for a single target epoch.

## Prerequisites

1.  **`uv`**: Read the `uv` skill and follow its Setup instructions to ensure
    `uv` is installed and on PATH.
2.  **`ee-install-and-authenticate`**: Read the `ee-install-and-authenticate`
    skill and follow its instructions to ensure Earth Engine is authenticated
    and initialized.
3.  **Pre-Sampled Embeddings (`A00`–`A63`)**: Ingests local `.csv` tables
    produced by `aef-vector-sampler` containing `A00`–`A63`, sampler geometry
    (`latitude`/`longitude`, plus `.geo` for polygons), and a ground-truth
    target column. If given raw spatial files (`.geojson`, `.shp`, `.zip`) or
    coordinate CSVs without `A00`–`A63`, read and follow the
    `aef-vector-sampler` skill first to extract the 64D embeddings to a local
    `.csv` and pass it to `--input`.

## Core Rules & Automated Behaviors

1.  **Use the Helper Script, Confirm Custom Asset Writes & Report Asset
    Provenance**: Run `scripts/aef_supervised_inference.py` on the full
    `--input` CSV to filter unlabeled rows and singleton (fewer than 2 samples)
    classes, dequantize `int8` collections, and export the training table to an
    Earth Engine Table Asset. Matching assets are reused automatically across
    epochs, models, and splits (`--skip_upload` is read-only; `--force_upload`
    re-exports). Ask the user for confirmation before passing a custom
    `--asset_id` without `--skip_upload` (which writes to that path), and ask
    for confirmation before executing
    `metadata.ee_training_asset.cleanup_command` (`earthengine rm <id>` or
    `earthengine rm -r <folder>`).
2.  **Target, Task & Validation Split Selection**:
    -   **Target & Task (`--target_column`, `--task`)**: Inspect the CSV header
        and first few rows (`head -n 5`) to pass `--target_column <col>` and
        `--task classification` (default) or `--task regression`. When multiple
        distinct candidate target columns exist (such as continuous `et_mm` vs.
        discrete `et_decile`), ask the user which target and task they want to
        model.
    -   **Validation Split (`--split_column` vs. `--test_fraction`)**: Pass
        exactly one of `--split_column` or `--test_fraction`. Pass
        `--split_column <col>` when the CSV has a `"train"`/`"test"` column (if
        other tokens appear, the CLI halts and lists them so you can confirm how
        to map or filter them). When the CSV has no split column and the user
        did not specify one, do not pick a split fraction or train without user
        confirmation. Explain the missing split column and ask whether to hold
        out a stratified validation split (e.g., 80/20 via
        `--test_fraction 0.2`) or train on 100% of samples (`--test_fraction 0`,
        in-sample metrics).
3.  **Model Selection (`--model`)**: Inspect the distinct values and sample
    counts of `--target_column` when choosing `--model` and inform the user of
    your choice:
    -   `rf` (default) / `gtb`: Use for standard classification (at least 10
        training samples per class), continuous regression, or when probability
        confidence layers are needed.
    -   `centroid` / `knn`: Use for few-shot classification (fewer than 10
        training samples in the smallest class) to prevent tree overfitting
        (classification-only; no confidence layers).
4.  **Multi-Epoch Training & Single-Epoch Target Inference (`--start_date`,
    `--end_date`, `--collection`)**:
    -   Training supports multi-year and sub-annual ground-truth samples
        (extracted per record via `aef-vector-sampler --date_property`), whereas
        each map inference run targets a **single collection epoch** matched by
        interval overlap against `(system:time_start, system:time_end)`. For a
        calendar year `YYYY` on `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`, pass
        `--start_date YYYY-01-01 --end_date <YYYY+1>-01-01`; sub-annual or
        monthly `--collection` assets use their corresponding ISO dates
        (`--end_date` defaults to `start_date + 1 day` when omitted).
    -   If `--start_date` is omitted, or if the `[start_date, end_date)` window
        is outside the collection's coverage or spans multiple collection
        epochs, the CLI halts and lists the collection's available
        `start_iso..end_iso` intervals. Ask the user which single epoch they
        want to map before re-running.
5.  **Visualization Palettes (`--palette`, `--vis_min`, `--vis_max`)**: Consult
    [references/palettes.md](references/palettes.md) before running the script
    and pass a comma-separated hex `--palette` ordered to match the sorted
    distinct values of `--target_column` for all thematic land-cover maps (e.g.,
    water, forest, agriculture, urban, sand, rock, soil) and continuous
    biophysical variables (with optional `--vis_min` and `--vis_max` bounds;
    each defaults independently to the 2nd or 98th target percentile). When
    `--target_column` is a `<col>_name` column with a 1-to-1 `<col>` or
    `<col>_code` companion column, classes sort by the companion code
    (numeric-first, then string) rather than alphabetically by name, so
    targeting either column uses the same `--palette` order. Standalone numeric
    codes sort numerically, and standalone string labels sort alphabetically.
    Omit
    `--palette` only for arbitrary or high-cardinality non-land-cover categories
    (such as taxonomic species or genera), which use a deterministic qualitative
    palette.

## CLI Reference

Run `uv run scripts/aef_supervised_inference.py` with the following flags:

-   `--input` (`str`, required): Path to local `.csv` file from
    `aef-vector-sampler` containing `A00`–`A63` and `latitude`/`longitude`.
-   `--target_column` (`str`, default `None`): Ground-truth column to predict
    (if omitted, halts and lists candidate target columns).
-   `--task` (`{classification, regression}`, default `classification`):
    Supervised modeling task.
-   `--model` (`{rf, gtb, knn, centroid}`, default `rf`): Server-side
    `ee.Classifier` (`knn` and `centroid` support `classification` only; fixed
    random seed `16` for `rf`/`gtb` and `samplingRate=0.7` for `gtb`).
-   `--start_date` (`YYYY-MM-DD`, default `None`): Target inference start date
    (if omitted, halts and lists available collection epochs).
-   `--end_date` (`YYYY-MM-DD`, default `start_date + 1 day`): Exclusive target
    inference end date; `[start_date, end_date)` must overlap a single epoch.
-   `--split_column` (`str`, default `None`): Pre-defined `"train"`/`"test"`
    split column (mutually exclusive with `--test_fraction`; one is required).
-   `--test_fraction` (`float` in `[0.0, 1.0)`, default `None`): Group-aware
    stratified holdout fraction (`0` trains on 100% of samples; mutually
    exclusive with `--split_column`; fixed split seed `16`).
-   `--num_trees` (`int >= 1`, default `100`): Number of trees for `rf` and
    `gtb`.
-   `--shrinkage` (`float` in `(0.0, 1.0]`, default `0.05`): Learning rate for
    `gtb`.
-   `--loss` (`{LeastAbsoluteDeviation, LeastSquares, Huber}`, default
    `LeastAbsoluteDeviation`): Regression loss for `gtb` (`LogLikelihood` is
    used automatically for `gtb` classification).
-   `--knn_k` (`int >= 1`, default `3`): Neighbor count `k` for `knn`,
    automatically clamped to the largest odd integer `<= min_train_class_count`.
-   `--palette` (`str`, default `None`): Comma-separated 6-digit hex colors
    (`#RRGGBB`) for the prediction layer (for classification, ordered by sorted
    class value, or by companion `<col>`/`<col>_code` when targeting
    `<col>_name`; see [references/palettes.md](references/palettes.md)).
-   `--vis_min` (`float`, default 2nd target percentile): Minimum display bound
    for continuous regression (independent of `--vis_max`).
-   `--vis_max` (`float`, default 98th target percentile): Maximum display bound
    for continuous regression (independent of `--vis_min`).
-   `--collection` (`str`, default `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`):
    Earth Engine `ImageCollection` ID providing 64D `A00`–`A63` tiles.
-   `--asset_id` (`str`, default
    `projects/<project>/assets/agy_aef_supervised_inference/<stem>_<target>_<hash12>`):
    Earth Engine Table Asset destination or reuse path.
-   `--skip_upload` (`bool` flag, default `False`): Reuse an existing asset (at
    `--asset_id` or the default asset path) without running
    `Export.table.toAsset`, verifying matching ownership, row/shard count, and
    data fingerprint.
-   `--force_upload` (`bool` flag, default `False`): Force re-exporting the
    cached asset even if a matching asset already exists.
-   `--output` (`str`, required): Destination `.json` path in the user's
    workspace for the generated layer manifest.

## Recommended Agent Workflows

Write `--output <dest.json>` files to the user's workspace directory (leaving
the skill directory unmodified) to save the JSON layer manifest for map
visualization. In your final response, report the output manifest path, selected
model, target column, resolved inference epoch (`start_date..end_date`), any
stderr data or split warnings, the uploaded Earth Engine training asset
(`metadata.ee_training_asset.asset_id`) noting that it backs live map tiles with
its reuse (`metadata.ee_training_asset.reuse_hint`) and cleanup
(`metadata.ee_training_asset.cleanup_command`) commands, and the validation
metrics from `metadata.metrics` (noting `held_out_test` vs.
`resubstitution_train`).

1.  **Supervised Classification with a Pre-Defined Train/Test Split & Semantic
    Palette**:

    ```bash
    uv run scripts/aef_supervised_inference.py --input <sampled_table.csv> --target_column <target_col> --task classification --model rf --start_date 2020-01-01 --end_date 2021-01-01 --split_column <split_col> --palette "<hex1,hex2,...,hexK>" --output <output_manifest.json>
    ```

2.  **Few-Shot Supervised Classification with a Held-Out Stratified Split**:

    ```bash
    uv run scripts/aef_supervised_inference.py --input <sampled_table.csv> --target_column <target_col> --task classification --model centroid --start_date 2018-01-01 --end_date 2019-01-01 --test_fraction 0.2 --palette "<hex1,hex2,...,hexK>" --output <output_manifest.json>
    ```

3.  **Reusing a Cached Dataset Asset Across Splits, Target Epochs, or Models**:

    ```bash
    uv run scripts/aef_supervised_inference.py --input <sampled_table.csv> --target_column <target_col> --task classification --model rf --start_date 2024-01-01 --end_date 2025-01-01 --test_fraction 0 --palette "<hex1,hex2,...,hexK>" --output <output_manifest_2024_full.json>
    ```

4.  **Continuous Biophysical Regression with Display Bounds**:

    ```bash
    uv run scripts/aef_supervised_inference.py --input <sampled_table.csv> --target_column <target_col> --task regression --model gtb --start_date 2021-01-01 --end_date 2022-01-01 --test_fraction 0.2 --vis_min 0 --vis_max 120 --palette "#ffffcc,#c7e9b4,#7fcdbb,#41b6c4,#1d91c0,#225ea8,#0c2c84" --output <output_manifest.json>
    ```

5.  **Custom Sub-Annual Embedding Collection**:

    ```bash
    uv run scripts/aef_supervised_inference.py --input <sampled_table.csv> --target_column <target_col> --task classification --model rf --collection <custom_collection_id> --start_date 2025-06-01 --end_date 2025-07-01 --test_fraction 0.2 --output <output_manifest.json>
    ```
