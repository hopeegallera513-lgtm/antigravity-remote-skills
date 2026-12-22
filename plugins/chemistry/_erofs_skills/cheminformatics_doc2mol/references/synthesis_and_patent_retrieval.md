# 03. Synthesis Procedures, Patent Family Retrieval, & Full-Text Curation Guide

## Overview

Extraction of chemical synthesis procedures from experimental paragraphs,
characterization data verification, zero-auth patent family & full-text HTML
table retrieval (`patent_fetcher.py`), and multi-parameter bioactivity curation.

--------------------------------------------------------------------------------

## 1. Patent Retrieval Modes: Exhaustive Series Curation vs. Targeted `--example` Lookup (`patent_fetcher.py`)

-   **Exhaustive Series Curation (Default Mode)**: When curating an entire
    medicinal chemistry series, leave `--limit` unset (`None`, the default) on
    `scripts/patent_fetcher.py --patent-id <ID>`. Patent databases index
    synthetic intermediates before exemplified active products, and large
    pharmaceutical patents frequently contain thousands of structures. Allowing
    multi-page API pagination and nomenclature resolution passes to finish
    prevents truncating late-stage exemplified leads.
-   **Targeted Single-Patent Example Extraction (`--example`)**: When you only
    need specific `Example`, `Preparation`, or `Intermediate` procedures from a
    known patent (such as resolving cross-patent synthesis references like
    *"prepared according to Example 20 of US..."*), pass `--example` (such as
    `scripts/patent_fetcher.py --patent-id <ID> --example 20 --output-json
    /tmp/example20.json` or `--example "Example 20,Example 35"`). Passing
    `--example` disables `--include-family`, skips full-corpus ChEMBL and
    PubChem pagination unless `--source` is explicitly requested, fetches the
    Google Patents HTML specification directly, repairs OCR nomenclature typos,
    extracts structured reagents, solvents, yields, temperatures, times, and
    LC-MS ions via `ProcedureExtractor`, and exports JSON or CSV output.
-   **Predecessor & Lead Composition-of-Matter Patent Families
    (`--include-family`, enabled by default for series curation)**: When
    curating a medicinal chemistry series to analyze structural transitions
    (such as scaffold hops, ring closures/expansions, or bioisosteric
    replacements), ingest primary composition-of-matter patents for **both** the
    structural predecessor series and the optimized lead series
    (`150 <= MW <= 900 Da`), alongside target-wide ChEMBL bioactivity records
    (`target_chembl_id`). By default (`--include-family`), `patent_fetcher.py`
    parses Google Patents metadata for every seed patent to discover and harvest
    compounds from:
    1.  **Continuations & Divisionals**
        (`itemprop="continuation|childApplications"`, capped at 1 primary US
        counterpart per seed without consuming related-series slots).
    2.  **DOCDB & PCT (`WO`) Family Counterparts** (`itemprop="docdbFamily"`,
        capped at 1 primary WO PCT counterpart per seed without consuming
        related-series slots).
    3.  **Foundational Parent & Co-Filed Sibling Patents** (`backwardReferences`
        by the same assignee lineage).
    4.  **Follow-On & Bridge Series Patents** (`forwardReferences` by the same
        assignee lineage sharing chemical or target tokens with the seed patent,
        deduplicated by priority date and title and adaptively filtered by
        relevance).

--------------------------------------------------------------------------------

## 2. Full-Text Google Patents HTML Tables & Grouped Chiral Separations

-   **Automated HTML Biological Table & Example Parsing**: Public databases
    (PubChem/SureChEMBL) index patent structures but frequently omit tabular
    potency data (`TABLE 1`, `Example N` $K_i$/$\text{IC}_{50}$ tables) printed
    in the specification. `patent_fetcher.py` automatically downloads the
    full-text Google Patents HTML
    (`https://patents.google.com/patent/<PATENT_ID>/en`), scans every `<table>`
    for example rows (`12`, `12a`, `Example 12`), resolves `Example N` synthesis
    IUPAC headings via parallel OPSIN queries, verifies `LCMS [M+H]+` parent
    ions within $1.5\text{ Da}$, and attaches tabular potencies
    (`patent_table_col_1`, `pchembl_value`) directly to the output CSV. Never
    write ad-hoc `requests`/`BeautifulSoup` Google Patents scrapers.
-   **Grouped Chiral Separations (`Peak 1` / `Peak 2`) & OCR Repair**: Patent
    synthesis sections often group chiral SFC separations, enantiomers, or
    diastereomers under a shared parent heading (e.g. `Example A and Example B`
    followed by `Peak 1` and `Peak 2`), placing the shared IUPAC name several
    paragraphs above the individual `Example N` tags. `patent_fetcher.py`
    propagates shared parent synthesis headings across paired sub-examples and
    sanitizes numeric locant OCR typos (such as letter `O` for digit `0`) via
    `repair_chemical_ocr_text()` before calling OPSIN.

--------------------------------------------------------------------------------

## 3. Multi-Parameter Bioactivity & Two-Tier Patent Role Curation

-   **Comprehensive Multi-Parameter Bioactivity & ADMET Extraction**: When
    extracting data from ChEMBL documents or literature tables, do not filter
    solely for primary target potency ($K_i$ or $\text{IC}_{50}$). Capture all
    available secondary bioassays, mutant panels, cellular assays, and ADMET/PK
    endpoints (intrinsic microsomal clearance $\text{CL}_{\text{int}}$, passive
    permeability $P_{\text{app}}$, efflux ratios, $\log D$, and off-target
    selectivity) so multi-parameter profiles and selectivity margins can be
    evaluated completely.
