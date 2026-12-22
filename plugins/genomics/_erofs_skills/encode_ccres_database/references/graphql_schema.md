# ENCODE SCREEN GraphQL API Schema Reference

This document outlines the queries and types available in the ENCODE SCREEN
GraphQL API (`https://factorbook.api.wenglab.org/graphql`), as used in the
`encode-database` skill.

## Core Queries

### `getcCREZScoresQuery`

Primary query for searching candidate cis-Regulatory Elements (cCREs) by
coordinates, accessions, or signal thresholds, and retrieving max and
per-biosample Z-scores (`cCRESCREENSearch` is deprecated upstream and returns
empty results).

**Arguments:**

-   `assembly` (String!): The genome assembly (e.g., `"grch38"`, `"mm10"`).
-   `coordinates` ([GenomicRangeInput]): List of `{chromosome, start, end}`
    objects.
-   `accession` ([String]): List of specific cCRE accessions.
-   `group` ([String]): Optional cCRE classification filter (e.g., `"PLS"`,
    `"dELS"`, `"CA-CTCF"`).
-   `rank_ctcf_start` / `rank_ctcf_end` (Float): Range filters for CTCF z-score.
-   `rank_dnase_start` / `rank_dnase_end` (Float): Range filters for DNase
    z-score.
-   `biosample_value` ([String]): Filter per-biosample `zscores` to matching
    biosample names (e.g., `["GM12878_ENCDO000AAK"]`).
-   `nearbygeneslimit` (Int): Maximum nearby genes to return per cCRE.
-   `limit` (Int): Maximum number of cCRE entries to return.

**Returns Fields:**

-   `accession`, `rdhs`, `ccre_group`, `chromosome`, `start`, `stop`
-   `ctcf_max_zscore`, `dnase_max_zscore`, `atac_max_zscore`,
    `h3k27ac_max_zscore`, `h3k4me3_max_zscore`
-   `nearestgenes { gene, distance }`
-   `zscores`: List of 10-element tuples `[experiment_accession, file_accession,
    assay, biosample_name, displayname, ontology, sample_type, life_stage,
    score, flag]`

### `ccREBiosampleQuery`

Retrieves biosample metadata.

**Arguments:**

-   `assembly` (String!)

**Returns Fields:**

-   `biosamples` (List):
    -   `name`, `ontology`, `lifeStage`, `sampleType`, `displayname`
    -   Experiment and file accessions for assays (DNase, H3K4me3, H3K27ac,
        CTCF, ATAC) via `experimentAccession(assay: String!)`
    -   Note: `cCREZScores` on `biosamples` returns empty upstream; use
        `scripts/screen_api.py details` (which joins `getcCREZScoresQuery`
        `zscores` onto each biosample's `cCREZScores` array).

### `cCREQuery`

Retrieves structural metadata for specific cCREs.

**Arguments:**

-   `assembly` (String!)
-   `accession` ([String!])
-   `coordinates` ([GenomicRangeInput!])
-   `limit` (Int)

**Returns Fields:**

-   `accession`, `rDHS`, `group`, `coordinates { chromosome, start, end }`
-   `nearby_genes(limit: Int) { intersecting_genes { id, name, strand,`
    `gene_type, coordinates { chromosome, start, end } } }`
-   Note: `maxZ` returns `null` upstream; query `getcCREZScoresQuery` for max
    assay Z-scores.

### `gene` / `snpQuery`

Retrieves nearby genes and SNPs.

**`gene` Arguments:** `chromosome`, `start`, `end`, `assembly`
**`snpQuery` Arguments:** `coordinates`, `assembly`, `common`

**Returns Fields:** Coordinates, transcripts, names, etc.

### `orthologQuery`

Retrieves orthologous cCREs in another assembly.

**Arguments:**

-   `assembly` (String)
-   `accession` ([String])

**Returns Fields:**

-   `assembly`, `accession`, `ortholog { stop, start, chromosome, accession }`

### `linkedGenesQuery`

Retrieves linked genes (e.g., via HiC, eQTLs, CRISPR).

**Arguments:**

-   `assembly` (String!)
-   `accession` ([String]!)

**Returns Fields:**

-   `gene`, `method`, `effectsize`, `assay`, `celltype`, `score`, `p_val`, etc.

### `entexQuery` / `entexActiveAnnotationsQuery`

Retrieves ENTEx data.

**`entexQuery` Arguments:** `accession` (String!)
**`entexActiveAnnotationsQuery` Arguments:** `coordinates` (GenomicRangeInput!)
**Returns Fields:**: Tissue, assay score, hap counts, allele ratio, p-values.

### `gene`

Resolves a gene name to its Ensembl ID and coordinates.

**Arguments:**

-   `assembly` (String!): The genome assembly (e.g., "grch38").
-   `name` ([String!]): List of gene symbols to look up.

**Returns Fields:**

-   `name`, `id` (Ensembl gene ID), `coordinates { start, chromosome, end }`

### `gene_quantification`

Retrieves per-experiment gene expression quantification data.

**Arguments:**

-   `assembly` (String!): The genome assembly.
-   `gene_id_prefix` ([String]): Ensembl gene ID prefixes to filter by.
-   `sortByTpm` (Boolean): If true, results are sorted by TPM descending.
-   `limit` (Int): Maximum number of results to return.

**Returns Fields:**

-   `experiment_accession`, `file_accession`, `tpm`, `fpkm`, `len`,
    `effective_len`, `expected_count`, `pme_tpm`, `pme_fpkm`

### `gene_dataset`

Retrieves biosample metadata for RNA-seq experiments.

**Arguments:**

-   `accession` ([String]): Filter by experiment accession(s).
-   `tissue`, `biosample`, `biosample_type`, `cell_compartment`,
    `assay_term_name` ([String]): Optional biosample filters.
-   `processed_assembly` (String): Assembly filter (e.g., "GRCh38").

**Returns Fields:**

-   `accession`, `biosample`, `tissue`, `biosample_type`, `cell_compartment`,
    `assay_term_name`

### GWAS Queries

Queries for Genome-Wide Association Studies data.

**`getAllGwasStudies`:** Returns study name, author, pubmed ID.
**`getSNPsforGWASStudies(study: [String!]!)`:** Returns SNPs, ldblocks, rsquare,
coordinates. **`getGWASCtEnrichmentQuery(study: String!)`:** Returns celltype
enrichment data (fc, fdr, pvalue).

## Notes

**Pagination / Limits:** If a query is too large, it may return an error. Split
the request coordinates or accessions into smaller chunks. **Composability:**
Multiple queries can be batched in a single request, but it's often more
efficient to use the provided python script abstractions unless a highly
specific custom GraphQL query is required.
