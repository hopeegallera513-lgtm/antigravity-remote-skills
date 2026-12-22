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

"""CLI wrapper for GTEx API V2.

Follows GTEx Portal Terms of Use by fetching sequentially and handling
pagination.
"""

# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "polite-http>=0.1.4",
# ]
# ///

import argparse
import json
import sys
import urllib.parse

from polite_http import http_client

BASE_URL = 'https://gtexportal.org/api/v2'
DATASET_ID = 'gtex_v10'
DEFAULT_GENCODE_VERSION = 'v39'
_MAX_BATCH_SIZE = 250
DATASET_TO_GENCODE_VERSION = {
    'gtex_v10': 'v39',
    'gtex_v8': 'v26',
    'gtex_snrnaseq_pilot': 'v26',
}
CLIENT = http_client.HttpClient(BASE_URL, qps=1.0)

# Optional cache for tissues keyed by dataset_id to avoid fetching repeatedly.
TISSUE_CACHE: dict[str, dict[str, str]] = {}


def _fetch(url, params=None):
  """Fetches URL, with optional query parameters, using HttpClient."""
  if params:
    # Filter out None values
    params = {k: v for k, v in params.items() if v is not None}
    query_string = urllib.parse.urlencode(params, doseq=True)
    full_url = f'{url}?{query_string}'
  else:
    full_url = url

  return CLIENT.fetch_json(full_url)


def _fetch_paginated(url, params=None):
  """Fetches all pages from a paginated endpoint."""
  if params is None:
    params = {}

  all_data = []
  page = 0
  while True:
    params['page'] = page
    response = _fetch(url, params)

    # Some endpoints don't use 'data' wrapping or 'paging_info'
    if 'paging_info' not in response:
      return response

    data = response.get('data', [])
    all_data.extend(data)

    paging = response.get('paging_info', {})
    total_pages = paging.get('numberOfPages', 0)

    if page >= total_pages - 1:
      break
    page += 1

  return all_data


def get_tissue_mapping(dataset_id=DATASET_ID):
  """Fetches the list of tissues and maps names to tissueSiteDetailId."""
  global TISSUE_CACHE
  if TISSUE_CACHE is None:
    TISSUE_CACHE = {}
  if dataset_id in TISSUE_CACHE:
    return TISSUE_CACHE[dataset_id]

  url = f'{BASE_URL}/dataset/tissueSiteDetail'
  data = _fetch_paginated(url, {'datasetId': dataset_id})

  mapping = {}
  for t in data:
    id_ = t.get('tissueSiteDetailId')
    name = t.get('tissueSiteDetail')
    if id_ and name:
      mapping[id_.lower()] = id_
      mapping[name.lower()] = id_
      # Allow "Esophagus - Muscularis" instead of "Esophagus_Muscularis", etc.
      mapping[id_.replace('_', ' ').lower()] = id_
      mapping[name.replace('-', ' ').lower()] = id_

  TISSUE_CACHE[dataset_id] = mapping
  return mapping


def resolve_tissue(tissue_str, dataset_id=DATASET_ID):
  mapping = get_tissue_mapping(dataset_id=dataset_id)
  cleaned = tissue_str.strip().lower()
  if cleaned in mapping:
    return mapping[cleaned]
  # Try more fuzzy matching if needed
  cleaned_no_hyphen = cleaned.replace('-', ' ')
  if cleaned_no_hyphen in mapping:
    return mapping[cleaned_no_hyphen]
  sys.stderr.write(f"Error: Unknown tissue '{tissue_str}'.\n")
  sys.exit(1)


def _dedupe_case_insensitive(items):
  """Deduplicates strings case-insensitively, keeping first-seen casing."""
  seen = set()
  unique = []
  for item in items:
    key = item.lower()
    if key not in seen:
      seen.add(key)
      unique.append(item)
  return unique