-   **Two-Tier Patent Role Separation & Scaffold Triage**:
    1.  First triage associative patent harvests with
        `../cheminformatics_core/scripts/library_search.py`
        (`--scaffold_survey`, then `--query_scaffold` with `--max_mw 900
        --max_logp 8.0 --max_tpsa 250 --max_rotb 20`) to strip reagents,
        intermediates, and unrelated prior art.
    2.  Retain **both** quantitatively labeled structures
        (`dataset_role='labeled_train_eval'`, with measured
        $K_i$/$\text{IC}_{50}$ for supervised QSAR training) and unlabeled
        exemplified patent leads (`dataset_role='prospective_patent'`) so
        unlabeled patent leads can be scored prospectively across downstream
        physics and QSAR models.

--------------------------------------------------------------------------------

## 4. Reaction Precedent Lookup (`precedent_lookup.py`)

-   **Concurrent Pre-Indexed ORD v2 + Patent Precedent Lookup**: When
    `--api all` (or `--api ord --include-patents`) is specified,
    `precedent_lookup.py` queries the live pre-indexed ORD v2 search API
    (`POST /api/search` + batch `GET /api/reactions`) concurrently alongside
    batched PubChem InChIKey resolution, Google Patents full-text synthesis XHR
    search, and selective Robertson-Sparck Jones empirical IDF `PatentID`
    co-occurrence on the highest-Bertz-complexity organic structures. Passing
    `--include-patents` without `--api` (or `--api patents`) queries only
    PubChem and Google Patents.
-   **Direct Patent Specification Precedent Lookup (`--patent-id`)**: When the
    target patent ID is already known (such as verifying experimental conditions
    cited in a patent or a cross-referenced precursor patent), pass
    `--patent-id <PATENT_ID>` standalone with `--keywords`, `--product`, or
    `--reaction-smiles`, alongside `--api all`, or as a per-step `patent_ids`
    field in `--batch-json`. `precedent_lookup.py` fetches those Google Patents
    specifications directly via `polite_http`, resolves compound synonyms in a
    single PubChem batch without per-compound patent cross-reference sweeps, and
    verifies product attestation in each procedure.
-   **Vectorized Batch DRFP, Target-Product Synthesis Lookup (`--product`), &
    Multi-Step `--batch-json`**: Candidate reactions are normalized to unmapped
    canonical reaction SMILES, scored in a single vectorized
    `DrfpEncoder.encode` pass (or product Morgan Tanimoto similarity when
    querying syntheses of a target molecule via `--product "<TARGET_SMILES>"` or
    `--reaction-smiles ">><TARGET_SMILES>"` without reactants), and parsed
    concurrently via `ProcedureExtractor`. For multi-step synthesis routes, pass
    `--batch-json <steps.json>` to evaluate all steps concurrently in one
    process, amortizing Python/RDKit startup and sharing in-memory PubChem
    compound/patent cross-reference and Google Patents HTML caches across steps.
    The JSON file may be either a non-empty list `[...]` of step objects or
    `{"steps": [...]}`; each step object requires non-empty `reaction_smiles`,
    `reactants`, `product`, or `patent_ids`, preserves route metadata
    (`proposal_id`, `step_id`, `step_number`, `title`), and accepts optional
    per-step overrides (`api`, `include_patents`, `patent_ids`, `keywords`,
    `min_similarity`, `limit`, `max_patents`, `precedent_db`; `null` values
    inherit the batch defaults).

--------------------------------------------------------------------------------

## 5. CLI Examples

```bash
# Exhaustive series curation: retrieve seed patent structures + linked family, parent, and follow-on patents
uv run scripts/patent_fetcher.py \
  --patent-id "SEED_PATENT_1,SEED_PATENT_2" \
  --include-family \
  --output-csv /tmp/patent_mols.csv \
  --output-sdf /tmp/patent_mols.sdf

# Targeted single-patent example lookup (bypasses --include-family and ChEMBL/PubChem pagination)
uv run scripts/patent_fetcher.py \
  --patent-id "KNOWN_PATENT_ID" \
  --example "Example 20,Example 35" \
  --output-json /tmp/patent_examples.json \
  --output-csv /tmp/patent_examples.csv

# Extract synthesis procedure, salts, and MS characterization from experimental text
uv run scripts/procedure_extractor.py \
  --input-text "Example 12: Preparation of 4-(4-chlorophenyl)thiazol-2-amine... MS (ESI+): m/z 211.0 [M+H]+." \
  --output-json /tmp/extracted.json --output-csv /tmp/extracted.csv

# Direct reaction precedent lookup inside a known patent specification (--patent-id)
uv run scripts/precedent_lookup.py \
  --patent-id "KNOWN_PATENT_ID" \
  --reaction-smiles "B(O)(O)c1ccccc1.Brc1ccccn1>>c1ccc(-c2ccccn2)cc1" \
  --keywords "suzuki" \
  --output-json /tmp/patent_precedent.json

# Look up existing syntheses of a target molecule (--product)
uv run scripts/precedent_lookup.py \
  --product "COc1ccc(-c2ccccc2)cc1" \
  --api all \
  --output-json /tmp/target_syntheses.json --output-markdown /tmp/target_syntheses.md

# Look up reaction precedents across ORD v2 and Google Patents (--api all)
uv run scripts/precedent_lookup.py \
  --reaction-smiles "CC(=O)O.CCN>>CC(=O)NCC" \
  --api all \
  --keywords "amidation" \
  --output-json /tmp/precedents.json --output-markdown /tmp/precedents.md

# Evaluate a multi-step synthesis route in a single process (--batch-json)
uv run scripts/precedent_lookup.py \
  --batch-json /tmp/route_steps.json \
  --api all \
  --limit 25 \
  --output-json /tmp/route_precedents.json --output-markdown /tmp/route_precedents.md
```
