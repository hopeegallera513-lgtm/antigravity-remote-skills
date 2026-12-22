# Earth Engine Visualization Palettes Reference (`gee-community/ee-palettes`)

Use these curated hex palettes (adapted from
[`gee-community/ee-palettes`](https://github.com/gee-community/ee-palettes))
when passing `--palette` to `scripts/aef_supervised_inference.py` or
`scripts/aef_embedding_projector.py`.

If `--palette` is omitted, both scripts fall back to a deterministic qualitative
palette for discrete classification and a default sequential ramp for continuous
regression. Passing an explicit `--palette` ensures cartographically meaningful
colors for thematic land-cover and biophysical variables.

--------------------------------------------------------------------------------

## 1. Discrete Classification Palettes (`--palette`)

Distinct classes are sorted deterministically:

-   **Companion `<col>` ↔ `<col>_name` pairs** (e.g., `class` and `class_name`,
    or `label` and `label_name`) are ordered by `<col>` code (numeric-first,
    then string), so targeting either `<col>` or `<col>_name` uses the **same**
    `--palette` order.
-   **Standalone integer class codes** are sorted **numerically** (e.g.,
    `0, 5, 6, 8, 9, 10`).
-   **Standalone string class labels** (with no companion code column) are
    sorted **alphabetically** (e.g.,
    `agriculture, deciduous, evergreen, grassland, shrub, water`).

Order the comma-separated hex colors in `--palette` to match the sorted class
order of the chosen target column.

### A. Semantic Land Cover Class Swatches (NLCD / Dynamic World / GLanCE Conventions)

When classes represent physical land-cover types (including multi-tier
hierarchical legends such as USGS NLCD or ESA WorldCover, where subclasses use
varying lightness/saturation shades within the same hue family—e.g., light,
medium, and dark greens for forest types or pink-to-crimson shades for developed
intensity tiers), assemble `--palette` by picking the semantic swatch for each
class in sorted order:

-   **Water / Open Water**: `#2563eb` (alternative: `#419bdf`) — Royal / ocean
    blue
-   **Evergreen / Conifer Forest**: `#14532d` (alternative: `#1b5e20`) — Deep
    dark forest green
-   **Deciduous / Broadleaf Forest**: `#22c55e` (alternative: `#4caf50`) —
    Medium vibrant leaf green
-   **Mixed Forest / Trees**: `#15803d` (alternative: `#397d49`) — Rich woodland
    green
-   **Shrubland / Scrub**: `#a16207` (alternative: `#dfc35a`) — Warm olive-brown
    / ochre
-   **Grassland / Herbaceous**: `#84cc16` (alternative: `#88b053`) — Light
    yellow-green
-   **Cropland / Agriculture**: `#eab308` (alternative: `#e49635`) — Golden
    amber / harvest yellow
-   **Wetland / Flooded Vegetation**: `#0d9488` (alternative: `#7a87c6`) — Teal
    / slate blue-green
-   **Urban / Built-Up / Developed**: `#dc2626` (alternative: `#c4281b`) —
    High-contrast crimson red
-   **Rock / Bedrock / Outcrop**: `#78716c` (alternative: `#57534e`) — Warm
    slate stone grey
-   **Sand / Desert / Beaches**: `#fde68a` (alternative: `#f59e0b`) — Pale
    desert sand buff / warm dune gold
-   **Barren / Bare Soil / Unconsolidated**: `#a8a29e` (alternative: `#a59b8f`)
    — Neutral warm soil taupe
-   **Snow / Ice**: `#f8fafc` (alternative: `#b39fe1`) — Bright ice white /
    lavender
-   **Non-Crop / Background (Binary)**: `#d6d3d1` (alternative: `#9ca3af`) —
    Muted neutral grey (pair with `#16a34a` or `#eab308` for crop)

**Example (11 standalone GLanCE Level-2 string labels without a companion code
column, sorted alphabetically: `agriculture, deciduous, developed, evergreen,
grassland, mixed, rock, sand, shrub, soil, water`)**:

```bash
--palette "#eab308,#22c55e,#dc2626,#14532d,#84cc16,#15803d,#78716c,#fde68a,#a16207,#a8a29e,#2563eb"
```

**Example (6 GLanCE classes with paired `class` and `class_name` columns, sorted
canonically by `class` code for both `class` and `class_name`: `0: water`,
`5: deciduous`, `6: evergreen`, `8: shrub`, `9: grassland`,
`10: agriculture`)**:

```bash
--palette "#2563eb,#22c55e,#14532d,#a16207,#84cc16,#eab308"
```

**Example (Binary Cropland `0: not_crop, 1: crop`)**:

```bash
--palette "#d6d3d1,#16a34a"
```

### B. Qualitative Multi-Class Palettes (`colorbrewer` & Colorblind-Safe)

When classes do not have fixed red/green/blue land-cover conventions (e.g., tree
species/genera, crop varieties, geological formations), pass a qualitative
palette sliced to the number of classes K:

-   **`colorbrewer.Dark2[8]`** (up to 8 classes):
    `"#1b9e77,#d95f02,#7570b3,#e7298a,#66a61e,#e6ab02,#a6761d,#666666"`
-   **`colorbrewer.Set2[8]`** (up to 8 classes):
    `"#66c2a5,#fc8d62,#8da0cb,#e78ac3,#a6d854,#ffd92f,#e5c494,#b3b3b3"`
-   **`colorbrewer.Paired[10]`** (up to 10 classes):
    `"#a6cee3,#1f78b4,#b2df8a,#33a02c,#fb9a99,#e31a1c,#fdbf6f,#ff7f00,#cab2d6,#6a3d9a"`
-   **`colorbrewer.Set1[9]`** (up to 9 classes):
    `"#e41a1c,#377eb8,#4daf4a,#984ea3,#ff7f00,#ffff33,#a65628,#f781bf,#999999"`
-   **`Okabe-Ito[8]`** (up to 8 classes, colorblind-safe):
    `"#0072b2,#e69f00,#009e73,#cc79a7,#56b4e9,#d55e00,#f0e442,#000000"`

--------------------------------------------------------------------------------

## 2. Continuous Regression Palettes (`--palette`, `--vis_min`, `--vis_max`)

By default, continuous regression stretches `--palette` across the `[2nd, 98th]`
percentiles of the target column. Pass `--vis_min <float>` and
`--vis_max <float>` when a fixed physical range is preferred (e.g.,
`--vis_min 0 --vis_max 100` for percent canopy cover).

### A. Vegetation, Aboveground Biomass & Canopy Cover

-   **`colorbrewer.YlGn[7]`**:
    `"#ffffcc,#d9f0a3,#addd8e,#78c679,#41ab5d,#238443,#005a32"`
-   **`colorbrewer.Greens[7]`**:
    `"#edf8e9,#c7e9c0,#a1d99b,#74c476,#41ab5d,#238b45,#005a32"`
-   **`cmocean.Speed[7]`**:
    `"#fffacd,#e2dc78,#a7c653,#63ad44,#248f46,#0f6b47,#174330"`
-   **`cmocean.Algae[7]`**:
    `"#d7f9d0,#a6e19c,#71c875,#42ae5a,#1f904e,#186c43,#12472f"`
-   **`crameri.bamako[7]`**:
    `"#003b46,#185b46,#3b783e,#659332,#96ac28,#ccc646,#ffe577"`

### B. Water, Evapotranspiration (`et_mm`), Precipitation & Soil Moisture

-   **`colorbrewer.YlGnBu[7]`**:
    `"#ffffcc,#c7e9b4,#7fcdbb,#41b6c4,#1d91c0,#225ea8,#0c2c84"`
-   **`colorbrewer.GnBu[7]`**:
    `"#f0f9e8,#ccebc5,#a8ddb5,#7bccc4,#4eb3d3,#2b8cbe,#08589e"`
-   **`colorbrewer.Blues[7]`**:
    `"#eff3ff,#c6dbef,#9ecae1,#6baed6,#4292c6,#2171b5,#084594"`
-   **`cmocean.Haline[7]`**:
    `"#2a186c,#1f5190,#287c8e,#3ea47f,#6ec567,#b6de51,#fdee65"`
-   **`cmocean.Deep[7]`**:
    `"#fdfecc,#a6dfa7,#5ec0a6,#3d999f,#3a6f92,#3a4477,#281a2c"`

### C. Thermal, Surface Temperature, Energy & Burn Severity

-   **`matplotlib.inferno[7]`**:
    `"#000004,#320a5e,#781c6d,#bb3754,#ed6925,#fbb41a,#fcffa4"`
-   **`matplotlib.magma[7]`**:
    `"#000004,#2c115f,#721f81,#b63679,#f1605d,#feaf77,#fcfdbf"`
-   **`matplotlib.viridis[7]`**:
    `"#440154,#443983,#31688e,#21918c,#35b779,#90d743,#fde725"`
-   **`matplotlib.plasma[7]`**:
    `"#0d0887,#5c01a6,#9c179e,#cc4778,#ed7953,#fdb42f,#f0f921"`
-   **`colorbrewer.YlOrRd[7]`**:
    `"#ffffb2,#fed976,#feb24c,#fd8d3c,#fc4e2a,#e31a1c,#b10026"`
-   **`cmocean.Thermal[7]`**:
    `"#042333,#2c3395,#744992,#b15f82,#eb7958,#fbb43c,#e8fa5b"`
-   **`cmocean.Solar[7]`**:
    `"#331318,#621d24,#932f23,#bf4d21,#dc7626,#edaa38,#f6e656"`

### D. Terrain, Elevation, Soil Organic Carbon & General Biophysical

-   **`crameri.batlow[7]`**:
    `"#011959,#124760,#336a59,#687b3e,#ad842c,#f0945d,#faccfa"`
-   **`cmocean.Turbid[7]`**:
    `"#e9f6ab,#cde17f,#b2c85b,#98ad3e,#7d9029,#5f711c,#3c4d15"`
-   **`cmocean.Matter[7]`**:
    `"#fdedb0,#f7ba79,#ee855d,#d95062,#b22871,#7b1374,#3e0962"`

### E. Diverging Palettes (Anomalies, Signed Change & Residuals)

-   **`colorbrewer.RdYlGn[7]`**:
    `"#d73027,#fc8d59,#fee08b,#ffffbf,#d9ef8b,#91cf60,#1a9850"`
-   **`colorbrewer.BrBG[7]`**:
    `"#8c510a,#d8b365,#f6e8c3,#f5f5f5,#c7eae5,#5ab4ac,#01665e"`
-   **`colorbrewer.RdBu[7]`**:
    `"#b2182b,#ef8a62,#fddbc7,#f7f7f7,#d1e5f0,#67a9cf,#2166ac"`
-   **`cmocean.Balance[7]`**:
    `"#181c43,#26588f,#7ca7c4,#f1f1f1,#d39278,#9e3121,#3c0912"`
-   **`crameri.vik[7]`**:
    `"#001260,#1d659f,#8dbdd8,#ebe5df,#d99f6c,#a24316,#590007"`

--------------------------------------------------------------------------------

## 3. Automatic Prediction Confidence Layers (`rf` and `gtb` Classification)

For `rf` and `gtb` classification, `aef_supervised_inference.py` automatically
generates two additional layers alongside `Prediction`:

-   **`Confidence-Modulated Prediction`
    (`layer_role: "prediction_confidence"`)**: Modulates the HSV saturation of
    the class `--palette` by normalized class probability in `[1/K, 1.0]` so
    high-confidence pixels appear vivid and low-confidence transition zones fade
    toward neutral gray.
-   **`Prediction Confidence` (`layer_role: "confidence"`)**: Renders pixel-wise
    maximum class probability in `[0.0, 1.0]` using Earth Engine's native
    grayscale ramp (`#000000` low confidence to `#ffffff` high confidence).
