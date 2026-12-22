# Official Documentation Map, Legacy `v1`, Haplotypes & Mouse

## Official Documentation Map

Base URLs (do **not** mix `docs/source/` with `colabs/`):

-   **Rendered docs (HTML)**: `https://www.alphagenomedocs.com/<path>.html`
-   **Raw Markdown guides (3-15 KB `.md`)**:
    `https://raw.githubusercontent.com/google-deepmind/alphagenome/main/docs/source/<path>.md`
    (`variant_scoring.md`, `visualization_basics.md`, and
    `exploring_model_metadata.md` sit directly in `docs/source/`, **not**
    `user_guides/`.)
-   **Raw Colab notebooks (`.ipynb`, repo root)**:
    `https://raw.githubusercontent.com/google-deepmind/alphagenome/main/<colabs_path>.ipynb`

> **Notebook fetch warning**: Raw `.ipynb` files on GitHub contain embedded
> base64 PNG outputs (up to **3.8 MB** for `plotting_predictions.ipynb`). Never
> dump raw `.ipynb` directly to stdout. Extract cell sources via `polite_http`:

```bash
uv run --with 'polite-http>=0.1.4' python3 -P -c "from polite_http import http_client; nb = http_client.HttpClient('https://raw.githubusercontent.com/', qps=5.0).fetch_json('google-deepmind/alphagenome/main/<colabs_path>.ipynb'); print('\n---\n'.join(''.join(c['source']) for c in nb['cells']))"
```

Guide (`docs/source/...`) and Colab notebook (repo root `...`) paths by task:

-   **Overview / install / FAQ**: Guides: `index.md`, `installation.md`,
    `getting_started.md`, `faqs.md`
-   **API index (`v2`, `v1`, `atlas`, `data`, `interpretation`, `viz`)**:
    Guides:
    `api/{index,models_v2,models_v1,atlas,data,interpretation,visualization}.md`
-   **Choosing a condition / ontology lookup**: Notebooks:
    `colabs/v2/choosing_a_condition.ipynb`
-   **Selecting a genomic interval / region**: Notebooks:
    `colabs/v2/selecting_a_genomic_region.ipynb`
-   **Predict tracks (interval / sequence)**: Notebooks:
    `colabs/v2/predict_interval.ipynb`
-   **Predict a variant (`REF` vs `ALT`)**: Notebooks:
    `colabs/v2/predict_variant.ipynb`
-   **Indels & alternate-track alignment**: Notebooks:
    `colabs/v2/working_with_indels.ipynb`
-   **Score a variant (single & batch)**: Guides: `variant_scoring.md`;
    Notebooks: `colabs/v2/score_variant.ipynb`
-   **Plotting predictions & multi-panel layouts**: Guides:
    `visualization_basics.md`; Notebooks: `colabs/v2/plotting_predictions.ipynb`
-   **Single-cell expression conditioning (`AnnData`)**: Notebooks:
    `colabs/v2/conditioning_on_single_cell_data.ipynb`
-   **Imputed vs. observed tracks**: Guides: `user_guides/imputation.md`;
    Notebooks: `colabs/v2/imputing_unmeasured_tracks.ipynb`
-   **Splicing variants & Sashimi junction arcs**: Notebooks:
    `colabs/v2/splicing_variant.ipynb`, `colabs/v1/deriving_PSI_values.ipynb`
-   **Multi-variant haplotypes (*cis* variants)**: Notebooks:
    `colabs/v2/haplotypes.ipynb`
-   ***In silico* mutagenesis (ISM)**: Notebooks: `colabs/v2/ISM.ipynb`
-   **Mouse (`mm10`) predictions**: Notebooks:
    `colabs/v2/mouse_predictions.ipynb`
-   **Key objects, metadata & v1 migration**: Guides:
    `exploring_model_metadata.md`, `user_guides/ag1_vs_ag2.md`; Notebooks:
    `colabs/v2/key_objects.ipynb`, `colabs/v1/quick_start.ipynb`
-   **End-to-end vignettes (*ETS2*, *TAL1*, *BCL11A*)**: Notebooks:
    `colabs/v2/{finemapping_ets2,tal1_oncogenic_mutations,enhancer_to_gene_bcl11a}.ipynb`

## AlphaGenome 1 (`models.v1`) Legacy Differences

