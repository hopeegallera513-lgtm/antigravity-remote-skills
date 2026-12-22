# Plotting, Track Slicing, Transcripts & Single-Cell Conditioning

## `plot_components` Exact Signatures & Common Kwargs

```python
import matplotlib
matplotlib.use('Agg')  # before pyplot or plot_components on headless/uv runtimes
from alphagenome.visualization import plot_components
```

-   **Headless / `uv` backend (`_tkinter.TclError`)**: `uv`-managed standalone
    Python builds omit Tcl/Tk, and `plot_components` imports `matplotlib.pyplot`
    at module load time. Always call `matplotlib.use('Agg')` **before**
    importing `matplotlib.pyplot` or `plot_components` (or run with
    `MPLBACKEND=Agg uv run ...`).
-   **`plot_components.plot(...)`**:

    ```python
    fig = plot_components.plot(
        components=[...],
        interval=plot_interval,
        fig_width=20,
        fig_height_scale=1.0,
        title='...',
        annotations=[plot_components.VariantAnnotation([variant])],
        hspace=0.3,
    )
    fig.savefig('plot.png', facecolor='white', transparent=False, dpi=150)
    ```

    Note: `plot()` accepts `fig_width` and `fig_height_scale` (**not**
    `fig_height`). Always pass panel objects inside **`components=[...]`**
    (`Tracks`, `OverlaidTracks`, `GeneExpression`, `OverlaidGeneExpression`,
    `Sashimi`, `ContactMaps`, `ContactMapsDiff`, `TranscriptAnnotation`,
    `SeqLogo`, `EnhancerArcs`) and overlay markers inside
    **`annotations=[...]`** (`VariantAnnotation`, `IntervalAnnotation`). Passing
    a `VariantAnnotation` inside `components` raises `TypeError` or
    `AttributeError: 'VariantAnnotation' object has no attribute 'num_axes'`.
-   **Component height kwargs & rendering**:

    -   Multi-track components (`Tracks`, `OverlaidTracks`, `GeneExpression`,
        `OverlaidGeneExpression`, `ContactMaps`, `ContactMapsDiff`) accept
        **`track_height=`** — passing `fig_height=` leaks into matplotlib
        `**kwargs` and fails in `Line2D.set()`.
    -   `Sashimi` (per track/strand panel) and single-panel components
        (`TranscriptAnnotation`, `SeqLogo`, `EnhancerArcs`,
        `FeatureContribution`, `ScoreBar`) accept **`fig_height=`**.
    -   Components render through `plot_components.plot(...)` (their internal
        hook is `plot_ax`, not `.plot`).
-   **`plot_components.Sashimi(...)`**:

    ```python
    plot_components.Sashimi(
        junction_track=out.splice_junctions,
        fig_height=1.5,
        filter_threshold=None,  # defaults to 5% of max; NOT count_threshold
        annotate_counts=True,
        normalize_values=True,
        interval_contained=True,
    )
    ```

## `TrackData` Shapes & `TranscriptExtractor`

-   **1D vs. 2D (`contact_maps`) tracks**: `TrackData.values` has shape
    `(seq_len, n_tracks)` for 1D assays (slice `[:, i]` for matplotlib) and
    `(N, N, n_tracks)` for `contact_maps` (slice `[..., i]`, or plot diffs via
    `plot_components.ContactMapsDiff(var_out.alternate.contact_maps -
    var_out.reference.contact_maps)`).
-   **`TranscriptExtractor` GTF path & column projection**: Get the cached
    GENCODE `.feather` path via
    `uv run scripts/ag_ref.py gtf-path --organism human` (or `mouse`; downloads
    if missing—never glob the cache directory, where human and mouse files can
    coexist). When loading it with `pd.read_feather(path, columns=...)`, include
    `'Frame'` and `'transcript_type'` alongside core columns: `['Chromosome',
    'Start', 'End', 'Strand', 'Feature', 'Frame', 'gene_name', 'gene_id',
    'gene_type', 'transcript_id', 'transcript_type', 'tag']` (required by
    `transcript.TranscriptExtractor(gtf_df).extract(interval)` and
    `gene_annotation.filter_protein_coding`).

## Single-Cell Expression Conditioning (`v2`)

