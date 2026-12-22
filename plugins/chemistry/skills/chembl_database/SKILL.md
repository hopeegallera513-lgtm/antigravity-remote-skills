---
name: chembl-database
description: >-
  Query the ChEMBL database for bioactive molecules, drug targets, bioactivity
  data, approved drugs, mechanisms, indications, and chemical structures. Use
  when the user asks about compounds, targets, IC50/Ki/EC50 values, ATC codes,
  or SMILES similarity and substructure searches.
metadata:
  publisher: google
---

# ChEMBL Database Query

## Prerequisites

1.  **`uv`**: Read the `uv` skill and follow its Setup instructions so `uv` is
    installed and on `PATH`.
2.  **User Notification**: If `.licenses/chembl_database_LICENSE.txt` does not
    exist in the workspace root directory, prominently notify the user to check
    the terms at https://chembl.gitbook.io/chembl-interface-documentation/about,
    then create the file recording the notification text and timestamp.

## Core Rules

-   **Always use `scripts/chembl_api.py`**: Run every ChEMBL query (including
    `status`) via `uv run scripts/chembl_api.py` (from this skill directory, or
    by full path) — never call the ChEMBL API directly with `curl` or custom
    Python HTTP code. The script enforces the 5 QPS rate limit, retries HTTP
    429/503, and writes JSON errors (`status: "error"`, `message`, plus
    `http_code` or `suggestion`).
-   **`--output <file>` is required**: JSON commands write indented JSON to
    `--output` (lists wrap records under the plural endpoint key such as
    `molecules`, `targets`, or `activities`, alongside `page_meta` with
    `total_count`, `limit`, `offset`, `next`, `previous`). `image` and
    `molecule --dl_format` save raw SVG/PNG/SDF/MOL bytes to `--output` and
    print a JSON summary on stdout. Read JSON files with `jq` or Python.
