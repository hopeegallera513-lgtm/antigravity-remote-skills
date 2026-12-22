---
name: alphaearth-viewer
description: >-
  Displays geospatial data, Earth Engine tile layers, supervised inference maps,
  and 2D/3D AlphaEarth Foundations (AEF) embedding projections in an interactive
  Leaflet + Google Maps and scatter sidecar. Use when the user wants to
  visualize satellite imagery, AEF false-color or temporal-change manifests,
  supervised classification or regression rasters, or 2D/3D embedding scatter
  projections. Don't use for computing tile or projection manifests (use
  aef-false-color-visualizer, aef-supervised-inference, or
  aef-embedding-projector) or extracting embedding vectors (use
  aef-vector-sampler).
metadata:
  publisher: google
---

# AlphaEarth Viewer

The AlphaEarth Viewer sidecar renders interactive geospatial satellite imagery,
Google Earth Engine tile layers, AlphaEarth Foundations (AEF) false-color and
supervised inference maps, and linked 2D/3D embedding scatter projections in the
Antigravity side pane using Leaflet and the Google Maps satellite basemap.

All interaction with the viewer is through the
**`earth-science_alphaearth_viewer_mcp`** MCP tool catalog. Never open, inspect,
or edit the viewer's own code, configuration, or saved state; the MCP tools are
the only way to operate it, and they validate inputs, apply atomic state
patches, and prevent race conditions.

The viewer is scoped to the **current conversation**. Whenever you use it,
include this link in your chat response so the user can open the viewer with one
click:

```markdown
[AlphaEarth Viewer](sidecar://earth-science/alphaearth_viewer/ui.html)
```

Before your **first** `earth-science_alphaearth_viewer_mcp` call in a
conversation, include a 1-sentence note alongside the tool call letting the user
know you are loading results into the local **AlphaEarth Viewer** side panel via
its built-in MCP tool. Skip this note on later viewer calls, and refer to the
**AlphaEarth Viewer** rather than *"sidecar"* in chat.

--------------------------------------------------------------------------------

## Standard Geospatial & Embedding Visualization Workflows

When the user asks to **visualise**, **show**, or **display** satellite imagery,
Earth Engine layers, supervised predictions, or AlphaEarth Foundations
embeddings:

