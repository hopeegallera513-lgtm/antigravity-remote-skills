---
name: aef-false-color-visualizer
description: >-
  Renders AlphaEarth Foundations satellite embeddings as interactive false-color
  RGB map layers and Earth Engine layer manifests (.json) for the visualization
  sidecar. Use when the user wants to visually explore or map embeddings over an
  area of interest (AOI) or coordinates, track change over time (such as
  deforestation or vegetation shifts), or generate a layer manifest (.json).
  Don't use for extracting tabular embedding values to CSV, plotting 3D scatter
  manifolds or training probes, or searching for similar locations.
metadata:
  publisher: google
---

# AEF False Color RGB Visualizer

Renders 3-channel false-color visualizations and Earth Engine layer manifests
for the map visualization sidecar from AlphaEarth Foundations (AEF)
64-dimensional latent embeddings (`A00`–`A63`).

## Prerequisites

1.  **`uv`**: Read the `uv` skill and follow its Setup instructions to ensure
    `uv` is installed and on PATH.
2.  **`ee-install-and-authenticate`**: Read the `ee-install-and-authenticate`
    skill and follow its instructions to ensure Earth Engine is authenticated
    and initialized.

## Core Rules & Automated Behaviors

1.  **Use the Helper Script (`scripts/aef_false_color_visualizer.py`)**: Run
    `uv run scripts/aef_false_color_visualizer.py` directly rather than writing
    custom Earth Engine scripts, downloading local rasters, or querying other
    collections. Because the 64 embedding dimensions (`A00`–`A63`) are
    unsupervised latent axes, visual exploration and change over time are
    inspected through streamed RGB map layers rather than pixel-summary scripts.
2.  **Temporal Cadence & Epoch Discovery (`--dates` & `--collection`)**:
    -   **Default Annual Catalog (`GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`)**:
        Provides **full-year annual summaries only (`YYYY`)**, starting in
        `2017` with the latest published year discovered dynamically from the
        catalog. If the user requests a sub-annual date (such as a month or day)
        against the annual catalog or a year outside the catalog's available
        range, **do not silently snap or substitute another date** — explain the
        available annual range reported by the catalog and ask which year they
        would like to map.
    -   **Custom Collections (`--collection <id>`)**: Cadence and date bounds
        are **discovered automatically** from `system:time_start` and
        `system:time_end` (`YYYY` for annual or `YYYY-MM-DD..YYYY-MM-DD` for
        sub-annual windows). Passing a year (`2024`), date range
        (`2024-03-01..2024-09-01`), or single date (`2024-07-04`) returns all
        overlapping epochs; `--dates all` defaults to the latest 12 contiguous
        epochs (`--max_epochs` caps `--dates all` only, not explicit ranges; if
        more exist, tell the user the full span and offer an earlier window or
        all epochs, passing `--max_epochs 0` if requested without mentioning CLI
        flags).
3.  **Automatic Dequantization (`--dequantize`)**: Signed 8-bit quantized custom
    collections (`[-128, 127]`) are auto-detected and dequantized to float via
    `--dequantize {auto,true,false}` (default: `auto`).
4.  **Zero-Centered Symmetric Scaling (`--min_val`, `--max_val`, `--gamma`)**:
    Terrestrial latent values typically span `[-0.35, +0.35]` (default
    `--min_val -0.35`, `--max_val 0.35`, `--gamma 1.1`, with `0.0` as neutral
    mid-gray). Never use optical `[0, 1]` or `[0, 3000]` stretches, which clip
    negative values to black.
5.  **Continuous Extent & Boundary Clipping (`--clip`)**: `--center_point` and
    `--aoi` frame the initial viewport, while tiles stream continuously for the
    full extent of the dataset. Use `--clip` only when strict boundary masking
    to `--aoi` is requested.
6.  **Terrestrial & Coastal Coverage**: AEF covers land surfaces and shallow
    coastal zones; open ocean is outside catalog coverage (masked as transparent
    NoData), so inform the user if their requested coordinates fall in open
    water.

## CLI Reference

```bash
uv run scripts/aef_false_color_visualizer.py \
    [--center_point="lon,lat" | --aoi <geom>] \
    [--buffer_km <float>] \
    [--zoom <int>] \
    [--dates <spec>] \
    [--mode {custom,temporal}] \
    [--bands <bands>] \
    [--temporal_band <band>] \
    [--min_val <float>] \
    [--max_val <float>] \
    [--gamma <float>] \
    [--collection <id>] \
    [--dequantize {auto,true,false}] \
    [--max_epochs <int>] \
    [--clip] \
    [--project <id>] \
    --output <dest.json>
```