def _split_csv_tokens(raw):
  """Splits a comma-separated CLI argument into unique non-empty tokens."""
  tokens = _dedupe_case_insensitive(
      cleaned for part in raw.split(',') if (cleaned := part.strip())
  )
  if not tokens:
    sys.stderr.write('Error: Expected at least one non-empty identifier.\n')
    sys.exit(2)
  return tokens


def _match_gene_entry(query_id, entries):
  """Returns the exact GENCODE ID, symbol, or base-ID match."""
  query_lower = query_id.lower()
  for entry in entries:
    if (entry.get('gencodeId') or '').lower() == query_lower:
      return entry
  symbol_par_y_fallback = None
  for entry in entries:
    if (entry.get('geneSymbol') or '').lower() == query_lower:
      if not (entry.get('gencodeId') or '').lower().endswith('_par_y'):
        return entry
      if symbol_par_y_fallback is None:
        symbol_par_y_fallback = entry
  if symbol_par_y_fallback is not None:
    return symbol_par_y_fallback
  query_base = query_lower.split('.', 1)[0]
  query_par_y = query_lower.endswith('_par_y')
  for entry in entries:
    cand_full = (entry.get('gencodeId') or '').lower()
    cand_base = cand_full.split('.', 1)[0]
    if (
        cand_base
        and cand_base == query_base
        and cand_full.endswith('_par_y') == query_par_y
    ):
      return entry
  return None


def _format_gene_entry(entry, dataset_id, version):
  """Formats a GTEx reference/gene record for resolve-gencode-id output."""
  return {
      'gene_symbol': entry.get('geneSymbol'),
      'gencode_id': entry.get('gencodeId'),
      'dataset_id': dataset_id,
      'gencode_version': version,
      'chromosome': entry.get('chromosome'),
      'start': entry.get('start'),
      'end': entry.get('end'),
      'gene_type': entry.get('geneType'),
  }


def _resolve_gencode_id_for_dataset(
    gene_id_or_symbol, dataset_id=DATASET_ID, gencode_version=None
):
  """Resolves a gene symbol or Ensembl ID to its dataset-specific gene entry."""
  version = gencode_version or DATASET_TO_GENCODE_VERSION.get(
      dataset_id, DEFAULT_GENCODE_VERSION
  )
  url = f'{BASE_URL}/reference/gene'
  query_id = gene_id_or_symbol.strip()
  data = _fetch_paginated(url, {'geneId': query_id, 'gencodeVersion': version})
  if not data and query_id.upper().startswith('ENSG') and '.' in query_id:
    base_id = query_id.split('.', 1)[0]
    data = _fetch_paginated(url, {'geneId': base_id, 'gencodeVersion': version})
  return _match_gene_entry(query_id, data)


def _resolve_gencode_batch(tokens, dataset_id=DATASET_ID, gencode_version=None):
  """Resolves multiple gene symbols/IDs in batches of up to 250 items."""
  version = gencode_version or DATASET_TO_GENCODE_VERSION.get(
      dataset_id, DEFAULT_GENCODE_VERSION
  )
  url = f'{BASE_URL}/reference/gene'
  resolved = {}
  retry_tokens = []
  for i in range(0, len(tokens), _MAX_BATCH_SIZE):
    chunk = tokens[i : i + _MAX_BATCH_SIZE]
    chunk_entries = _fetch_paginated(
        url, {'geneId': chunk, 'gencodeVersion': version}
    )
    for tok in chunk:
      match = _match_gene_entry(tok, chunk_entries)
      if match:
        resolved[tok] = match
      elif tok.upper().startswith('ENSG') and '.' in tok:
        retry_tokens.append(tok)

  if retry_tokens:
    by_base: dict[str, list[str]] = {}
    for tok in retry_tokens:
      by_base.setdefault(tok.split('.', 1)[0].lower(), []).append(tok)
    base_ids = _dedupe_case_insensitive(
        t.split('.', 1)[0] for t in retry_tokens
    )
    for i in range(0, len(base_ids), _MAX_BATCH_SIZE):
      chunk = base_ids[i : i + _MAX_BATCH_SIZE]
      retry_entries = _fetch_paginated(
          url, {'geneId': chunk, 'gencodeVersion': version}
      )
      for base_id in chunk:
        for tok in by_base[base_id.lower()]:
          match = _match_gene_entry(tok, retry_entries)
          if match:
            resolved[tok] = match

  return resolved


