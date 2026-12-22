# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""PubChem API CLI.

This script provides command-line access to various PubChem API endpoints,
including resolving chemical names, fetching properties, synonyms, safety data,
pharmacology, images, and performing similarity/substructure searches.
"""

# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "polite-http>=0.1.4",
# ]
# ///

import argparse
import gzip
import json
import re
import sys
from typing import Any
import urllib.parse

from polite_http import http_client

PUBCHEM_HOST_URL = "https://pubchem.ncbi.nlm.nih.gov"
PUBCHEM_BASE_URL = f"{PUBCHEM_HOST_URL}/rest"
PUBCHEM_SDQ_URL = f"{PUBCHEM_HOST_URL}/sdq/sphinxql.cgi"
_CLIENT = http_client.HttpClient(f"{PUBCHEM_HOST_URL}/", qps=5)

_SDQ_COLLECTION_RE = re.compile(r"^[A-Za-z0-9_]+$")
_SDQ_NUMERIC_ID_RE = re.compile(r"^[0-9]+$")
_SDQ_TERM_SPLIT_RE = re.compile(r"[\s\-\u2010-\u2015]+")


def _decode_response_text(resp: http_client.HttpResponse) -> str:
  """Decodes an HTTP response body, replacing malformed UTF-8 sequences.

  PubChem SDQ responses occasionally truncate multi-byte UTF-8 characters in
  abstract snippets, causing strict UTF-8 decoding in `resp.text` to raise
  `UnicodeDecodeError`.

  Args:
    resp: Response returned by `polite_http.http_client.HttpClient.fetch`.

  Returns:
    Decoded text string with invalid byte sequences replaced.
  """
  try:
    return resp.text
  except UnicodeDecodeError:
    raw = resp.data
    if raw[:2] == b"\x1f\x8b":
      raw = gzip.decompress(raw)
    return raw.decode(resp.encoding, errors="replace")


def make_request(
    url: str,
    *,
    method: str = "GET",
    data: bytes | None = None,
    expect_json: bool = False,
) -> Any:
  """Makes an HTTP request via http_client."""
  try:
    resp = _CLIENT.fetch(url, method=method, data=data)
    content_type = next(
        (v for k, v in resp.headers.items() if k.lower() == "content-type"),
        "",
    ).lower()

    if (
        expect_json
        or "application/json" in content_type
        or "text/json" in content_type
    ):
      try:
        return json.loads(_decode_response_text(resp))
      except json.JSONDecodeError as e:
        return {"error": f"Invalid JSON response: {e}"}
    elif "text/plain" in content_type or "text/csv" in content_type:
      return _decode_response_text(resp)
    else:
      return resp.data
  except http_client.HttpError as e:
    if e.status_code == 404:
      return {"error": "Record not found (HTTP 404)."}
    elif e.status_code == 400:
      return {"error": "Bad request (HTTP 400). Please check your inputs."}
    else:
      return {"error": f"HTTP Error {e.status_code or 'Error'}: {e.text or e}"}


def write_output(data, output_file):
  """Writes output to a JSON file."""
  try:
    with open(output_file, "w", encoding="utf-8") as f:
      if isinstance(data, str):
        json.dump({"result": data}, f, indent=2)
      else:
        json.dump(data, f, indent=2)
    print(f"Success! Data written to: {output_file}")
  except (OSError, TypeError) as e:
    print(f"Error writing to file {output_file}: {e}")
    sys.exit(1)


def _normalize_smiles_properties(props_data: Any) -> Any:
  """Aliases modern and legacy SMILES keys within each form on PropertyTable.

  PubChem PUG-REST defines `SMILES` (legacy `IsomericSMILES`) with stereo and
  isotopic annotations and `ConnectivitySMILES` (legacy `CanonicalSMILES`)
  without them. Each form is aliased only to its own counterpart so stereo and
  connectivity-only fields are never cross-populated.

  Args:
    props_data: Decoded PubChem PUG-REST JSON payload (or pass-through value).

  Returns:
    `props_data` with modern/legacy SMILES keys aliased within each form.
  """
  if not isinstance(props_data, dict):
    return props_data
  props = props_data.get("PropertyTable", {}).get("Properties")
  if not isinstance(props, list):
    return props_data
  for entry in props:
    if not isinstance(entry, dict):
      continue
    iso = entry.get("SMILES") or entry.get("IsomericSMILES")
    conn = entry.get("ConnectivitySMILES") or entry.get("CanonicalSMILES")
    if iso:
      entry.setdefault("SMILES", iso)
      entry.setdefault("IsomericSMILES", iso)
    if conn:
      entry.setdefault("ConnectivitySMILES", conn)
      entry.setdefault("CanonicalSMILES", conn)
  return props_data


def resolve(
    *, name: str | None = None, inchi: str | None = None
) -> dict[str, Any]:
  """Resolves a chemical name or InChI to CIDs and SMILES."""
  if name:
    encoded_val = urllib.parse.quote(name)
    url_cids = f"{PUBCHEM_BASE_URL}/pug/compound/name/{encoded_val}/cids/JSON"
    url_props = (
        f"{PUBCHEM_BASE_URL}/pug/compound/name/{encoded_val}/property/"
        "SMILES,ConnectivitySMILES,InChIKey/JSON"
    )
    method = "GET"
    post_data = None
  elif inchi:
    url_cids = f"{PUBCHEM_BASE_URL}/pug/compound/inchi/cids/JSON"
    url_props = (
        f"{PUBCHEM_BASE_URL}/pug/compound/inchi/property/"
        "SMILES,ConnectivitySMILES,InChIKey/JSON"
    )
    method = "POST"
    post_data = urllib.parse.urlencode({"inchi": inchi}).encode("utf-8")
  else:
    return {
        "identifiers": None,
        "properties": None,
        "error": "Either name or inchi must be provided.",
    }

  cids_data = make_request(url_cids, method=method, data=post_data)
  if isinstance(cids_data, dict) and "error" in cids_data:
    return {
        "identifiers": cids_data,
        "properties": None,
        "error": cids_data["error"],
    }

  props_data = _normalize_smiles_properties(
      make_request(url_props, method=method, data=post_data)
  )
  return {"identifiers": cids_data, "properties": props_data}


def properties(cid):
  url = f"{PUBCHEM_BASE_URL}/pug/compound/cid/{cid}/property/MolecularFormula,MolecularWeight,XLogP,TPSA,ExactMass,HBondDonorCount,HBondAcceptorCount,RotatableBondCount/JSON"
  return make_request(url)


def synonyms(cid):
  url = f"{PUBCHEM_BASE_URL}/pug/compound/cid/{cid}/synonyms/JSON"
  return make_request(url)


def safety(cid):
  url = f"{PUBCHEM_BASE_URL}/pug_view/data/compound/{cid}/JSON?heading=Safety+and+Hazards"
  return make_request(url)


def pharmacology(cid):
  url = f"{PUBCHEM_BASE_URL}/pug_view/data/compound/{cid}/JSON?heading=Pharmacology+and+Biochemistry"
  return make_request(url)


def view(cid, heading):
  encoded_heading = urllib.parse.quote(heading)
  url = f"{PUBCHEM_BASE_URL}/pug_view/data/compound/{cid}/JSON?heading={encoded_heading}"
  return make_request(url)


def xrefs(cid, xref_type):
  url = f"{PUBCHEM_BASE_URL}/pug/compound/cid/{cid}/xrefs/{xref_type}/JSON"
  return make_request(url)


def query(path: str) -> Any:
  clean_path = path.lstrip("/")
  if not clean_path.startswith(("pug/", "pug_view/")):
    modified_path = f"pug/{clean_path}"
    print(
        f"Warning: Prepending 'pug/' to query path '{clean_path}' ->"
        f" '{modified_path}'.",
        file=sys.stderr,
    )
    clean_path = modified_path
  url = f"{PUBCHEM_BASE_URL}/{clean_path}"
  return make_request(url)


def image(cid):
  url = f"{PUBCHEM_BASE_URL}/pug/compound/cid/{cid}/PNG"
  return {"image_url": url, "markdown": f"![CID {cid} Image]({url})"}


def similarity(smiles: str, max_records: int = 100) -> Any:
  if isinstance(max_records, bool) or max_records < 1:
    raise ValueError(f"max_records must be >= 1, got {max_records!r}.")
  url = (
      f"{PUBCHEM_BASE_URL}/pug/compound/fastsimilarity_2d/smiles/cids/"
      f"JSON?MaxRecords={int(max_records)}"
  )
  post_data = urllib.parse.urlencode({"smiles": smiles}).encode("utf-8")
  return make_request(url, method="POST", data=post_data)


def substructure(smiles: str, max_records: int = 100) -> Any:
  if isinstance(max_records, bool) or max_records < 1:
    raise ValueError(f"max_records must be >= 1, got {max_records!r}.")
  url = (
      f"{PUBCHEM_BASE_URL}/pug/compound/fastsubstructure/smiles/cids/"
      f"JSON?MaxRecords={int(max_records)}"
  )
  post_data = urllib.parse.urlencode({"smiles": smiles}).encode("utf-8")
  return make_request(url, method="POST", data=post_data)


def assays(cid, active_only=False):
  url = f"{PUBCHEM_BASE_URL}/pug/compound/cid/{cid}/assaysummary/JSON"
  data = make_request(url)
  if active_only:
    data = filter_active_assays(data)
  return data


def filter_active_assays(data):
  if not isinstance(data, dict) or "Table" not in data:
    return data
  table = data["Table"]
  columns = table.get("Columns", {}).get("Column", [])
  try:
    outcome_idx = columns.index("Activity Outcome")
  except ValueError:
    return data
  filtered_rows = []
  for row in table.get("Row", []):
    cell = row.get("Cell", [])
    if len(cell) > outcome_idx and cell[outcome_idx] == "Active":
      filtered_rows.append(row)
  table["Row"] = filtered_rows
  return data


def range_search(feature, min_val, max_val):
  url = f"{PUBCHEM_BASE_URL}/pug/compound/{feature}/range/{min_val}/{max_val}/cids/JSON"
  return make_request(url)


def sdq(
    *,
    collection: str = "literature",
    query_text: str | None = None,
    cid: str | None = None,
    sid: str | None = None,
    limit: int = 20,
    start: int = 1,
    exact_phrase: bool = False,
) -> Any:
  """Queries PubChem's SDQ (SphinxQL) tables for literature, patents, etc.

  Args:
    collection: SDQ collection name (e.g., ``literature``, ``pubmed``,
      ``patent``, ``compound``, ``substance``, ``springernature``).
    query_text: Optional keyword query. Embedded double quotes are stripped
      because they trigger HTTP 500 on PubChem's SphinxQL backend, and terms are
      split on whitespace and hyphens into AND-ed clauses unless
      ``exact_phrase`` is True.
    cid: Optional numeric PubChem Compound ID filter.
    sid: Optional numeric PubChem Substance ID filter.
    limit: Maximum number of rows to return (must be >= 1).
    start: 1-based start offset for pagination (must be >= 1).
    exact_phrase: If True, keep ``query_text`` as a single phrase instead of
      splitting into AND-ed terms.

  Returns:
    Decoded JSON payload from PubChem's SDQ endpoint.

  Raises:
    ValueError: If collection, cid, sid, limit, start, or filter arguments are
      invalid.
  """
  clean_collection = collection.strip()
  if not _SDQ_COLLECTION_RE.fullmatch(clean_collection):
    raise ValueError(f"Invalid SDQ collection name: {collection!r}.")
  if isinstance(limit, bool) or limit < 1:
    raise ValueError(f"limit must be >= 1, got {limit!r}.")
  if isinstance(start, bool) or start < 1:
    raise ValueError(f"start must be >= 1, got {start!r}.")

  ands: list[dict[str, str]] = []
  if cid is not None:
    cid_str = str(cid).strip()
    if not _SDQ_NUMERIC_ID_RE.fullmatch(cid_str):
      raise ValueError(f"cid must be a numeric PubChem CID, got {cid!r}.")
    ands.append({"cid": cid_str})
  if sid is not None:
    sid_str = str(sid).strip()
    if not _SDQ_NUMERIC_ID_RE.fullmatch(sid_str):
      raise ValueError(f"sid must be a numeric PubChem SID, got {sid!r}.")
    ands.append({"sid": sid_str})
  if query_text is not None:
    sanitized = query_text.replace('"', " ").strip()
    if exact_phrase:
      terms = [sanitized] if sanitized else []
    else:
      terms = list(
          dict.fromkeys(t for t in _SDQ_TERM_SPLIT_RE.split(sanitized) if t)
      )
    if not terms:
      raise ValueError("query must contain at least one non-empty search term.")
    for term in terms:
      ands.append({"*": term})

  if not ands:
    raise ValueError(
        "At least one non-empty filter (--query, --cid, or --sid) is required."
    )

  payload: dict[str, Any] = {
      "select": "*",
      "collection": clean_collection,
      "where": {"ands": ands},
      "limit": int(limit),
  }
  if start > 1:
    payload["start"] = int(start)

  encoded_query = urllib.parse.quote(
      json.dumps(payload, separators=(",", ":")), safe=""
  )
  url = f"{PUBCHEM_SDQ_URL}?infmt=json&outfmt=json&query={encoded_query}"
  return make_request(url, expect_json=True)


def main():
  parser = argparse.ArgumentParser(description="PubChem API Wrapper Script")
  subparsers = parser.add_subparsers(dest="command", required=True)

  # Resolve
  p_resolve = subparsers.add_parser(
      "resolve", help="Resolve a chemical name or InChI to CIDs and SMILES"
  )
  group = p_resolve.add_mutually_exclusive_group(required=True)
  group.add_argument("--name", help="Chemical name")
  group.add_argument("--inchi", help="InChI string")
  p_resolve.add_argument(
      "--output", required=True, help="Output JSON file path"
  )

  # Properties
  p_props = subparsers.add_parser(
      "properties", help="Get chemical properties for a CID"
  )
  p_props.add_argument("--cid", required=True, help="Compound ID")
  p_props.add_argument("--output", required=True, help="Output JSON file path")

  # Synonyms
  p_syn = subparsers.add_parser("synonyms", help="Get synonyms for a CID")
  p_syn.add_argument("--cid", required=True, help="Compound ID")
  p_syn.add_argument("--output", required=True, help="Output JSON file path")

  # Safety
  p_safe = subparsers.add_parser("safety", help="Get GHS safety data for a CID")
  p_safe.add_argument("--cid", required=True, help="Compound ID")
  p_safe.add_argument("--output", required=True, help="Output JSON file path")

  # Pharmacology
  p_pharm = subparsers.add_parser(
      "pharmacology", help="Get pharmacology data for a CID"
  )
  p_pharm.add_argument("--cid", required=True, help="Compound ID")
  p_pharm.add_argument("--output", required=True, help="Output JSON file path")

  # View
  p_view = subparsers.add_parser(
      "view", help="Get specific PUG-View heading for a CID"
  )
  p_view.add_argument("--cid", required=True, help="Compound ID")
  p_view.add_argument(
      "--heading", required=True, help="Heading (e.g. 'Geometry')"
  )
  p_view.add_argument("--output", required=True, help="Output JSON file path")

  # Xrefs
  p_xrefs = subparsers.add_parser(
      "xrefs", help="Get cross-references (PatentID, PubMedID, etc.) for a CID"
  )
  p_xrefs.add_argument("--cid", required=True, help="Compound ID")
  p_xrefs.add_argument(
      "--type", required=True, help="Xref type (e.g. 'PatentID')"
  )
  p_xrefs.add_argument("--output", required=True, help="Output JSON file path")

  # Query
  p_query = subparsers.add_parser(
      "query", help="Execute a custom PUG-REST path"
  )
  p_query.add_argument(
      "--path",
      required=True,
      help="e.g., compound/cid/2244/xrefs/PatentID/JSON",
  )
  p_query.add_argument("--output", required=True, help="Output JSON file path")

  # Image
  p_img = subparsers.add_parser("image", help="Get image URL for a CID")
  p_img.add_argument("--cid", required=True, help="Compound ID")
  p_img.add_argument("--output", required=True, help="Output JSON file path")

  # Similarity
  p_sim = subparsers.add_parser(
      "similarity", help="Fast 2D similarity search by SMILES"
  )
  p_sim.add_argument("--smiles", required=True, help="SMILES string")
  p_sim.add_argument(
      "--max-records",
      type=int,
      default=100,
      help="Maximum CIDs returned by PubChem (default: 100)",
  )
  p_sim.add_argument("--output", required=True, help="Output JSON file path")

  # Substructure
  p_sub = subparsers.add_parser(
      "substructure", help="Fast substructure search by SMILES"
  )
  p_sub.add_argument("--smiles", required=True, help="SMILES string")
  p_sub.add_argument(
      "--max-records",
      type=int,
      default=100,
      help="Maximum CIDs returned by PubChem (default: 100)",
  )
  p_sub.add_argument("--output", required=True, help="Output JSON file path")

  # Assays
  p_assay = subparsers.add_parser("assays", help="Get assay summary for a CID")
  p_assay.add_argument("--cid", required=True, help="Compound ID")
  p_assay.add_argument(
      "--active-only", action="store_true", help="Filter for active assays only"
  )
  p_assay.add_argument("--output", required=True, help="Output JSON file path")

  # Range
  p_range = subparsers.add_parser("range", help="Search by property range")
  p_range.add_argument(
      "--feature", required=True, help="Property name (e.g. molecular_weight)"
  )
  p_range.add_argument("--min", required=True, help="Minimum value")
  p_range.add_argument("--max", required=True, help="Maximum value")
  p_range.add_argument("--output", required=True, help="Output JSON file path")

  # SDQ (Literature, PubMed, Patent, Compound, Substance tables)
  p_sdq = subparsers.add_parser(
      "sdq",
      help=(
          "Query PubChem SDQ tables (literature, pubmed, patent, compound,"
          " substance, springernature)"
      ),
  )
  p_sdq.add_argument(
      "--collection",
      default="literature",
      help="SDQ collection name (default: literature)",
  )
  p_sdq.add_argument(
      "--query",
      dest="query_text",
      help="Keyword search query (split into AND-ed terms by default)",
  )
  p_sdq.add_argument("--cid", help="Filter by numeric PubChem Compound ID")
  p_sdq.add_argument("--sid", help="Filter by numeric PubChem Substance ID")
  p_sdq.add_argument(
      "--limit",
      type=int,
      default=20,
      help="Maximum rows to return (default: 20)",
  )
  p_sdq.add_argument(
      "--start",
      type=int,
      default=1,
      help="1-based start offset for pagination (default: 1)",
  )
  p_sdq.add_argument(
      "--exact-phrase",
      action="store_true",
      help=(
          "Keep --query as a single phrase instead of splitting into AND-ed"
          " terms"
      ),
  )
  p_sdq.add_argument("--output", required=True, help="Output JSON file path")

  args = parser.parse_args()

  if args.command == "resolve":
    data = resolve(name=args.name, inchi=args.inchi)
  elif args.command == "properties":
    data = properties(args.cid)
  elif args.command == "synonyms":
    data = synonyms(args.cid)
  elif args.command == "safety":
    data = safety(args.cid)
  elif args.command == "pharmacology":
    data = pharmacology(args.cid)
  elif args.command == "view":
    data = view(args.cid, args.heading)
  elif args.command == "xrefs":
    data = xrefs(args.cid, args.type)
  elif args.command == "query":
    data = query(args.path)
  elif args.command == "image":
    data = image(args.cid)
  elif args.command == "similarity":
    data = similarity(args.smiles, max_records=args.max_records)
  elif args.command == "substructure":
    data = substructure(args.smiles, max_records=args.max_records)
  elif args.command == "assays":
    data = assays(args.cid, active_only=args.active_only)
  elif args.command == "range":
    data = range_search(args.feature, args.min, args.max)
  elif args.command == "sdq":
    try:
      data = sdq(
          collection=args.collection,
          query_text=args.query_text,
          cid=args.cid,
          sid=args.sid,
          limit=args.limit,
          start=args.start,
          exact_phrase=args.exact_phrase,
      )
    except ValueError as e:
      p_sdq.error(str(e))
  else:
    print("Unknown command")
    sys.exit(1)

  write_output(data, args.output)


if __name__ == "__main__":
  main()
