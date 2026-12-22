# PubChem Multi-Step Workflows

## 1. Comprehensive Chemical Profiling

1.  Resolve name/InChI to primary CID with `resolve`.
2.  Fetch core descriptors with `properties --cid <CID>`.
3.  Fetch GHS hazards (`safety --cid <CID>`) and pharmacology
    (`pharmacology --cid <CID>`).
4.  Read output JSONs with `jq`/Python and synthesize with citations.

## 2. Structure-Based BioAssay Lookup

1.  Run `similarity` or `substructure` with `--smiles` (set `--max-records`).
2.  Select top relevant CIDs from `IdentifierList.CID`.
3.  Run `assays --cid <CID> --active-only` on selected CIDs and aggregate common
    biological targets.