def resolve_gencode_id(
    gene_symbol, output_file, dataset_id=DATASET_ID, gencode_version=None
):
  """Maps one or comma-separated gene symbols/IDs to versioned GENCODE IDs."""
  tokens = _split_csv_tokens(gene_symbol)
  version = gencode_version or DATASET_TO_GENCODE_VERSION.get(
      dataset_id, DEFAULT_GENCODE_VERSION
  )
  if len(tokens) == 1:
    best_match = _resolve_gencode_id_for_dataset(
        tokens[0], dataset_id=dataset_id, gencode_version=version
    )
    if not best_match:
      sys.stderr.write(f"Error: Could not find GENCODE ID for '{tokens[0]}'.\n")
      sys.exit(1)
    result = _format_gene_entry(best_match, dataset_id, version)
  else:
    resolved = _resolve_gencode_batch(
        tokens, dataset_id=dataset_id, gencode_version=version
    )
    missing = [tok for tok in tokens if tok not in resolved]
    if missing:
      sys.stderr.write(
          f"Error: Could not find GENCODE ID for: {', '.join(missing)}.\n"
      )
      sys.exit(1)
    result = [
        _format_gene_entry(resolved[tok], dataset_id, version) for tok in tokens
    ]

  with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(result, f, indent=2)
    f.write('\n')


def get_median_expression(
    gencode_id, tissues, output_file, dataset_id=DATASET_ID
):
  """Returns median expression (TPM) for one or comma-separated genes."""
  tokens = _split_csv_tokens(gencode_id)
  url = f'{BASE_URL}/expression/medianGeneExpression'
  base_params = {'datasetId': dataset_id}

  if tissues:
    tissue_list = [t.strip() for t in tissues.split(',')]
    resolved_tissues = [
        resolve_tissue(t, dataset_id=dataset_id) for t in tissue_list
    ]
    # The API accepts multiple tissueSiteDetailId parameters.
    # urllib.urlencode with doseq=True handles list correctly.
    base_params['tissueSiteDetailId'] = resolved_tissues

  if len(tokens) == 1:
    single_id = tokens[0]
    params = {'gencodeId': single_id, **base_params}
    data = _fetch_paginated(url, params)
    if not data:
      resolved_entry = _resolve_gencode_id_for_dataset(
          single_id, dataset_id=dataset_id
      )
      resolved_id = resolved_entry.get('gencodeId') if resolved_entry else None
      if resolved_id and resolved_id != single_id:
        params['gencodeId'] = resolved_id
        data = _fetch_paginated(url, params)
  else:
    data = []
    for i in range(0, len(tokens), _MAX_BATCH_SIZE):
      chunk = tokens[i : i + _MAX_BATCH_SIZE]
      data.extend(_fetch_paginated(url, {'gencodeId': chunk, **base_params}))

    returned_lower = {
        row['gencodeId'].lower() for row in data if row.get('gencodeId')
    }
    missing = [tok for tok in tokens if tok.lower() not in returned_lower]
    if missing:
      resolved = _resolve_gencode_batch(missing, dataset_id=dataset_id)
      unresolved = [
          tok
          for tok in missing
          if not (resolved.get(tok) or {}).get('gencodeId')
      ]
      if unresolved:
        sys.stderr.write(
            f"Error: Could not find GENCODE ID for: {', '.join(unresolved)}.\n"
        )
        sys.exit(1)
      retry_ids = list(
          dict.fromkeys(
              resolved[tok]['gencodeId']
              for tok in missing
              if resolved[tok]['gencodeId'] != tok
              and resolved[tok]['gencodeId'].lower() not in returned_lower
          )
      )
      for i in range(0, len(retry_ids), _MAX_BATCH_SIZE):
        chunk = retry_ids[i : i + _MAX_BATCH_SIZE]
        data.extend(_fetch_paginated(url, {'gencodeId': chunk, **base_params}))
      final_lower = {
          row['gencodeId'].lower() for row in data if row.get('gencodeId')
      }
      no_expr = [
          tok
          for tok in missing
          if resolved[tok]['gencodeId'].lower() not in final_lower
      ]
      if no_expr:
        sys.stderr.write(
            'Warning: No median expression data returned for:'
            f" {', '.join(no_expr)}.\n"
        )

  with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2)
    f.write('\n')