1.  **Produce a Manifest JSON File or Resolve an Earth Engine XYZ Tile URL**:
    Follow the matching producer skill below and write generated manifests to
    `<appDataDir>/brain/<conversation-id>/scratch/`. **Do not hand-write
    manifest JSON files.**
    -   **False-color & temporal change (`aef-false-color-visualizer`)**: Follow
        the `aef-false-color-visualizer` skill and run
        `scripts/aef_false_color_visualizer.py` with `--output` set to a `.json`
        file to produce a layer manifest for a single-epoch 3-band composite, a
        multi-epoch false-color series (only the latest epoch initially visible,
        with a timeline scrubber in its `Layers` group), or a 3-epoch
        single-band `--mode temporal` change composite, then load it with
        **`load_manifest`**. To add years to a false-color series, re-run with
        the full `--dates` range to the same `--output` path and load it with
        `append=true`, which replaces the earlier layers in place; appended
        single-epoch runs don't share a scrubber.
    -   **Supervised classification & regression (`aef-supervised-inference`)**:
        Follow the `aef-supervised-inference` skill and run
        `scripts/aef_supervised_inference.py` with `--output` set to a `.json`
        file to produce a layer manifest bundling `prediction` rasters, optional
        `prediction_confidence` and `confidence` rasters, server-painted
        `samples_train` and `samples_test` overlays, class or continuous
        legends, and validation metrics, then load it with **`load_manifest`**
        (pass `append=true` to compare multiple supervised epochs or layer over
        existing rasters). Each run maps one epoch; to compare epochs, run each
        with the same model, `target_column`, split and eval settings, and pass
        the same `group` (without giving them different `labelPrefix` values) so
        they share a timeline scrubber.
    -   **2D/3D embedding projections (`aef-embedding-projector`)**: Follow the
        `aef-embedding-projector` skill and run
        `scripts/aef_embedding_projector.py` on an `aef-vector-sampler` table
        with `--output` set to a `.json` file to produce an
        `"embedding_projection"` manifest (`pca`, `umap`, `tsne`, or `all`, with
        optional unsupervised clusters, multi-epoch trajectories, and
        linear-probe diagnostics), then load it with **`load_projection`** (pass
        `append=true` to keep earlier projections in the `Layers` list for
        switching between cohorts).
    -   **Other Earth Engine images (XYZ tile URL)**: Use
        `ee.Image.getMapId(vis_params)['tile_fetcher'].url_format` to obtain a
        resolved XYZ tile URL template
        (`https://earthengine.googleapis.com/.../tiles/{z}/{x}/{y}`) and load it
        with **`add_layer`**.
    -   **Keep what the user already has**: Load new results with
        `load_manifest` `append=true` and a new `--output` path, or with
        `add_layer` and a new `name` (reusing an `--output` path or `name`
        replaces those layers in place), and don't `remove_layer` anything the
        user didn't ask to remove. "Switch to", "try" or "add" another axis,
        region or date (except a year for a false-color series, see above) adds
        a layer alongside the earlier ones so they can be compared and toggled
        in `Layers`; pass the same `group` for runs that should be compared
        together (otherwise each manifest gets its own group). Each group has at
        most one timeline scrubber, so give separate multi-epoch series (such as
        a false-color series and a multi-year classification, or two models
        across years) separate groups. Only "replace", "start over" or "clear"
        removes.
    -   **Refreshing expired Earth Engine tiles**: Earth Engine `getMapId`
        tokens expire after a few hours; if tiles appear blank or trigger an
        `AlphaEarthViewer: ...` error notification in an older session, refresh
        them in place. For a layer whose `get_state` entry has a `source` path
        (loaded from a manifest), rerun `aef-false-color-visualizer` or
        `aef-supervised-inference` with the same `--output` path and call
        `load_manifest` on that file with `append=true` (reusing any inherited
        `labelPrefix` automatically); for layers without a `source`, regenerate
        the `getMapId` tile URL and call `add_layer` with the same `name`.
2.  **Refine & Explore**: Adjust map framing or toggle reference labels with
    `set_view` (labels are off by default; turn them on only when the user asks
    for place names, roads, or borders), manage overlay layers with `add_layer`,
    `remove_layer`, and `clear_layers`, highlight or clear an Area of Interest
    boundary with `set_aoi` and `clear_aoi`, or remove one or all scatter
    projections with `clear_projection`. Unclipped `aef-false-color-visualizer`
    and `aef-supervised-inference` layers stream continuously over the full
    extent of their collection (starting at `zoom >= 4` by default): call
    `set_view` (`center` + `zoom` or `bounds`) directly to zoom to any location
    without re-running the producer, and follow `load_manifest` with `set_view`
    whenever targeting a region narrower than the manifest's sample extent or
    when `framed: false` is returned.

--------------------------------------------------------------------------------

## MCP Tool Catalog (`earth-science_alphaearth_viewer_mcp`)