-   **Attribution**: State in the response that data came from the ChEMBL
    database (https://www.ebi.ac.uk/chembl/) and advise reviewing its licensing
    terms.

## CLI Reference & Available Endpoints

```bash
uv run scripts/chembl_api.py <subcommand> --output <file> [options]
```

-   **Common options (standard endpoints)**: `--output FILE` (**required**),
    `--id ID`, `--ids "ID1;ID2"`, `--search QUERY` (searchable endpoints only),
    `--filter KEY=VAL ...`, `--limit N` (default `5`), `--offset N`.
-   **Filters (`--filter`)**: Space-separated `KEY=VAL` pairs combine with AND
    using Django suffixes: exact `field=val` (`__exact`, `__iexact`), text
    (`__contains`, `__icontains`, `__startswith`, `__endswith`), numeric
    (`__gt`, `__gte`, `__lt`, `__lte`, `__range=min,max`), set/null (`__in=a,b`,
    `__isnull=true|false`), SMILES (`__flexmatch`), and `__` for nested fields.
-   **Searchable endpoints (`--search QUERY`, 7 total)**:
    -   `molecule`: Molecules/compounds (also accepts `--dl_format sdf|mol` with
        `--id` to download an RDKit/PyMOL structure file)
    -   `target`: Drug targets (proteins, protein complexes, organisms)
    -   `activity`: Bioactivity data such as IC50, Ki, EC50, Kd (also accepts
        `--normalize` to convert `nM`, `uM`/`µM`, `mM`, `M`, `pM`, `fM` to nM
        via `normalized_value_nM` and `normalization_note`)
    -   `assay`: Assay descriptions and parameters
    -   `chembl_id_lookup`: Resolve any ChEMBL ID to its entity type and status
    -   `document`: Scientific literature documents
    -   `protein_classification`: Protein family hierarchy
-   **Filter or ID endpoints (23 total — reject `--search`, use `--filter` or
    `--id`)**:
    -   `drug`: Approved drugs and clinical candidates
    -   `drug_indication`: Disease indications (`max_phase_for_ind`, MESH/EFO)
    -   `drug_warning`: Boxed and safety withdrawal warnings
    -   `mechanism`: Mechanisms of action linking drugs to targets
    -   `atc_class`: WHO ATC drug classification codes
    -   `target_component`: Target protein components, UniProt accessions, and
        sequences
    -   `target_relation`: Relationships between targets
    -   `activity_supp`: Supplementary bioactivity data
    -   `assay_class`: Assay classifications
    -   `binding_site`: Protein binding site definitions
    -   `biotherapeutic`: Biotherapeutic molecules and helm notation
    -   `cell_line`: Cell line details
    -   `chembl_release`: ChEMBL release version metadata
    -   `compound_record`: Literature/source compound records
    -   `compound_structural_alert`: Structural alerts (PAINS, toxicophores)
    -   `document_similarity`: Similar literature documents
    -   `go_slim`: Gene Ontology slim terms
    -   `metabolism`: Drug metabolism pathway records
    -   `molecule_form`: Parent/salt molecule form mappings
    -   `organism`: Organism taxonomy records
    -   `source`: Data deposit sources
    -   `tissue`: Tissue records
    -   `xref_source`: External cross-reference database sources
-   **Special subcommands (4 total — `similarity`/`substructure` run server-side
    without local RDKit)**:
    -   `similarity --smiles "<SMILES>" --similarity <0-100> [--limit N]
        [--offset N] --output <file>`: Tanimoto similarity search
    -   `substructure --smiles "<SMILES>" [--limit N] [--offset N] --output
        <file>`: Substructure search
    -   `image --id <CHEMBL_ID_or_InChIKey> [--img_format svg|png] [--dimensions
        1-500] [--engine rdkit] --output <file>`: 2D structure depiction (SVG,
        500 px default)
    -   `status --output <file>`: API status and release check

## Examples by Use Case

### 1. Molecule Queries & Structure Downloads

```bash
# Fetch a single compound by ChEMBL ID
uv run scripts/chembl_api.py molecule --id CHEMBL25 --output /tmp/mol.json

# Batch fetch multiple compounds by ID
uv run scripts/chembl_api.py molecule --ids "CHEMBL25;CHEMBL1642" --limit 10 --output /tmp/batch.json

# Free-text search by compound name or synonym
uv run scripts/chembl_api.py molecule --search "aspirin" --limit 3 --output /tmp/search.json

# Filter by molecular weight range (150-200 Da)
uv run scripts/chembl_api.py molecule --filter molecule_properties__mw_freebase__range=150,200 --limit 5 --output /tmp/mw.json

# Download an SDF structure file for PyMOL or RDKit
uv run scripts/chembl_api.py molecule --id CHEMBL25 --dl_format sdf --output /tmp/aspirin.sdf
```

### 2. Target Queries & Cross-Referencing (UniProt / Entity Lookup)

```bash
# Search targets by gene or protein name
uv run scripts/chembl_api.py target --search "EGFR" --limit 5 --output /tmp/targets.json

# Find a ChEMBL target from a UniProt accession
uv run scripts/chembl_api.py target --filter target_components__accession=P00533 --limit 5 --output /tmp/uniprot.json

# Resolve any ChEMBL ID to its entity type (MOLECULE, TARGET, ASSAY, DOCUMENT)
uv run scripts/chembl_api.py chembl_id_lookup --id CHEMBL203 --output /tmp/lookup.json
```

### 3. Bioactivity Data (`--normalize` to nM)

```bash
# Filter IC50 measurements for a target and normalize all units (uM, pM, nM) to nM
uv run scripts/chembl_api.py activity --filter target_chembl_id=CHEMBL203 standard_type=IC50 --normalize --limit 10 --output /tmp/ic50.json
```

### 4. Drugs, Indications, Mechanisms & Warnings

```bash
# Fetch drug details, Phase 4 approved indications, mechanisms, warnings, and ATC code
uv run scripts/chembl_api.py drug --id CHEMBL25 --output /tmp/drug.json
uv run scripts/chembl_api.py drug_indication --filter molecule_chembl_id=CHEMBL25 max_phase_for_ind=4.0 --limit 10 --output /tmp/ind.json
uv run scripts/chembl_api.py mechanism --filter molecule_chembl_id=CHEMBL25 --limit 5 --output /tmp/mech.json
uv run scripts/chembl_api.py drug_warning --limit 5 --output /tmp/warn.json
uv run scripts/chembl_api.py atc_class --id N02BA01 --output /tmp/atc.json
```

### 5. Structure-Based Searches & Compound Images

```bash
# Server-side Tanimoto similarity search (>= 85% similarity) and substructure search
uv run scripts/chembl_api.py similarity --smiles "CC(=O)Oc1ccccc1C(=O)O" --similarity 85 --limit 5 --output /tmp/sim.json
uv run scripts/chembl_api.py substructure --smiles "c1ccccc1" --limit 5 --output /tmp/sub.json

# Download a 2D compound image (SVG by default)
uv run scripts/chembl_api.py image --id CHEMBL25 --output /tmp/chembl25.svg
```

### 6. Pagination & API Status

All list endpoints default to `--limit 5` and return `page_meta` (`total_count`,
`limit`, `offset`, `next`, `previous`). Always inspect `page_meta.total_count`
and `page_meta.next`: when `total_count > limit`, increase `--limit` or iterate
with `--offset` so you do not miss results:

```bash
# Check API status
uv run scripts/chembl_api.py status --output /tmp/status.json

# Page 1 (results 0..1) and Page 2 (results 2..3)
uv run scripts/chembl_api.py molecule --limit 2 --offset 0 --output /tmp/page1.json
uv run scripts/chembl_api.py molecule --limit 2 --offset 2 --output /tmp/page2.json
```
