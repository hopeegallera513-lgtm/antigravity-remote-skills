# AlphaGenome 2 API Quick Reference

Exact column schemas, container attributes, and portable patterns for
`alphagenome>=2.1.0` so scripts work on the first run without live
introspection.

## Exact `v2` DataFrame Column Schemas

AlphaGenome 2 never uses the legacy `v1` `'ontology_curie'` column. Reference
condition tables use `'condition'`; track metadata and tidy score tables use
`'biosample_curie'`.

-   **`client.supported_conditions(organism=...)`**:
    -   Identity columns: `'condition'` (string CURIE, e.g.
        `'UBERON:0000178_CL:0001054'`; **not** `'ontology_curie'` or
        `'biosample_curie'`), `'biosample_type'` (lowercased enum, e.g.
        `'tissue'`, `'primary_cell'`, `'cell_line'`), `'biosample_name'`.
    -   Modality columns (lowercase): `'atac'`, `'cage'`, `'dnase'`,
        `'rna_seq'`, `'chip_histone'`, `'chip_tf'`, `'splice_sites'`,
        `'splice_site_usage'`, `'splice_junctions'`, `'contact_maps'`,
        `'sc_atac'`, `'sc_gene_expression'`, `'methylation'`. Each cell holds
        `'observed'`, `'imputed_supported'`, or `'imputed_exploratory'` (best
        mode across tracks for that modality).
-   **`client.observed_metadata(organism=...).concatenate()`**:
    -   Core columns: `'name'`, `'strand'` (`'+'`, `'-'`, `'.'`; absent on
        `splice_junctions`, so `NaN` after `concatenate()`), `'biosample_curie'`
        (**not** `'ontology_curie'` or `'condition'`), `'imputation_mode'`,
        `'biosample_type'`, `'biosample_name'`, plus `'output_type'` added by
        `concatenate()` (emits string enum names like `'ATAC'` and `'RNA_SEQ'`;
        directly Parquet-safe).
    -   Optional columns (present when populated): `'biosample_life_stage'`,
        `'Assay title'` (capital `A` and space), `'data_source'`,
        `'histone_mark'`, `'transcription_factor'`, `'splice_site_type'`,
        `'suspension_type'`, `'genetically_modified'`, `'endedness'`,
        `'cellxgene_dataset_id'`, `'paper_doi'`, `'data_pipeline'`.
-   **`variant_scorers.tidy_scores(scores, ...)`**:
    -   Renames `obs['strand']` → `'gene_strand'`, `var['name']` →
        `'track_name'`, `var['strand']` → `'track_strand'`, and strips
        `.version` suffixes from `'gene_id'`. Returns `None` if all inputs are
        empty.
    -   Core columns: `'variant_id'` (variant scorers only) and
        `'scored_interval'` (`genome.Variant` / `genome.Interval` objects by
        default; pass `stringify_objects=True` for strings before
        `.to_parquet()` or `.groupby(...)`), `'gene_id'`, `'gene_name'`,
        `'gene_type'`, `'gene_strand'`, `'junction_Start'`, `'junction_End'`
        (capital `S`/`E`), optional `'cpg_position'` (CpG scorers),
        `'output_type'` (string enum `.name`, e.g. `'RNA_SEQ'`;
        `PolyadenylationScorer` also reports `'RNA_SEQ'`), `'variant_scorer'`
        (or `'interval_scorer'`, string), `'track_name'`, `'track_strand'`,
        `'imputation_mode'`, followed by `'raw_score'` last (no
        `'quantile_score'` in `v2`).
    -   Extended track metadata (included by default via
        `include_extended_metadata=True`): `'biosample_curie'` (**not**
        `'ontology_curie'` or `'condition'`), `'biosample_type'`,
        `'biosample_name'`, plus any populated optional columns listed under
        `observed_metadata()` above.

## Output Containers (Frozen Dataclasses)

All four containers below are `@dataclasses.dataclass(frozen=True)`. Direct
attribute assignment (e.g. `tdata.metadata = new_df`) raises
`FrozenInstanceError`; update fields with `dataclasses.replace(obj, ...)` (or
`.with_name_suffix(suffix)` / `.with_metadata_column(name, value)`).

-   **`TrackData`** (`atac`, `cage`, `dnase`, `rna_seq`, `chip_histone`,
    `chip_tf`, `splice_sites`, `splice_site_usage`, `contact_maps`, `sc_atac`,
    `methylation`):
    -   Fields: `.values` (`(positional_bins, num_tracks)` or
        `(N, N, num_tracks)`), `.metadata` (`DataFrame` requiring `'name'` and
        `'strand'`), `.resolution` (`int`, default `1`), `.interval`
        (`Interval | None`), `.uns`.
    -   Properties, slicing & indels: `.width` (`values.shape[0] * resolution`),
        `.num_tracks`, `.names`, `.strands`, `.positional_axes`;
        `.align_alternate(variant)` (1-bp tracks only; call before
        `slice_by_interval()` / `reverse_complement()`),
        `.slice_by_interval(interval, match_resolution=False)`,
        `.slice_by_positions(start, end)`, `.resize(width)`.
    -   Filtering: `.filter_tracks(mask)` (boolean array or `pandas.Series`),
        `.filter_to_observed()`, `.filter_to_positive_strand()`,
        `.filter_to_negative_strand()`, `.filter_to_unstranded()`.
