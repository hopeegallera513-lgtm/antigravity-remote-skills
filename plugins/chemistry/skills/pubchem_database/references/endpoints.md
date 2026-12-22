# Custom PubChem Query Reference (`query --path`, `view --heading`, & `sdq`)

Always execute custom paths through `scripts/pubchem_api.py query --path ...`
(never direct `curl`/HTTP) so `polite_http` rate limiting applies.

## PUG-REST Paths (`query --path "<path>"`)

`query` auto-prepends `pug/` when omitted and passes paths verbatim (URL-encode
spaces or special characters yourself). Path structure:
`<domain>/<namespace>/<identifiers>/<operation>/<output>[?options]`

-   **Domain**: `compound`, `substance`, `assay`, `gene`, `protein`, `pathway`,
    `taxonomy`, `cell`.
-   **Namespace & Identifiers** (comma-separate multiple CIDs to batch):
    -   `cid/<cid1,cid2>`, `name/<name>`, `smiles/<smiles>`,
        `inchikey/<inchikey>`, `formula/<formula>`, `sid/<sid>`.
    -   Fast synchronous searches: `fastsubstructure/smiles/<smiles>`,
        `fastsimilarity_2d/smiles/<smiles>`, `fastidentity/smiles/<smiles>`
        (prefer dedicated `similarity`/`substructure` subcommands for SMILES
        with `/` or `#`).
-   **Operation**: `record`, `property/<Prop1,Prop2>` (e.g.,
    `SMILES,ConnectivitySMILES,InChIKey,MolecularWeight,MolecularFormula`),
    `synonyms`, `cids`, `assaysummary`, `xrefs/<PatentID|PubMedID|...>`.
-   **Output**: `JSON`, `CSV`, `TXT`, `XML`, `PNG`.

```bash
uv run scripts/pubchem_api.py query --path "compound/cid/2244,3672/property/MolecularWeight,MolecularFormula,SMILES,ConnectivitySMILES,InChIKey/JSON" --output props.json
uv run scripts/pubchem_api.py query --path "compound/inchikey/BSYNRYMUTXBXSQ-UHFFFAOYSA-N/cids/JSON" --output ik.json
uv run scripts/pubchem_api.py query --path "compound/molecular_weight/range/400.0/400.05/cids/JSON" --output mass.json
uv run scripts/pubchem_api.py query --path "substance/sid/137349406/xrefs/PatentID/JSON" --output patents.json
uv run scripts/pubchem_api.py query --path "compound/cid/2519/record/JSON?record_type=3d" --output conformer_3d.json
```

## PUG-View Headings (`view --cid <CID> --heading "<Heading>"`)

Use `view` for compound headings (it URL-encodes spaces automatically). Common
headings: `Safety and Hazards`, `Pharmacology and Biochemistry`, `Toxicity`,
`Drug and Medication Information`, `Experimental Properties`,
`Crystal Structures`, `Geometry`.

## PubChem SDQ Collections (`sdq --collection <name>`)

When PUG-View returns `ExternalTableName` entries (for example `"literature"`,
`"patent"`, or `"collection=springernature&query_type=sid&query=137349406"`),
query the underlying table with `sdq`:

-   **`literature`** (default): Consolidated References across PubMed, Springer
    Nature, Wiley, Thieme, and Nature. Key row fields: `pclid`, `prefpmid`,
    `pmids`, `prefdoi`, `articletitle`, `articleabstract` (truncated at ~500
    characters), `articlejourname`, `articleauth`, `articlepubdate`, `citation`,
    `keywords`, `cids`, `sids`.
-   **`pubmed`**: PubMed articles indexed in PubChem.
-   **`patent`**: Patent records linked by `--cid` or matched by `--query`.
-   **`compound` / `substance`**: Full-text search across compound/substance
    names, synonyms, and IUPAC names.
-   **`springernature`**: Springer Nature references (filterable by `--sid`,
    `--cid`, or `--query`).

```bash
uv run scripts/pubchem_api.py sdq --collection literature --cid 2519 --limit 50 --output cid_lit.json
uv run scripts/pubchem_api.py sdq --collection literature --query "trans-resveratrol" --limit 20 --output search_lit.json
uv run scripts/pubchem_api.py sdq --collection springernature --sid 137349406 --output springer.json
uv run scripts/pubchem_api.py sdq --collection patent --cid 2519 --limit 50 --start 1 --output cid_patents.json
```