def get_top_expressed_tissues(
    gencode_id, n, output_file, dataset_id=DATASET_ID
):
  """Returns the top N tissues by median expression (TPM) for a gene."""
  url = f'{BASE_URL}/expression/medianGeneExpression'
  params = {'gencodeId': gencode_id, 'datasetId': dataset_id}

  data = _fetch_paginated(url, params)
  if not data:
    resolved_entry = _resolve_gencode_id_for_dataset(
        gencode_id, dataset_id=dataset_id
    )
    resolved_id = resolved_entry.get('gencodeId') if resolved_entry else None
    if resolved_id and resolved_id != gencode_id:
      params['gencodeId'] = resolved_id
      data = _fetch_paginated(url, params)
  # Sort by median expression, descending
  sorted_data = sorted(data, key=lambda x: x.get('median', 0), reverse=True)

  top_n = sorted_data[:n]
  with open(output_file, 'w') as f:
    json.dump(top_n, f, indent=2)


def get_gene_eqtls(gencode_id, tissues, output_file, dataset_id=DATASET_ID):
  """Returns all significant eQTLs for a gene across tissues."""
  url = f'{BASE_URL}/association/singleTissueEqtl'
  params = {'gencodeId': gencode_id, 'datasetId': dataset_id}

  if tissues:
    tissue_list = [t.strip() for t in tissues.split(',')]
    resolved_tissues = [
        resolve_tissue(t, dataset_id=dataset_id) for t in tissue_list
    ]
    params['tissueSiteDetailId'] = resolved_tissues

  data = _fetch_paginated(url, params)
  if not data:
    resolved_entry = _resolve_gencode_id_for_dataset(
        gencode_id, dataset_id=dataset_id
    )
    resolved_id = resolved_entry.get('gencodeId') if resolved_entry else None
    if resolved_id and resolved_id != gencode_id:
      params['gencodeId'] = resolved_id
      data = _fetch_paginated(url, params)

  with open(output_file, 'w') as f:
    json.dump(data, f, indent=2)


def get_eqtls_in_region(
    chromosome, start, end, tissue, output_file, dataset_id=DATASET_ID
):
  """Returns all significant eQTLs for a region in a tissue."""
  url = f'{BASE_URL}/association/singleTissueEqtlByLocation'
  resolved_tissue = resolve_tissue(tissue, dataset_id=dataset_id)

  params = {
      'chromosome': chromosome,
      'start': start,
      'end': end,
      'tissueSiteDetailId': resolved_tissue,
      'datasetId': dataset_id,
  }

  # This endpoint is NOT paginated per API docs and does not return paging_info.
  data = _fetch(url, params)

  with open(output_file, 'w') as f:
    json.dump(data, f, indent=2)