```python
from alphagenome.data import genome
from alphagenome.models.v1 import dna_client as v1_dna_client
from alphagenome.models.v1 import variant_scorers as v1_variant_scorers

v1_client = v1_dna_client.create(api_key, timeout=30)
variant = genome.Variant.from_str('chr1:109274968:G>T')
interval = variant.reference_interval.resize(v1_dna_client.SEQUENCE_LENGTH_1MB)
scores = v1_client.score_variant(
    interval=interval,
    variant=variant,
    variant_scorers=[
        v1_variant_scorers.RECOMMENDED_VARIANT_SCORERS['DNASE'],
        v1_variant_scorers.RECOMMENDED_VARIANT_SCORERS['RNA_SEQ'],
    ],
    organism=v1_dna_client.Organism.HOMO_SAPIENS,
)
df = v1_variant_scorers.tidy_scores(scores, stringify_objects=True)
```

-   Use `v1` **only** when the user needs `OutputType.PROCAP` or explicitly
    requests AlphaGenome 1 (`v1`). For all other live predictions, scoring, and
    multi-tissue comparisons, default to `alphagenome.models.v2`.
-   Only `v1.predict_*` takes `ontology_terms=[...]` (or `None` for all
    tissues); `v1.score_variant` and `v1.score_interval` take **no**
    `ontology_terms` argument (all biosamples are scored; filter `tidy_scores()`
    on `'ontology_curie'`).
-   `v1` exposes `output_metadata(organism=...)` (not `supported_conditions()`)
    and omits `METHYLATION`, composite `UBERON_CL` CURIEs, and `imputation_mode`
    / `biosample_curie` columns in `tidy_scores()`.
-   `v1` `quantile_score` is **human-only** (calibrated on human gnomAD v3);
    mouse `v1` returns `raw_score` only, so never index `df['quantile_score']`
    unconditionally on mouse `v1` results.

## Cis-Haplotypes (`v2` & `v1`)

Neither `v2` nor `v1` accepts `list[genome.Variant]`. To evaluate multiple *cis*
variants jointly in one sequence context, fetch the intervening reference bases
across `chr:min_pos-max_end` via
`uv run scripts/ag_ref.py ref-seq 'chr1:109274968-109274970' --flank 0` (or
`alphagenome.io.fasta.FastaExtractor` for local FASTA), splice all *cis* edits
into a single merged `genome.Variant`, and pass that merged `genome.Variant` to
`predict_variant` or `score_variant` (see `colabs/v2/haplotypes.ipynb`).

## Mouse (`mm10` / `GRCm38.p6`, GENCODE `vM23`)

-   Pass `organism=dna_client.Organism.MUS_MUSCULUS` to
    `supported_conditions()`, `observed_metadata()`, `predict_*`, `score_*`, and
    `predict_interval_gradients` (`v2`), or `output_metadata()`, `predict_*`,
    and `score_*` (`v1`). All `scripts/ag_ref.py` subcommands accept
    `--organism mouse`.
-   AlphaGenome 2 mouse provides **720** supported conditions (including
    composite `UBERON_CL`: 388 observed `sc_atac`, 325 observed
    `sc_gene_expression`, 79 observed `rna_seq`, 69 observed `dnase`, 27
    observed `atac`; e.g., `UBERON:0002107` liver, `CL:0000765` erythroblast,
    `UBERON:0002037` cerebellum).
-   Mouse `v2` `methylation` has **0 observed** conditions (`460`
    `imputed_supported`, `260` `imputed_exploratory`); report `imputation_mode`
    explicitly.
-   **Human-only (unsupported for mouse)**: `cell_conditioning=` /
    `encode_cells()` / `SC_GENE_EXPRESSION_DENOISED` (`v2`),
    `PolyadenylationScorer` (`PA_QTL`, both `v1` and `v2`), `PROCAP` (`v1`, 0
    mouse tracks; removed in `v2`), and `v1` `quantile_score`.
-   **`get_recommended_scorers`**:
    `variant_scorers.get_recommended_scorers(dna_client.Organism.MUS_MUSCULUS)`
    returns the 21 mouse scorers directly (and pass
    `v1_dna_client.Organism.MUS_MUSCULUS` for `v1`).

## Official GCS Reference Assets

-   Human GENCODE v46 Feather (`318 MiB`):
    `https://storage.googleapis.com/alphagenome/reference/gencode/hg38/gencode.v46.annotation.gtf.gz.feather`
-   Mouse GENCODE vM23 Feather (`178 MiB`):
    `https://storage.googleapis.com/alphagenome/reference/gencode/mm10/gencode.vM23.annotation.gtf.gz.feather`
-   Human GRCh38 / Mouse `mm10` FASTA indices (**never** download full `.fa`
    files; use `scripts/ag_ref.py ref-seq --organism human|mouse` or
    `alphagenome.io.fasta.FastaExtractor` for local FASTA):
    -   `https://storage.googleapis.com/alphagenome/reference/gencode/hg38/GRCh38.p13.genome.fa.fai`
    -   `https://storage.googleapis.com/alphagenome/reference/gencode/mm10/GRCm38.p6.genome.fa.fai`
