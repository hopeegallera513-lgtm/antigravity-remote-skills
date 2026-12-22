---
name: pubchem-database
description: >
  Query PubChem, search by name/CID/SMILES, retrieve properties,
  similarity/substructure searches, bioactivity, for cheminformatics. Use when a
  user asks about a specific chemical, drug, or molecule.
metadata:
  publisher: google
---

# PubChem Database

## Prerequisites

1.  **`uv`**: Read the `uv` skill and follow its Setup instructions to ensure
    `uv` is installed and on PATH.
2.  **User Notification**: If `.licenses/pubchem_database_LICENSE.txt` does not
    already exist in the workspace root directory then (1) prominently notify
    the user to check the terms at
    https://pubchem.ncbi.nlm.nih.gov/docs/citation-guidelines and
    https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest, then (2) create the file
    recording the notification text and timestamp. Even if the task is concise,
    this attribution is required in the first response containing PubChem data.

## Core Rules

-   **Wrapper Only**: Always execute `scripts/pubchem_api.py` (enforces
    `polite_http` 5 QPS rate limiting) rather than direct HTTP/`curl` calls.
-   **Output Processing**: Every subcommand requires `--output <file.json>`.
    Inspect output files with `jq` or Python rather than dumping large payloads.
-   **Verify Facts**: Always verify chemical facts and identifiers in PubChem
    rather than relying solely on internal memory.
-   **Batching**: For multiple known CIDs, batch comma-separated CIDs in a
    single PUG-REST call (e.g., `query --path "compound/cid/2244,3672/..."`)
    rather than looping one-by-one.
-   **Citation**: Mention PubChem in your response whenever this skill is used.

## Commands (`uv run scripts/pubchem_api.py <command> ... --output result.json`)

-   **Resolve Name or InChI**: `resolve --name "ibuprofen"` or
    `resolve --inchi "InChI=..."` (POSTs InChI safely). Returns CIDs plus
    `SMILES`/`IsomericSMILES` (with stereo/isotopes),
    `ConnectivitySMILES`/`CanonicalSMILES` (without stereo), and `InChIKey`.
-   **Computed Properties**: `properties --cid 2244` — returns
    `MolecularFormula`, `MolecularWeight`, `XLogP`, `TPSA`, `ExactMass`,
    `HBondDonorCount`, `HBondAcceptorCount`, `RotatableBondCount`. (For SMILES
    or `InChIKey` by CID, use `query --path` below.)
-   **Synonyms & Trade Names**: `synonyms --cid 2244`
-   **GHS Safety & Hazards (PUG-View)**: `safety --cid 2244`
-   **Pharmacology & MoA (PUG-View)**: `pharmacology --cid 2244`
-   **Custom PUG-View Heading**:
    `view --cid 3939 --heading "Crystal Structures"` (e.g., `'Geometry'`,
    `'Toxicity'`, `'Experimental Properties'`).
-   **2D Structure Image**: `image --cid 2244` — returns PubChem PNG URL and
    Markdown image link.
-   **Structure Search (Similarity / Substructure)**:
    `similarity --smiles "<SMILES>" [--max-records 100]` and
    `substructure --smiles "<SMILES>" [--max-records 100]` — POSTs SMILES safely
    (handles `/` in E/Z alkenes). Defaults to 100 CIDs and PubChem's
    `IdentifierList.CID` JSON does not indicate truncation, so pass
    `--max-records <N>` whenever you need more or fewer than 100 hits.
-   **BioAssays & Targets**: `assays --cid 2244 [--active-only]` — returns
    bioassay summary table (`--active-only` keeps only
    `"Activity Outcome" == "Active"` rows).
-   **Cross-References**: `xrefs --cid 2244 --type "PatentID"` (or `PubMedID`,
    etc.).
-   **Property Range Search**:
    `range --feature molecular_weight --min 400.0 --max 400.05` — supported
    features: `molecular_weight`, `heavy_atom_count`, `xlogp`, `tpsa`,
    `h_bond_donor_count`, `h_bond_acceptor_count`, `rotatable_bond_count`,
    `exact_mass`, `monoisotopic_mass`, `complexity`.
-   **Custom PUG-REST / PUG-View Query**:
    `query --path "compound/cid/2244/xrefs/PatentID/JSON"` — auto-prepends
    `pug/` unless the path starts with `pug/` or `pug_view/`. Also supports 3D
    conformer coordinates via `compound/cid/<CID>/record/JSON?record_type=3d`.
-   **Literature & Table Search (PubChem SDQ)**: `sdq [--collection literature]
    [--query "trans-resveratrol"] [--cid 2519] [--sid 137349406] [--limit 20]
    [--start 1] [--exact-phrase]` — queries PubChem's SDQ endpoint
    (`/sdq/sphinxql.cgi`) that backs PUG-View `ExternalTableName` tables
    (`literature` / Consolidated References, `pubmed`, `patent`, `compound`,
    `substance`, `springernature`). Splits `--query` on whitespace and hyphens
    into AND-ed keywords by default (pass `--exact-phrase` only for literal
    contiguous phrases; never embed double quotes). Note that SDQ
    `articleabstract` snippets are truncated at ~500 characters; when full
    abstracts are needed, fetch them using the returned `prefpmid`/`pmids` (for
    example with `pubmed-database`).

```bash
uv run scripts/pubchem_api.py resolve --name "aspirin" --output aspirin.json
uv run scripts/pubchem_api.py assays --cid 2244 --active-only --output active.json
uv run scripts/pubchem_api.py query --path "compound/cid/9568614,4594/property/SMILES,ConnectivitySMILES,InChIKey/JSON" --output cmp.json
uv run scripts/pubchem_api.py sdq --collection literature --query "trans-resveratrol" --output lit.json
```

## Fallback Search Strategies

If direct resolution by name or formula returns no results (e.g., complex salts,
ions, or isomers without a dedicated compound record):

-   Search for the neutral parent compound instead of the salt/ion.
-   Deconstruct complex formulas into major components or ligands.
-   Use `substructure` or `similarity` search with a SMILES string.
-   Search PubChem's `literature`, `pubmed`, `compound`, or `substance`
    collections via `sdq` when a compound name or isomer is missing from
    PUG-REST.

## References

-   [references/endpoints.md](references/endpoints.md) — PUG-REST path templates
    (`query --path`), PUG-View headings (`view --heading`), and SDQ collections
    (`sdq --collection`).
-   [references/workflows.md](references/workflows.md) — multi-step profiling
    and structure-to-bioassay checklists.