def main():
  parser = argparse.ArgumentParser(description='GTEx Portal API V2 CLI')
  subparsers = parser.add_subparsers(dest='command', required=True)

  dataset_help = (
      "GTEx dataset ID (e.g. 'gtex_v10' [GENCODE v39, default] or 'gtex_v8'"
      ' [GENCODE v26])'
  )

  p_resolve = subparsers.add_parser(
      'resolve-gencode-id',
      help=(
          'Map one or comma-separated gene symbols/IDs to versioned GENCODE IDs'
      ),
  )
  p_resolve.add_argument(
      'gene_symbol',
      help='Gene symbol/ID or comma-separated list (e.g. TNF or TNF,TP53)',
  )
  p_resolve.add_argument('--dataset-id', default=DATASET_ID, help=dataset_help)
  p_resolve.add_argument(
      '--gencode-version',
      default=None,
      help=(
          "GENCODE version override (defaults to 'v39' for gtex_v10 or 'v26'"
          ' for gtex_v8)'
      ),
  )
  p_resolve.add_argument('--output', default='/tmp/gtex_output.json')

  p_median = subparsers.add_parser(
      'get-median-expression', help='Get median expression (TPM)'
  )
  p_median.add_argument(
      'gencode_id',
      help='Versioned GENCODE ID or comma-separated list of IDs',
  )
  p_median.add_argument('--tissues', help='Comma-separated list of tissue IDs')
  p_median.add_argument('--dataset-id', default=DATASET_ID, help=dataset_help)
  p_median.add_argument('--output', default='/tmp/gtex_output.json')

  p_top = subparsers.add_parser(
      'get-top-expressed-tissues', help='Get top expressed tissues for a gene'
  )
  p_top.add_argument('gencode_id', help='Versioned GENCODE ID')
  p_top.add_argument(
      '--n', type=int, default=5, help='Number of tissues to return'
  )
  p_top.add_argument('--dataset-id', default=DATASET_ID, help=dataset_help)
  p_top.add_argument('--output', default='/tmp/gtex_output.json')

  p_eqtls = subparsers.add_parser(
      'get-gene-eqtls', help='Get all significant eQTLs for a gene'
  )
  p_eqtls.add_argument('gencode_id', help='Versioned GENCODE ID')
  p_eqtls.add_argument('--tissues', help='Comma-separated list of tissue IDs')
  p_eqtls.add_argument('--dataset-id', default=DATASET_ID, help=dataset_help)
  p_eqtls.add_argument('--output', default='/tmp/gtex_output.json')

  p_region = subparsers.add_parser(
      'get-eqtls-in-region', help='Get significant eQTLs in a region'
  )
  p_region.add_argument('chromosome', help='Chromosome (e.g. chr17)')
  p_region.add_argument('start', type=int, help='Start position')
  p_region.add_argument('end', type=int, help='End position')
  p_region.add_argument('tissue_id', help='Target tissue ID')
  p_region.add_argument('--dataset-id', default=DATASET_ID, help=dataset_help)
  p_region.add_argument('--output', default='/tmp/gtex_output.json')

  args = parser.parse_args()

  if args.command == 'resolve-gencode-id':
    resolve_gencode_id(
        args.gene_symbol,
        args.output,
        dataset_id=args.dataset_id,
        gencode_version=args.gencode_version,
    )
  elif args.command == 'get-median-expression':
    get_median_expression(
        args.gencode_id,
        args.tissues,
        args.output,
        dataset_id=args.dataset_id,
    )
  elif args.command == 'get-top-expressed-tissues':
    get_top_expressed_tissues(
        args.gencode_id,
        args.n,
        args.output,
        dataset_id=args.dataset_id,
    )
  elif args.command == 'get-gene-eqtls':
    get_gene_eqtls(
        args.gencode_id,
        args.tissues,
        args.output,
        dataset_id=args.dataset_id,
    )
  elif args.command == 'get-eqtls-in-region':
    get_eqtls_in_region(
        args.chromosome,
        args.start,
        args.end,
        args.tissue_id,
        args.output,
        dataset_id=args.dataset_id,
    )
  else:
    parser.print_help()


if __name__ == '__main__':
  main()