-   **`GeneExpressionData`** (`sc_gene_expression`,
    `sc_gene_expression_denoised`):
    -   Fields: `.values` (`(num_genes, num_tracks)`), **`.gene_metadata`**
        (`'gene_id'`, `'Chromosome'`, `'Start'`, `'End'`, optional `'strand'`,
        `'gene_name'`, `'gene_type'`), **`.track_metadata`** (same columns as
        `TrackData.metadata`), `.interval`.
    -   **No `.metadata` and no `.resolution`**: Branch on container type when
        iterating over `Output` fields.
    -   Properties & slicing: `.num_tracks`, `.names`, `.strands` (track strands
        from `track_metadata['strand']`). `.slice_by_interval(interval)` takes
        **no `match_resolution` kwarg**.
    -   Filtering: index genes with `gdata[gene_idx]` or
        `gdata[gene_idx, track_idx]`, or filter gene rows by strand with
        `.filter_genes_by_strand(strand)` (whereas
        `.filter_to_positive_strand()` filters track columns, not gene rows).
        Also `.filter_tracks(mask)` (boolean array or `pandas.Series`),
        `.filter_to_observed()`, `.filter_to_protein_coding()`, `.to_anndata()`.
-   **`JunctionData`** (`splice_junctions`):
    -   Fields: `.junctions` (`np.ndarray` of junctions), `.values`
        (`(num_junctions, num_tracks)`), `.metadata` (`DataFrame` requiring
        `'name'`; **no `'strand'` column** in `v2` because each track holds both
        strands), `.interval`, `.uns`.
    -   Properties, slicing & arithmetic: `.num_tracks`, `.names`,
        **`.strands`** (per-junction array
        `[j.strand for j in jdata.junctions]`, **not** `metadata['strand']`),
        `.possible_strands`. No `slice_by_interval()`; use
        **`.intersect_with_interval(interval)`** (keeps original `.interval`).
        Supports `alt - ref` (`__sub__`) and `__add__` across junction unions
        (`normalize_values()` raises `ValueError` on negative values and
        `plot_components.Sashimi` only renders `k >= 0`, so inspect `.values`
        directly or plot gains and `abs` losses separately).
    -   Filtering: `.filter_to_strand('+')` / `.filter_to_strand('-')`,
        `.filter_to_positive_strand()`, `.filter_to_negative_strand()`,
        `.filter_tracks(mask)` (boolean array or `pandas.Series`),
        `.filter_to_observed()`, `.filter_by_name(name)`.
-   **`Output`** (`predict_interval`, `predict_sequence`, and
    `VariantOutput.reference` / `.alternate`):
    -   Holds one attribute per modality (`None` when unrequested).
    -   **No `Output.slice_by_interval()`**: Slice each non-`None` modality
        field directly (using `.intersect_with_interval()` for
        `splice_junctions`).
    -   Methods & arithmetic: `alt - ref` (`__sub__`) and `__add__` (covering
        tracks, expression, and `splice_junctions`), `.get(output_type)`,
        `.map_over_outputs(fn)` (skips `splice_junctions` and
        `cell_embeddings`), `.filter_to_observed()`,
        `.filter_to_strand(strand)`, `.filter_output_type(output_types)`,
        `.resize(width)`.

## ISM Unpacking

`score_ism_variants()` returns `list[list[AnnData]]` (one inner list per
variant, in `variant_scorers` order), with `adata.uns['variant_scorer']`
attached automatically for `tidy_scores()`:

```python
from alphagenome.models.v2 import variant_scorers

ism_df = variant_scorers.tidy_scores(ism_scores, stringify_objects=True)
```

Each `adata` also stores `adata.uns['variant']` (`genome.Variant`),
`adata.uns['interval']` (`genome.Interval`), and `adata.X` with shape
`(n_obs, n_tracks)`.

## Parquet Serialization

-   **`observed_metadata().concatenate()`**: `'output_type'` emits string names
    (`'ATAC'`, `'RNA_SEQ'`, etc.), so the DataFrame writes directly:

    ```python
    meta_df = client.observed_metadata().concatenate()
    meta_df.to_parquet('observed_metadata.parquet', index=False)
    ```

-   **`tidy_scores()`**: Pass `stringify_objects=True` so `'variant_id'` and
    `'scored_interval'` are plain strings ready for `.to_parquet()` or
    `.groupby(...)`:

    ```python
    df = variant_scorers.tidy_scores(scores, stringify_objects=True)
    df.to_parquet('scores.parquet', index=False)
    ```

## Introspecting Generated Dataclasses

Avoid `inspect.getsource()` on synthesized `@dataclasses.dataclass` methods such
as `__init__` or `__repr__` (it raises `OSError: could not get source code`
because Python compiles them dynamically). Use `inspect.signature(cls)`,
`dataclasses.fields(cls)`, `help(cls)`, or `inspect.getsource(cls)` on the class
itself.