## Recommended Agent Workflows

Specify the target location via `--center_point="<lon>,<lat>"` (longitude first;
resolve place names like *"Kansas farmland"* to coordinates first) or
`--aoi="<min_lon>,<min_lat>,<max_lon>,<max_lat>"` (or a `.geojson`/`.json` file
path or Earth Engine `FeatureCollection` asset ID). `--center_point` defaults to
a 5 km buffer radius (adjustable via `--buffer_km`); for broad regions, pair
`--center_point` with `--zoom 8`–`10` (avoiding slow continent-scale overview
mosaicking), and reserve `--aoi` (auto-fits bounds when `--zoom` is omitted) for
explicit bounds, file/asset inputs, or `--clip`. Always use `=` syntax for
negative coordinates. `--dates` accepts `latest` (default when omitted in
`custom` mode), `all` (default when omitted or set to `latest` in `temporal`
mode, subsampled to `[first, middle, last]`), a single token (`2025`,
`2024-07-04`), a comma-separated list (`2019,2024`), or a `..` range
(`2020..2024`, `2024-03-01..2024-09-01`). Pass `--project <id>` only if
overriding the authenticated Earth Engine Cloud project. `--output <dest.json>`
writes the JSON layer manifest in the user's workspace for the map visualization
sidecar. In your final response, report the output path, resolved catalog
epoch(s) (`metadata.year` / `layers[].label`), RGB band or temporal epoch
assignment, and color interpretation.

1.  **Explore a Location (Default Overview — `--center_point`)**: Generates a
    3-band false-color layer manifest (`A02,A01,A00`, `latest` available epoch)
    where areas with similar land cover, terrain, and seasonal patterns share
    the same colors.

    ```bash
    uv run scripts/aef_false_color_visualizer.py --center_point="-64.0025,-10.0025" --output overview_manifest.json
    ```

2.  **Highlight Specific Patterns or Clip to a Boundary (`--aoi`, `--bands`,
    `--clip`)**: Maps any three embedding dimensions (`A00`–`A63`) to Red,
    Green, and Blue over a polygon/bounding box, adding `--clip` only when
    strict boundary masking is requested.

    ```bash
    uv run scripts/aef_false_color_visualizer.py --aoi region.geojson --clip --bands A00,A05,A23 --dates 2025 --output clipped_manifest.json
    ```

3.  **Compare Dates with Switchable Layers (`--dates` List or Range)**:
    Generates multi-epoch map layers in the manifest (`layers`) for discrete
    dates (`2023,2025`), a contiguous range (`2020..2024`), or `all` available
    epochs, preserving 3-band color in each layer.

    ```bash
    uv run scripts/aef_false_color_visualizer.py --center_point="-115.14,36.17" --dates 2020..2024 --output multi_year_manifest.json
    ```

4.  **Map Sub-Annual or Custom Collections (`--collection`, `--dequantize`)**:
    Automatically discovers overlapping image epochs (`YYYY-MM-DD..YYYY-MM-DD`)
    from `system:time_start` and `system:time_end` in a custom `ImageCollection`
    and dequantizes `int8` assets (`--dequantize auto`).

    ```bash
    uv run scripts/aef_false_color_visualizer.py --center_point="-98.58,39.83" --collection projects/my-proj/assets/monthly_aef --dequantize auto --dates 2025 --output monthly_manifest.json
    ```

5.  **Highlight Change in a Single Composite (`--mode temporal`,
    `--temporal_band`)**: Stacks a single embedding dimension (`--temporal_band
    <band>`, default `A05`) across 3 observation epochs (`--dates
    <t1>,<t2>,<t3>` such as `2021,2023,2025`, or omitting `--dates` / passing
    `latest` / `all` / a >3-epoch range, which subsamples across the full span
    to `[first, middle, last]`) into one RGB image (Epoch 1 → Red, Epoch 2 →
    Green, Epoch 3 → Blue) where unchanged areas appear neutral gray and
    landscape changes stand out in bright color.

    ```bash
    uv run scripts/aef_false_color_visualizer.py --center_point="-64.0025,-10.0025" --mode temporal --temporal_band A05 --dates 2021,2023,2025 --output change_manifest.json
    ```