```python
import anndata
import numpy as np
import scipy.sparse as sp

adata = anndata.read_h5ad('cells.h5ad')
x = adata.X.data if sp.issparse(adata.X) else np.asarray(adata.X)
if not (np.all(np.isfinite(x)) and np.all(x >= 0) and np.all(x == np.trunc(x))):
  raise ValueError('adata.X must contain finite non-negative raw integer UMI counts.')

embeddings = client.encode_cells(adata)  # up to 1000 cells/request
# Pass up to dna_client.MAX_CONDITIONING_CELLS (256) cells when conditioning:
scores = client.score_variant(
    interval=interval,
    variant=variant,
    cell_conditioning=adata[:256],
    cell_condition_name='my_cell_state',
    variant_scorers=[
        variant_scorers.RECOMMENDED_VARIANT_SCORERS['SC_GENE_EXPRESSION_DENOISED'],
    ],
)
```

-   `SC_GENE_EXPRESSION_DENOISED` returns 2 assay-denoised `+`/`-` CPM tracks
    and works **only** with `cell_conditioning=` (never with reference
    `condition=`).
-   `adata.var_names` must hold human Ensembl gene IDs (`ENSG...`, optional
    `.version` suffix is stripped automatically).

## Enhancer-to-Gene (E2G) Scoring & Arcs

```python
from alphagenome.interpretation import enhancer_scoring
from alphagenome.models.v2 import dna_client
from alphagenome.visualization import plot_components

grads = client.predict_interval_gradients_batch(
    gene_ids='ENSG00000119866',  # single gene_id broadcasts across conditions
    requested_output=dna_client.OutputType.SC_GENE_EXPRESSION,
    sequence_length=dna_client.SEQUENCE_LENGTH_1MB,
    conditions=['UBERON:0002371_CL:0000765', 'UBERON:0002371_CL:0000788'],
)
atac_outputs = client.predict_intervals(
    intervals=[g.interval for g in grads],
    conditions=['UBERON:0002371_CL:0000765', 'UBERON:0002371_CL:0000788'],
    requested_outputs=[dna_client.OutputType.SC_ATAC],
)
enhancers_df = enhancer_scoring.get_active_enhancers(
    grads, gtf=gtf, accessibility_outputs=atac_outputs
)
consensus_df = enhancer_scoring.assign_consensus_enhancers(enhancers_df)
# Score arbitrary candidate intervals directly (works for human or mouse):
# candidate_df = enhancer_scoring.score_enhancers(grads[0], candidate_intervals)
# Plot per-biosample E2G arcs + 1-bp gradient track:
grad_track = grads[0].to_track_data()  # signed=False -> |sum_b grad*input|
arcs = plot_components.EnhancerArcs(
    enhancers_df[enhancers_df['biosample_name'] == grads[0].biosample_name],
    ylabel='E2G',
    fig_height=0.9,
)
```

-   Each `dna_output.InputGradientsOutput` in `grads` has fields `gradients`
    (`[sequence_length, 4]`), `interval`, `scalar_score`, `target_gene`,
    `track_metadata`, and `output_type` (the request kwarg is
    `requested_output=`, but the result field is `output_type`), plus properties
    `gene_id`, `gene_name`, and `biosample_name`.
-   `gradient_score_threshold='auto'` uses `DEFAULT_GRADIENT_SCORE_THRESHOLDS`
    (`0.0012` for `SC_GENE_EXPRESSION`, `0.0017` for `RNA_SEQ`); pass a numeric
    float for `SC_GENE_EXPRESSION_DENOISED`.
-   To call active enhancers from gradients without accessibility tracks, pass
    `accessibility_outputs=None, atac_score_threshold=None`.
-   `get_active_enhancers` requires `MANE_Select` transcripts in `gtf` (human
    GENCODE v46); for mouse (`mm10`) or user-defined regions, use
    `enhancer_scoring.tile_interval` + `enhancer_scoring.score_enhancers`
    directly.
-   `plot_components.EnhancerArcs(links, tss=None, *, upward=True,
    fig_height=1.0, ylabel='', **kwargs)` expects a single-biosample slice of
    `enhancers_df` (`start`, `end`, `tss`, `gradient_score`; optional `cmap`,
    `vmin`, `vmax`, `alpha_range`, `linewidth_range`).
