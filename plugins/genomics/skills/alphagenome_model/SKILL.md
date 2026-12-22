---
name: alphagenome-model
description: >-
  Use when running live DNA sequence predictions, variant or interval scoring,
  track plotting, in silico mutagenesis (ISM), single-cell expression
  conditioning, input-gradient attribution, or GENCODE/condition lookups in
  human (GRCh38) or mouse (mm10) with the alphagenome Python SDK (v2 default,
  v1 legacy). Don't use for ClinVar pathogenicity, empirical GTEx eQTLs,
  precomputed Atlas AVI / batch VCF scans, or Atlas website deep links.
metadata:
  publisher: google
---

# AlphaGenome Models (`alphagenome` Python SDK)

Write short, self-contained Python scripts against the official `alphagenome`
SDK (`>=2.1.0`, Apache-2.0) and run them via `uv run`. Use `scripts/ag_ref.py`
for read-only lookups, and load `references/*.md` on demand for docs, `v1`,
plotting, or single-cell details.

## Prerequisites


1.  **`uv`**: Read the `uv` skill to ensure `uv` is installed and on `PATH`.
2.  **User Notification, Research Use Only & Clinical Safety**: If
    `.licenses/alphagenome_model_LICENSE.txt` is missing in the workspace root,
    (1) prominently notify the user that AlphaGenome outputs are for
    **non-commercial research use only** (https://alphagenome.google/terms; not
    for training other ML models; GENCODE:
    https://www.ebi.ac.uk/about/terms-of-use), and (2) once
    `ALPHAGENOME_API_KEY` is present, create it with the notice and timestamp.
    State in the final response that `alphagenome-model` (AlphaGenome 2 or 1)
    was used, and enforce clinical safety: (a) **no medical advice or clinical
    diagnosis**, (b) **strict molecular and functional framing**, and (c) **no
    diagnostic leaps** to disease causation, penetrance, or prognosis.
3.  **`ALPHAGENOME_API_KEY`**: Verify safely via `credentials` before any RPC
    (`[ -n "${ALPHAGENOME_API_KEY:-}" ] || grep -sq "^ALPHAGENOME_API_KEY=" ~/.env`;
    **never** echo the key or `cat ~/.env`). If missing, still include the
    non-commercial notice (https://alphagenome.google/terms) when stopping to
    prompt the user (per `credentials`) to register at
    https://alphagenome.google/api.
4.  **Routing**:
    -   **`alphagenome.models.v2` (default)**: All live predictions, variant or
        interval scoring, single-cell conditioning, methylation, E2G gradients,
        and imputation (`condition=` or `cell_conditioning=`).
    -   **`alphagenome.models.v1` (legacy only)**: **Only** when the user needs
        `PROCAP` or explicitly requests AlphaGenome 1 / `v1` (`quantile_score`;
        see [references/docs_and_v1.md](references/docs_and_v1.md)).
    -   **`alphagenome-variant-impact-score`**: Precomputed GRCh38 SNV AVI
        scores, batch VCFs, and saturation scans.
    -   **`alphagenome-atlas-website-links`**: Atlas web UI deep-link URLs.
    -   **`clinvar-database` / `gtex-database`**: Clinical assertions and
        empirical eQTLs (never treat predictions as diagnoses or eQTLs).


## Core Rules

-   **Use `uv run`, not bare `python3`**: Run PEP 723 scripts with
    `uv run script.py` (wheels stay cached locally). Bare `python3` may lack
    `pandas`, `pyarrow`, and `alphagenome`; run one-liners with
    `uv run --with pandas python3 -P -c "..."` (or stdlib `csv`/`json`).
-   **Keep scripts focused & minimize RPCs**: Combine loading, scoring, and
    inspection into 1-2 scripts; batch `variant_scorers` (up to `23`) into one
    `score_variant` call (5× SDK retries). Plot (`matplotlib.use('Agg')` before
    `pyplot`/`plot_components`; `facecolor='white', transparent=False`) or run
    ISM **only** when needed; save raw data first so plot tweaks skip RPCs.
-   **Inspect installed docstrings before scraping HTML**: Run
    `uv run --with 'alphagenome>=2.1.0' python3 -P -c "import inspect, ..."`
    (`-P` avoids local shadowing) **before** live-RPC scripts, not inside them.
-   **Self-contained outputs**: Save tables to `.csv`/`.parquet`
    (`analysis_<chr>_<pos>_<ref>_<alt>/` for multi-variant runs; write directly
    to any user-requested filename), quote exact numbers, and report null
    results honestly instead of over-calling background noise.

## Read-Only Reconnaissance Helper (`scripts/ag_ref.py`)

All subcommands accept `--organism human|mouse` and `--output PATH` (**not** a
wrapper for `predict_*`, `score_*`, `encode_cells`, gradients, or plotting):

```bash
uv run scripts/ag_ref.py ref-seq 'chr2:219243701:C>T' --organism human --flank 20
uv run scripts/ag_ref.py ref-seq 'chr1:109274968-109274970' --flank 0
uv run scripts/ag_ref.py gene MYC TP53 --organism human --exons
uv run scripts/ag_ref.py gene --interval 'chr17:7668402-7687550' --protein-coding  # 1-based inclusive
uv run scripts/ag_ref.py gtf-path --organism human  # cached GENCODE .feather path
uv run scripts/ag_ref.py conditions --query monocyte --modality rna_seq --mode observed
```

## Quick Start (PEP 723, AlphaGenome 2)

```python
# /// script
# requires-python = ">=3.11"
# dependencies = ["alphagenome>=2.1.0", "grpcio", "pandas", "polite-http>=0.1.4", "python-dotenv", "pyarrow"]
# ///
import os
from alphagenome.data import genome
from alphagenome.models.v2 import dna_client, variant_scorers
import dotenv

dotenv.load_dotenv(os.path.expanduser('~/.env'))
client = dna_client.create(os.environ['ALPHAGENOME_API_KEY'], timeout=30)

variant = genome.Variant.from_str('chr2:219243701:C>T')  # 1-based GRCh38
interval = variant.reference_interval.resize(dna_client.SEQUENCE_LENGTH_1MB)
scores = client.score_variant(
    interval=interval,
    variant=variant,
    condition='UBERON:0000178_CL:0001054',  # blood CD14-positive monocyte
    variant_scorers=[variant_scorers.RECOMMENDED_VARIANT_SCORERS['RNA_SEQ']],
)
df = variant_scorers.tidy_scores(scores, stringify_objects=True)
```

## Core Imports & Key `v2` Methods

`alphagenome.models.v2` and `alphagenome.models.v1` have empty `__init__.py`
files; always import submodules explicitly (never `alphagenome.viz` or
`alphagenome.models.v2.visualization`):

```python
from alphagenome.data import gene_annotation, genome, junction_data, track_data, transcript
from alphagenome.models.v2 import dna_client, dna_output, interval_scorers, model_condition, variant_scorers
from alphagenome.visualization import plot_components  # call matplotlib.use('Agg') first
```

-   **`OutputType` enums (never bare strings)**: `predict_interval`,
    `predict_sequence`, and `predict_variant` require **keyword-only**
    `requested_outputs=[dna_client.OutputType.RNA_SEQ, ...]`.
-   **`v2.DnaClient` methods** (`organism=dna_client.Organism.MUS_MUSCULUS` for
    mouse `mm10`, default `HOMO_SAPIENS`): `predict_interval[_s]`,
    `predict_sequence[_s]`, `predict_variant[_s]` (`.reference`/`.alternate`
    `Output`; on indels align 1-bp `alternate` tracks back to reference
    coordinates via `TrackData.align_alternate(variant)` before slicing or
    `reverse_complement()`; diff tracks or junctions via
    `alternate - reference`), `score_interval` (`GeneMaskScorer` default
    `width=200_001`, `[501, 2001, 10_001, 100_001, 200_001]`,
    `IntervalAggregationType.MEAN`/`SUM`; tidy via
    `variant_scorers.tidy_scores`), `score_variant[_s]`,
    `score_ism_variants(..., *, interval_variant=None)`,
    `predict_interval_gradients[_batch]` (`100KB`/`1MB`; `RNA_SEQ`,
    `SC_GENE_EXPRESSION[_DENOISED]`; E2G via
    `alphagenome.interpretation.enhancer_scoring`), `encode_cells`,
    `observed_metadata().concatenate()`, `supported_conditions()`.
-   **Data objects**: `genome.Interval(chromosome, start, end, strand=...)`
    (`.width`),
    `genome.Variant(chromosome, position, reference_bases, alternate_bases)`,
    `out` fields (`out.rna_seq`, `out.dnase`, `out.atac`, `out.cage`,
    `out.chip_histone`, `out.chip_tf`, `out.splice_sites`,
    `out.splice_site_usage`, `out.splice_junctions`, `out.contact_maps`,
    `out.sc_gene_expression`, `out.sc_atac`, `out.sc_gene_expression_denoised`,
    `out.methylation`), `out.filter_to_observed()`, `TrackData.names`,
    `JunctionData.strands` (per-junction; `.metadata` has no `strand` column,
    use `filter_to_strand('+')`), and
    `model_condition.from_str('UBERON:0000178_CL:0001054')` (or `condition=`).

## Essential Biology & API Gotchas

-   **Coordinates & `REF` checks**: `Variant` is 1-based (`chr:pos:ref>alt`);
    `Interval`/GENCODE `.feather` is **0-based `[Start, End)`** (`Start+1` for
    1-based spans; `-` strand TSS is `End`). Verify `REF` via
    `scripts/ag_ref.py ref-seq`; if `ref_match=False`, **STOP** before RPCs or
    writes. Take `tss_1b` from `scripts/ag_ref.py gene`'s `canonical_tx` line
    (not the gene line) and compute TSS distances from it. Disambiguate PAR
    genes by `gene_id`; clamp telomere `interval.start >= 0`.
-   **Conditions & provenance (`v2`)**: Query `supported_conditions()` (or
    `scripts/ag_ref.py conditions`) and choose an **`observed`** condition for
    the target modality (single-cell assays often need composite `UBERON_CL`
    CURIEs). Batch `score_variants`/`predict_variants` do not broadcast scalars;
    pass equal-length lists (`intervals=[iv] * n`, `variants=[v] * n`,
    `conditions=[c] * n`). Report `imputation_mode` per track; corroborate
    `imputed_exploratory` findings in an `observed` condition when available.
-   **Single-cell conditioning (`v2`)**: Max `256`
    (`dna_client.MAX_CONDITIONING_CELLS`) human cells with **raw non-negative
    integer UMI counts** in `adata.X`, Ensembl IDs in `adata.var_names`, and
    `cell_condition_name=`. Check
    `np.all(np.isfinite(x)) and np.all(x >= 0) and np.all(x == np.trunc(x))`
    **before** calling `encode_cells`; if fractional, negative, or normalized,
    **STOP** without calling `encode_cells` or writing outputs (never
    round/clip/cast). `SC_GENE_EXPRESSION_DENOISED` requires
    `cell_conditioning=`.
-   **Scorers & mandatory splicing check**: Signed (`ALT - REF`): `RNA_SEQ`,
    `SC_GENE_EXPRESSION[_DENOISED]`, `CAGE`, `PROCAP` (v1), `DNASE`, `ATAC`,
    `SC_ATAC`, `CHIP_*`, `METHYLATION` (v2). Unsigned (`>= 0`): `SPLICE_*`,
    `POLYADENYLATION` (human only; `tidy_scores()` sets
    `output_type == 'RNA_SEQ'`, filter by `'variant_scorer'`), `CONTACT_MAPS`,
    `*_ACTIVE`. **Never infer splicing direction** from unsigned scores or
    `RNA_SEQ` LFC sign alone; inspect `ALT - REF` from `predict_variant`
    (`splice_junctions`, `splice_sites`, `splice_site_usage`). AlphaGenome 2
    returns `raw_score` only (no `quantile_score`).
-   **Remaining SDK traps**: `interval.width` must be a power of 2
    (`SEQUENCE_LENGTH_{16KB,100KB,500KB,1MB}`); `TrackData.slice_by_interval`
    requires width divisible by `.resolution` (or `match_resolution=True`),
    whereas `GeneExpressionData.slice_by_interval(iv)` takes no
    `match_resolution`. `score_ism_variants` rejects `SpliceJunctionScorer` (use
    `SPLICE_SITES` or `SPLICE_SITE_USAGE`). Pass `stringify_objects=True` to
    `tidy_scores()` before `.to_parquet()` or `groupby()`. For schemas and
    containers, see [references/api_quickref.md](references/api_quickref.md).
-   **ISM, motifs & blind spots**: For *de novo* motifs, run ISM on **`ALT`
    background** (`interval_variant=variant`) across both `+`/`-` DNA strands.
    AlphaGenome does **not** directly model *trans* defects, small
    non-polyadenylated RNAs (snRNAs, snoRNAs, miRNAs), RNA secondary structure,
    5'-UTR uORFs / translation, or coding protein folding.

## On-Demand References

-   [references/api_quickref.md](references/api_quickref.md): `v2` column
    schemas, frozen container guide, ISM & Parquet serialization.
-   [references/docs_and_v1.md](references/docs_and_v1.md): Docs & Colab URLs,
    `.ipynb` extractor, legacy `v1`, cis-haplotypes, and mouse (`mm10`).
-   [references/plotting_and_sc.md](references/plotting_and_sc.md):
    `plot_components.plot()`/`Sashimi`/`EnhancerArcs`, E2G (`enhancer_scoring`),
    `contact_maps`, `TranscriptExtractor`, single-cell.
