---
name: aef-vector-sampler
description: >-
  Extracts 64-dimensional AlphaEarth Foundations (AEF) satellite embedding
  vectors for point and polygon locations using Google Earth Engine. Use when
  sampling points, inline coordinates, or computing L2-normalized mean
  embeddings over polygons from local GIS/tabular files or inline geometries.
  Don't use for interactive false-color RGB maps, 2D/3D PCA/UMAP scatter
  manifolds or linear probes, or raw optical imagery (Sentinel-2, Landsat).
metadata:
  publisher: google
---

# AEF Vector Sampler

Extracts 64-dimensional embedding vectors (`A00`–`A63`) from AlphaEarth
Foundations (AEF) collections for local point and polygon datasets via Google
Earth Engine.

`scripts/aef_vector_sampler.py` samples local datasets of any size directly via
Earth Engine, handling native UTM point sampling, L2-normalized polygon mean
reduction, per-record or window-based temporal alignment, `int8` dequantization,
and CRS reprojection without staging temporary Earth Engine table assets.

## Prerequisites

1.  **`uv`**: Read the `uv` skill and follow its Setup instructions to ensure
    `uv` is installed and on PATH.
2.  **`ee-install-and-authenticate`**: Read the `ee-install-and-authenticate`
    skill and follow its instructions to ensure Earth Engine is authenticated
    and initialized.

## Core Rules & Automated Behaviors

1.  **Always Use the Helper Script & Ask on Ambiguity**: Always invoke
    `scripts/aef_vector_sampler.py` directly rather than writing custom Earth
    Engine sampling or pre-inspection scripts or staging temporary Earth Engine
    table assets (`earthengine upload table`). When input parameters are
    underspecified, conflicting, or out of bounds (e.g., missing dates or CSV
    column flags, `--x_column`/`--y_column` without `--crs`, conflicting CRS, or
    out-of-bounds `[0, 360]` / swapped / projected coordinates), the CLI halts
    with a diagnostic listing the observed column, coordinate, or epoch details;
    share those observed values with the user and ask for confirmation before
    re-running.
2.  **Temporal Alignment (`--start_date` / `--end_date` vs.
    `--date_property`)**:
    -   **Per-Record Alignment (`--date_property <col>`)**: When the input
        dataset contains a per-feature observation timestamp column, pass
        `--date_property <col>` (omitting `--start_date` and `--end_date`).
        Supported per-row formats are ISO-8601 dates/timestamps (`YYYY-MM-DD` or
        `YYYY-MM-DDTHH:MM:SSZ`), compact 8-digit dates (`YYYYMMDD`), 4-digit
        years (`YYYY`), and 13-digit UTC epoch milliseconds. Each feature is
        matched locally against the collection's `[system:time_start,
        system:time_end)` epoch intervals.
    -   **Explicit Date Window (`--start_date` and optional `--end_date`)**:
        Each AEF collection image covers a `[system:time_start,
        system:time_end)` interval. The default public catalog
        (`GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`) provides annual calendar-year
        epochs starting `2017-01-01`:
        -   For a calendar year `YYYY` (e.g., `2025`), pass `--start_date
            2025-01-01 --end_date 2026-01-01`.
        -   For a multi-year window (`2019` through `2021`), pass `--start_date
            2019-01-01 --end_date 2022-01-01`.
        -   For a single date (e.g., `2025-05-01`), pass `--start_date
            2025-05-01` (omitting `--end_date`), which matches the enclosing
            collection epoch (`[aef_time_start, aef_time_end)`) and logs the
            matched interval on `stdout`.
3.  **L2 Unit Normalization (`||v|| = 1.0`) & Spatial Scale (`--scale`)**:
    -   **Polygons**: Computes the spatial mean at `--scale` (default `10` m)
        and L2-normalizes the resulting vector (`||v|| = 1.0`) so cosine
        similarity and dot product calculations remain valid. Polygons smaller
        than the pixel resolution yield NoData and are omitted with a warning.
        For large regional polygons (`> ~1,000 km²`) that risk exceeding Earth
        Engine interactive computation limits, ask the user whether to sample at
        a coarser `--scale` (e.g., `100` or `500`) or use smaller spatial units.
    -   **Points**: Samples pixels at `--scale` in each tile's native UTM
        projection and preserves each point's original coordinates. Rows with
        missing coordinates or NoData embeddings are omitted with a warning.
4.  **Automatic Int8 Dequantization**: Custom or sub-annual collections stored
    as quantized `int8` integers (`[-128, 127]`, with `-128` masked as NoData)
    are automatically detected from the collection's server-side `PixelType` and
    dequantized to unit-norm floats (`[-1.0, 1.0]`) before spatial reduction.
5.  **Local Geometry Ingestion & Coordinate Disambiguation**: `--fc` accepts
    local spatial/tabular files (`.csv`, `.geojson`, `.shp`, `.zip`), inline
    `"lon,lat"` coordinates, or inline WKT/GeoJSON strings. For CSV files,
    always specify the coordinate or geometry columns explicitly via CLI flags:
    -   Pass `--lat_column <col> --lon_column <col>` when the column names
        explicitly represent geographic latitude and longitude in degrees
        (defaults to `EPSG:4326`).
    -   Pass `--x_column <col> --y_column <col> --crs <epsg>` when the column
        names are generic or planar (e.g., `x` / `y`, `pos_x` / `pos_y`,
        `easting` / `northing`), passing `--crs` only when the projection is
        known or confirmed by the user.
    -   Pass `--geometry_column <col>` when the CSV stores WKT or GeoJSON
        geometries in a text column (e.g., `geometry`, `wkt`, `.geo`).
6.  **Terrestrial & Coastal Coverage**: AEF embeddings cover terrestrial land
    surfaces and near-shore/shallow coastal zones only; open ocean is outside
    catalog coverage (`NoData`). Inform the user if requested features fall in
    open water and never fabricate embedding values.

## CLI Reference

```bash
uv run scripts/aef_vector_sampler.py \
    --fc <local_path_or_inline_geom> \
    [--start_date <YYYY-MM-DD>] \
    [--end_date <YYYY-MM-DD>] \
    [--date_property <col>] \
    [--scale <meters>] \
    [--collection <id>] \
    [--lat_column <col>] \
    [--lon_column <col>] \
    [--x_column <col>] \
    [--y_column <col>] \
    [--geometry_column <col>] \
    [--crs <epsg>] \
    [--include_geojson] \
    [--project <project_id>] \
    --output <local_output_csv>