Tool               | Parameters                                                                                                                                                                                                                                                                                                                                                                     | Description
------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -----------
`get_state`        | *(none)*                                                                                                                                                                                                                                                                                                                                                                       | Returns the sidecar's current state (viewport, configured `layers`, user `layerStates` and `groupStates`, `showLabels`, `aoi`, `drawnAoi`, `projections`, and `lastClickedCoord`; see Verifying Viewer State).
`set_view`         | `center` (optional: `[lon, lat]`), `zoom` (optional: `0`–`20`), `bounds` (optional: `[minLon, minLat, maxLon, maxLat]`), `showLabels` (optional: boolean)                                                                                                                                                                                                                      | Updates the map viewport and/or toggles the Google Maps reference-labels overlay (`showLabels`) rendered above satellite and Earth Engine rasters. Pass at least one parameter. `bounds` cannot be combined with `center` or `zoom`: replacing an active `bounds` viewport with `center` requires `zoom`, passing `zoom` alone centers on the `bounds` midpoint when `bounds` spans at most 180° of longitude, and regions spanning more than 180° of longitude require `center` + `zoom`.
`add_layer`        | `name` (required), `tileUrl` (required: `http(s)://.../{z}/{x}/{y}`), `opacity` (optional: `0`–`1`, default `1.0`), `visible` (optional: boolean, default `true`), `attribution` (optional), `metadata` (optional: supports integer `minZoom` in `0`–`20`, `clipped`, `collection`, `dataset_type`), `group` (optional: Layers-section group name), `center`, `zoom`, `bounds` | Adds or updates a pre-resolved XYZ tile layer by `name` (replacing any existing layer with the same `name` in place; when `group` is omitted, a layer that didn't come from a manifest keeps its current `group`), optionally updates the viewport, and returns `{addedLayer, totalLayers}`. Unclipped AlphaEarth rasters (`SATELLITE_EMBEDDING` collections or `alphaearth_satellite_embedding` and `alphaearth_supervised_inference` layers) default to `minZoom: 4` unless overridden via integer `metadata.minZoom` (`0`–`20`, such as `0`) or `metadata.clipped: true` (sample overlays stay exempt). Do not use `add_layer` to adjust the visibility or opacity of a manifest layer (doing so clears its manifest `source` and roles; users adjust manifest layers via the Layers panel, role switcher, and timeline scrubbers).
`load_manifest`    | `manifestPath` (required: file name or path, see Manifest & File Paths), `append` (optional: boolean, default `false`), `labelPrefix` (optional: non-empty string), `group` (optional: Layers-section group name, overriding the file's; inherited on `append` when omitted)                                                                                                   | Loads an Earth Engine tile manifest written by `aef-false-color-visualizer` or `aef-supervised-inference` (formatting supervised layer names with model shorthand, compact year/epoch, and sample count `n=...`, and qualifying epoch-tagged layers with ` (<epoch>)`, compacting annual ISO ranges to `YYYY`) and returns `{source, loadedLayers, totalLayers, framed, labelPrefix?, group?}`. Replaces all layers and frames the map to the manifest's viewport unless `append` is `true` (skipping auto-framing with `framed: false` when `bounds` spans more than 180° of longitude; use `set_view` with `center` + `zoom` as fallback). With `append: true`, keeps other layers and the current view, refreshes layers from the same manifest `source` in place (inheriting their `labelPrefix` when omitted), and fails on layer name collisions across sources unless disambiguated via `labelPrefix` (`"<labelPrefix>: <layer name>"`; omit `labelPrefix` when `model`, `epoch`, and every layer sample count `n=...` already differ, or pass `labelPrefix` when two runs share `model`, `epoch`, and an identical sample count such as held-out `n_test > 0` across different `target_column` or `n_train` runs). Rejects `"embedding_projection"` manifests (use `load_projection`).
`remove_layer`     | `name` (required)                                                                                                                                                                                                                                                                                                                                                              | Removes the tile layer matching `name` and returns `{removed, remainingLayers}`.
`clear_layers`     | *(none)*                                                                                                                                                                                                                                                                                                                                                                       | Removes all overlay tile layers while keeping the Google Maps satellite basemap, reference-labels setting, AOI overlays, and any loaded projections.
`set_aoi`          | `aoi` (optional: GeoJSON `Polygon`, `MultiPolygon`, `Feature`, or `FeatureCollection` of polygons), `aoiPath` (optional: `.geojson` or `.json` file name or path, see Manifest & File Paths)                                                                                                                                                                                   | Shows a dashed GeoJSON Area of Interest boundary on the map (collapsing single-polygon wrappers to `Polygon` and multi-polygon inputs to `MultiPolygon`) and frames the map to its bounding box unless it spans more than 180° of longitude (`framed: false` in `{type, source?, framed, bounds?}`). Pass exactly one of `aoi` or `aoiPath`.
`clear_aoi`        | *(none)*                                                                                                                                                                                                                                                                                                                                                                       | Removes the agent-configured `aoi` boundary while keeping any user-drawn `drawnAoi`, tile layers, and loaded projections.
`load_projection`  | `manifestPath` (required: `.json` file name or path, see Manifest & File Paths), `fitBounds` (optional: boolean, default `true`), `append` (optional: boolean, default `false`)                                                                                                                                                                                                | Loads a `"type": "embedding_projection"` JSON manifest from `aef-embedding-projector` into the `Layers` list, interactive 2D/3D scatter pane, and linked map pins. Replaces all loaded projections by default; with `append: true`, keeps projections from other manifest paths (marking them `visible: false`) and makes this projection the active foreground projection (reloading an existing `source` updates it in place and preserves its `order`). Frames geo-located samples when `fitBounds` is not `false` unless they span more than 180° of longitude (`framed: false`). Returns `{source, title, method, availableMethods, dimensions, nSamples, geoLocatedCount, colorBy?, hasClusters, trajectoryCount, hasDiagnostics, framed, bounds?}`.
`clear_projection` | `manifestPath` (optional: `.json` file name or path, see Manifest & File Paths)                                                                                                                                                                                                                                                                                                | Removes one loaded embedding projection when `manifestPath` is provided (promoting the highest-`order` remaining projection to visible when the active projection is removed, and returning `{cleared, removed, remainingProjections}`, or succeeding as a no-op with `{cleared: false, removed: null, remainingProjections}` when `manifestPath` is not loaded) or clears all loaded embedding projections when `manifestPath` is omitted (returning `{cleared: true}`), while keeping tile layers and AOI overlays.

### Examples

**Generate a two-epoch AEF false-color manifest over Rondônia (run from the
`aef-false-color-visualizer` skill directory), then show it:**

```bash
uv run scripts/aef_false_color_visualizer.py --center_point="-64.0025,-10.0025" --dates 2023,2025 --output <appDataDir>/brain/<conversation-id>/scratch/rondonia.json
```

```
load_manifest(manifestPath="rondonia.json")
```

**Refresh expired tiles after rerunning the producer with the same `--output`,
compare supervised epochs or cohorts under a shared `group`, or prefix a
regional manifest:**

```
load_manifest(manifestPath="rondonia.json", append=true)
load_manifest(manifestPath="crop_rf_2020_full.json", append=true, group="Cropland RF")
load_manifest(manifestPath="crop_rf_2024_full.json", append=true, group="Cropland RF")
load_manifest(manifestPath="tahoe_2024.json", append=true, labelPrefix="Lake Tahoe")
```

**Project sampled 64D embeddings (run from the `aef-embedding-projector` skill
directory) and load the 3D scatter alongside the map:**

```bash
uv run scripts/aef_embedding_projector.py --input samples.csv --method all --dims 3 --color_by landcover --cluster hdbscan --output <appDataDir>/brain/<conversation-id>/scratch/projection.json
```

```
load_projection(manifestPath="projection.json")
load_projection(manifestPath="projection_2025.json", append=true, fitBounds=false)
```

**Add a custom Earth Engine layer, frame by bounding box, or display an Area of
Interest:**

```
add_layer(
    name="AEF 2024 RGB (A02, A01, A00)",
    tileUrl="https://earthengine.googleapis.com/v1/projects/my-project/maps/abc123/tiles/{z}/{x}/{y}",
    opacity=0.85,
    metadata={"dataset_type": "alphaearth_satellite_embedding"},
    center=[-122.4194, 37.7749],
    zoom=11,
)
set_view(bounds=[-122.55, 37.65, -122.20, 37.90])
set_aoi(aoiPath="study_region.geojson")
```

**Later, remove individual overlays or clear layers, AOIs, and projections:**

```
remove_layer(name="AEF 2024 RGB (A02, A01, A00)")
clear_layers()
clear_aoi()
clear_projection(manifestPath="projection_2025.json")
clear_projection()
```

### Manifest & File Paths

`load_manifest` (`manifestPath`), `load_projection` (`manifestPath`),
`clear_projection` (`manifestPath`), and `set_aoi` (`aoiPath`) read or resolve
files only from the current conversation's folders and workspace:

-   **Bare file name** (no `/`, such as `rondonia.json`): looked up in
    `<appDataDir>/brain/<conversation-id>/scratch/`, then `.user_uploaded/`,
    then `<appDataDir>/brain/<conversation-id>/`, never in the workspace (use
    `./rondonia.json` for a file at the workspace root).
-   **Path with a `/`** (such as `data/rondonia.json`): resolved against the
    workspace root first, then `<appDataDir>/brain/<conversation-id>/`, its
    `.user_uploaded/`, and its `scratch/`. Absolute paths must lie inside the
    workspace or the conversation folder.

Manifest layers behave like ordinary layers: `remove_layer` and `clear_layers`
remove them, and `get_state` lists each layer with its resolved manifest path in
`source` alongside `visParams`, `layerRole`, `epoch`, `label`, `labelPrefix`,
`group`, and `metadata`.

--------------------------------------------------------------------------------

## Workspace Layout, Map Controls, & Embedding Projections

The viewer always displays the interactive Leaflet + Google Maps satellite map
on the left alongside a resizable right-hand sidebar with collapsible sections
(`Layers`, `Legend`, `Diagnostics`, and `Projection`, each shown when
applicable); there is no layout mode switcher.

-   **`Layers` Section (Sidebar Top)**:
    -   **Projection Rows**: Listed above tile layers, sorted descending by
        `order`, with duplicate `title` values shown as
        `"${title} (${basename})"`. Each projection row with colorable
        `metadata` columns or `cluster_ids` includes an inline `Color by`
        selector (`metadata` columns, `Unsupervised Cluster` / `"__cluster__"`
        with `-1` styled as HDBSCAN noise, or `None` / `"__none__"` —
        automatically harmonized with visible supervised rasters by default,
        interactive even while the row is hidden, and persisting manual changes
        to `projections[source].colorBy` and
        `projections[source].colorByExplicit`). Only the active foreground
        projection (the visible entry with the highest `order`) shows an open
        eye and renders in `Projection`, `Legend`, `Diagnostics`, and map sample
        pins. Clicking another projection's eye marks it `visible: true` and
        dims other projections (`visible: false`), and clicking the active
        projection's eye marks visible projections `visible: false` to hide
        scatter and map pins in one click while keeping the `Layers` list
        mounted.
    -   **Tile Layer Rows**: Listed below projections top-first with a split eye
        toggle and visibility-options popover (`Opacity` slider `0%`–`100%`),
        persisted to `layerStates`.
    -   **Layer Groups**: Layers sharing a `group`, else the layers of one
        manifest, fold under a group row with a group eye toggle and a
        visibility-options popover (`All Layer Opacity` slider `0%`–`100%`
        persisted to `groupStates` above member rows).
    -   **Timeline Scrubbers**: A group with a multi-epoch manifest, or with
        supervised epochs appended under a shared `group`, shows an inline
        `< YYYY >` stepper in its header. Stepping switches that group's active
        raster role plus any enabled `samples_train`/`samples_test` splits to
        the target epoch while hiding its other epochs, persisting overrides to
        `layerStates`; appending a new supervised epoch shows the appended
        manifest's default active layers, hides other epochs' rasters and sample
        overlays, and clears their persisted `visible` overrides.
    -   **Reference Toggle (`Area of interest`)**: Shown below a divider when an
        `aoi` is configured, to toggle its overlay.
-   **`Legend` Section**:
    -   **Point Legend**: When an active foreground projection is visible and
        colored by a `metadata` column or `Unsupervised Cluster`
        (`"__cluster__"`), renders a continuous gradient colorbar or clickable
        categorical swatches with sample count badges at the top of `Legend`
        (clicking or Shift-clicking filters/toggles categories across both
        views; hidden when point coloring is uniform, such as `None` /
        `"__none__"`).
    -   **Dynamic Raster & Sample Legends**: Renders legends in top-to-bottom
        stack order for **all** visible decodable raster layers (`visible` and
        non-zero opacity, honoring active group epochs and supervised roles):
        RGB band or 3-epoch channel chips and color explainers for visible
        false-color/temporal layers; class swatches with sample counts (and
        confidence-saturation notes) for visible classification rasters;
        continuous gradient colorbars for visible regression and confidence
        rasters; and ring keys (`n=...`) for visible server-painted
        `samples_train` and `samples_test` overlays (which always render above
        supervised rasters regardless of toggle order).
-   **`Diagnostics` Section**:
    -   **Embedding Probe & Active View Quality**: Collapsible card shown when
        the active foreground projection has `diagnostics` or active PCA
        variance, displaying 64D cosine Silhouette, Davies-Bouldin,
        cross-validated Linear or Ridge probe scores, held-out `benchmark_split`
        metrics (with shared-group warnings), active 2D/3D PCA cumulative
        explained variance, and projected clustering metrics when viewing the
        primary projected space.
    -   **Role Switcher & Validation Metrics**: Collapsible card shown when the
        topmost visible non-sample raster (or, when no raster is visible,
        topmost visible sample overlay) belongs to a supervised group with
        `metadata.task` and `metadata.metrics`, exposing a
        `Prediction | Pred + Conf | Confidence` switcher, a held-out test vs.
        in-sample resubstitution banner (with an overfitting warning), headline
        KPIs, a collapsible per-class metrics table, and a confusion matrix
        (`OA`, `Balanced Acc`, `Macro F1`, `Kappa` for classification; `R²`,
        `Pearson r`, `RMSE`, `MAE`, `MBE`, `n_evaluated` for regression).
-   **`Projection` Section (Sidebar Bottom)**:
    -   Displays the docked interactive 2D/3D scatter canvas beside the map
        whenever an active foreground projection is visible, with
        `PCA | UMAP | t-SNE` method tabs when `method` is `"all"` (updating axis
        labels, PCA explained-variance percentages, and trajectories while
        persisting `projections[source].activeMethod`) and a `2D | 3D` toggle
        when `dimensions` is `3`.
    -   Provides pointer navigation (`Orbit` in 3D, `Pan` in 2D), marquee `Box`
        selection, a `Trajectories` toggle when multi-epoch `--trajectory_by`
        trajectories are present, `Clear`, and `Reset`.
-   **On-Map Controls**:
    -   **`Map labels` Basemap Toggle (Top-Right)**: Icon button that toggles
        Google Maps borders, roads, and place names (`showLabels`, off by
        default, also controlled via `set_view(showLabels=...)`) on a
        non-interactive pane above rasters.
    -   **Drawing & Selection Dock (Top-Center)**: Provides `Pointer`, `Box`,
        and `Polygon` tools alongside the active selection summary (region area
        and/or selected sample count) and `Clear` button.

--------------------------------------------------------------------------------

## Coordinate Order & Interactive Selections

-   **MCP Tool Inputs (`center`, `bounds`)**: Use GeoJSON `[lon, lat]` order:
    -   `center`: `[lon, lat]` with `lon` in `[-180, 180]` and `lat` in
        `[-90, 90]`.
    -   `bounds`: `[minLon, minLat, maxLon, maxLat]` with `minLon <= maxLon` and
        `minLat <= maxLat`. Whenever a manifest viewport, GeoJSON AOI, or
        geo-located projection spans more than 180° of longitude (including
        antimeridian crossings), auto-framing is skipped (`framed: false` in the
        tool result); follow up with `set_view(center=..., zoom=...)` if custom
        framing is needed.
-   **Clicked Coordinate (`lastClickedCoord`)**: Clicking the map writes
    `{"lastClickedCoord": {"lat": 37.7749, "lon": -122.4194}}` to state. Swap to
    `[lon, lat]` when passing `lastClickedCoord` as `center` to `set_view`
    (include `zoom` if the active viewport uses `bounds`).
-   **User-Drawn Area of Interest (`drawnAoi`)**: Users can draw a rectangle
    (`Box`, drag or two-corner click) or polygon (`Polygon`, click vertices and
    double-click, press `Enter`, or click the first vertex to close) via the
    top-center map dock, resize a drawn box via its corner and edge handles, and
    clear via `Clear` (or single-clicking the map in `Pointer` mode). Finishing
    or resizing writes the closed GeoJSON `Polygon` to `drawnAoi` (or `null`
    when cleared) independently of `aoi`, and spatially brushes any geo-located
    samples of the active foreground projection inside the shape (handling
    antimeridian crossings and polygon holes).
-   **Brushed Projection Samples (`projections[source].selectedIndices`)**:
    Geo-located rows (`latitude`/`longitude` or `lat`/`lon` in `metadata`) of
    the active foreground projection render as canvas pins on the map. Selecting
    points in the scatter pane (click, marquee `Box` drag, or category/cluster
    legend filter) or on the map (clicking a sample pin or drawing/resizing
    `drawnAoi`) highlights matching samples in both views and writes their
    `0`-based row indices to `projections[source].selectedIndices`. Bulk sample
    arrays stay in the manifest file rather than `get_state`: when the user asks
    about "the points I selected" or "this cluster", call `get_state` to inspect
    `projections` (the active foreground projection is the entry with
    `visible !== false` and the highest `order`), read its `source`,
    `activeMethod`, and `selectedIndices`, then look up those `0`-based manifest
    rows in `source` using a short script (avoid reading large manifest files
    directly into context): read `metadata[i]`, `cluster_ids[i]`, and
    `all_coordinates[activeMethod][i]` when `method` is `"all"` (or
    `coordinates[i]` otherwise).

--------------------------------------------------------------------------------

## Verifying Viewer State

Call `get_state` to inspect the active scene: the last requested viewport
(`center`, `zoom`, `bounds`, `viewRevision`; interactive user pans and zooms are
not written back to state), configured `layers`, per-layer `layerStates`
(persisted user `visible` and `opacity` overrides from the Layers section, role
switcher, or timeline scrubbers), `groupStates` (per-group multiplicative
`opacity` and hidden state, keyed by group, with the member visibility to
restore), `showLabels`, `aoi`, `drawnAoi`, `projections` (keyed by canonical
`source`, each with `order`, `visible`, `activeMethod`, `colorBy`,
`colorByExplicit`, `metadataColumns`, `hasClusterIds`, `diagnostics`, and
`selectedIndices`), and `lastClickedCoord`. If the viewer encounters a rendering
or tile-loading error, the viewer runner displays an error overlay and sends an
automatic `AlphaEarthViewer: <message>` notification to the conversation.

--------------------------------------------------------------------------------

## Key Principles

1.  **MCP tools are the only interface**: Always use the tools in the MCP Tool
    Catalog above (`set_view`, `add_layer`, `load_manifest`, `remove_layer`,
    `clear_layers`, `set_aoi`, `clear_aoi`, `load_projection`,
    `clear_projection`, `get_state`). Never modify viewer state or configuration
    outside the MCP tools.
2.  **Check active state**: Call `get_state` to verify what the viewer is
    currently displaying (including user `layerStates`, `drawnAoi`, and
    `projections[source].selectedIndices`) before answering questions about the
    visualization.
3.  **Delegate computation**: Use `aef-false-color-visualizer`,
    `aef-supervised-inference`, and `aef-embedding-projector` to compute Earth
    Engine layer or embedding projection manifests, then load them with
    `load_manifest` or `load_projection`.
4.  **Keep visualizations in the viewer**: Avoid dumping raw tile URLs or
    coordinate matrices into chat, and always include the `[AlphaEarth Viewer]`
    link.