```

-   `--fc`: Local spatial/tabular file (`.csv`, `.geojson`, `.shp`, `.zip`),
    inline WKT/GeoJSON string (`POINT(...)`, `POLYGON(...)`), or longitude-first
    inline coordinates (`"<lon>,<lat>"` or
    `"<min_lon>,<min_lat>,<max_lon>,<max_lat>"`).
-   `--start_date`: Window start date in `YYYY-MM-DD` format (omit when passing
    `--date_property`).
-   `--end_date`: Optional window exclusive end date in `YYYY-MM-DD` format
    (defaults to `start_date + 1 day` when omitted).
-   `--date_property`: Feature property containing observation timestamps for
    per-record matching (`YYYY-MM-DD`, ISO-8601 datetime, `YYYYMMDD`, `YYYY`, or
    13-digit UTC epoch ms).
-   `--scale`: Spatial resolution in meters (default: `10`).
-   `--collection`: ImageCollection ID (default:
    `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`).
-   `--lat_column`, `--lon_column`: Geographic latitude/longitude column names
    for CSV inputs (`EPSG:4326`).
-   `--x_column`, `--y_column`: Generic or planar coordinate column names for
    CSV inputs (requires `--crs <epsg>`).
-   `--geometry_column`: WKT/GeoJSON geometry column name for CSV inputs.
-   `--crs`: Source Coordinate Reference System (e.g., `EPSG:3857`); reprojected
    to `EPSG:4326`.
-   `--include_geojson`: Retain the raw `.geo` GeoJSON column on point outputs
    (retained automatically for polygons and MultiPoints).
-   `--project`: Optional Google Cloud Project ID override for Earth Engine.
-   `--output`: Local destination CSV file path (`.csv`; defaults to
    `./aef_samples.csv` in CWD if omitted). Never write output files inside the
    skill directory.

## Recommended Agent Workflows

Always pass an explicit `--output` CSV path in the user's workspace. Output
tables preserve input row order and include `Geometry_ID`, `aef_time_start`,
`aef_time_end`, canonical WGS84 `latitude` and `longitude` (preserving any
colliding non-WGS84 input columns as `source_latitude`/`source_longitude`), user
attributes, and `A00`–`A63`. In your final response, report the output path, the
number of extracted vectors, the sampled `(aef_time_start, aef_time_end)` epoch
interval(s), and any omitted/NoData features.

1.  **Per-Record Timestamp Alignment (`--date_property <col>`)**: Aligns each
    row against the collection's epochs using the specified timestamp column:

    ```bash
    uv run scripts/aef_vector_sampler.py --fc <input.csv> --lat_column <lat_col> --lon_column <lon_col> --date_property <date_col> --output <output.csv>
    ```

2.  **Explicit Date Window or Single Date (`--start_date` / `--end_date`)**:
    Pass `--start_date YYYY-MM-DD --end_date YYYY-MM-DD` for an epoch or
    multi-epoch range, or `--start_date YYYY-MM-DD` for a single date. For
    inline coordinates, always pass longitude first (`"<lon>,<lat>"`):

    ```bash
    uv run scripts/aef_vector_sampler.py --fc <input_or_lon_lat> --start_date 2025-01-01 --end_date 2026-01-01 --output <output.csv>
    ```

3.  **CSVs with Planar Coordinate Columns or Projected CRS**: Pass `--x_column`
    / `--y_column` (plus `--crs` when specified by the user) when the column
    names are generic or planar:

    ```bash
    uv run scripts/aef_vector_sampler.py --fc <input.csv> --x_column <x_col> --y_column <y_col> --crs <EPSG:XXXX> --start_date 2025-01-01 --end_date 2026-01-01 --output <output.csv>
    ```

4.  **Multi-Pass Change Detection (Multiple Date Columns)**: When a dataset has
    paired timestamps (e.g., `date_before` and `date_after`), run
    `--date_property date_before` and `--date_property date_after` to sample
    each timestamp column into its own CSV:

    ```bash
    uv run scripts/aef_vector_sampler.py --fc <input.csv> --lat_column <lat_col> --lon_column <lon_col> --date_property date_before --output <before.csv>
    uv run scripts/aef_vector_sampler.py --fc <input.csv> --lat_column <lat_col> --lon_column <lon_col> --date_property date_after --output <after.csv>
    ```
