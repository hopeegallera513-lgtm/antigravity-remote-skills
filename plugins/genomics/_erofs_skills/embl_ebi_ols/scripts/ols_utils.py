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

# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "polite-http>=0.1.4",
# ]
# ///

"""Shared utilities for OLS skill scripts.

Provides common functions for HTTP requests with retry logic, JSON output
handling, OBO ID to IRI conversion, and paginated OLS4 relation lookups.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import json
import logging
import posixpath
import sys
from typing import Any, NoReturn
import urllib.parse

from polite_http import http_client

REQUEST_TIMEOUT_S = 20.0
MAX_RETRIES = 3
DEFAULT_MAX_RELATION_PAGES = 50
BASE_URL = "https://www.ebi.ac.uk/ols4/api"
_BASE_PARSED = urllib.parse.urlsplit(BASE_URL)
_BASE_PATH = posixpath.normpath(_BASE_PARSED.path)
CLIENT = http_client.HttpClient(
    BASE_URL,
    qps=5.0,
    timeout=REQUEST_TIMEOUT_S,
    max_retries=MAX_RETRIES,
)

# Emit polite_http's INFO retry logs to stderr so retries are visible.
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

OBO_PREFIX_TO_ONTOLOGY: dict[str, str] = {
    "GO": "go",
    "DOID": "doid",
    "EFO": "efo",
    "HP": "hp",
    "CHEBI": "chebi",
    "MONDO": "mondo",
    "NCIT": "ncit",
    "CL": "cl",
    "UBERON": "uberon",
    "SO": "so",
    "PR": "pr",
    "PATO": "pato",
    "MP": "mp",
    "OBI": "obi",
    "BFO": "bfo",
    "IAO": "iao",
    "ENVO": "envo",
    "PO": "po",
    "CLO": "clo",
    "DUO": "duo",
}


def write_output(data: Mapping[str, Any], output_path: str | None) -> None:
  """Write `data` as indented JSON to `output_path`, or print to stdout."""
  text = json.dumps(data, indent=2)
  if output_path:
    with open(output_path, "w", encoding="utf-8") as f:
      f.write(text)
    print(f"Results saved to {output_path}", file=sys.stderr)
  else:
    print(text)


def obo_id_to_iri(obo_id: str) -> str:
  """Convert an OBO-style ID (e.g. 'GO:0005634') to its canonical IRI."""
  return "http://purl.obolibrary.org/obo/" + obo_id.strip().replace(":", "_")


def double_encode_iri(iri: str) -> str:
  """Double-URL-encode an IRI for use in OLS API path segments."""
  return urllib.parse.quote(urllib.parse.quote(iri, safe=""), safe="")


def _encode_path_segment(segment: str) -> str:
  """Percent-encode a single URL path segment."""
  return urllib.parse.quote(segment, safe="")


def _resolve_api_url(url: str, *, base: str = f"{BASE_URL}/") -> str | None:
  """Resolve `url` against `base` and verify it stays under `BASE_URL`."""
  stripped = url.strip()
  if not stripped:
    return None
  if stripped[:7].lower() == "http://":
    stripped = "https://" + stripped[7:]
  parsed = urllib.parse.urlsplit(stripped)
  if not parsed.scheme and not parsed.netloc:
    stripped = urllib.parse.urljoin(base, stripped)
    parsed = urllib.parse.urlsplit(stripped)
  scheme = parsed.scheme.lower()
  netloc = parsed.netloc.lower()
  if scheme != _BASE_PARSED.scheme or netloc != _BASE_PARSED.netloc:
    return None
  norm_path = posixpath.normpath(parsed.path or "/")
  if norm_path != _BASE_PATH and not norm_path.startswith(f"{_BASE_PATH}/"):
    return None
  if parsed.path.endswith("/") and norm_path != "/":
    norm_path += "/"
  return urllib.parse.urlunsplit((scheme, netloc, norm_path, parsed.query, ""))


def resolve_ontology(obo_id: str, ontology: str | None) -> str:
  """Return the ontology slug from an explicit value or the OBO ID prefix."""
  cleaned_ontology = ontology.strip().lower() if ontology else ""
  if cleaned_ontology:
    return cleaned_ontology
  prefix = obo_id.strip().split(":", maxsplit=1)[0].upper()
  return OBO_PREFIX_TO_ONTOLOGY.get(prefix, prefix.lower())


def resolve_entity_target(
    *,
    obo_id: str | None,
    iri: str | None,
    ontology: str | None,
    output_path: str | None,
) -> tuple[str, str]:
  """Resolve `(ontology, iri)` from CLI `--obo_id` or `--iri`/`--ontology`."""
  cleaned_obo_id = obo_id.strip() if obo_id else ""
  if cleaned_obo_id:
    return (
        resolve_ontology(cleaned_obo_id, ontology),
        obo_id_to_iri(cleaned_obo_id),
    )
  cleaned_iri = iri.strip() if iri else ""
  if not cleaned_iri:
    error_exit("Must provide --obo_id or --iri", output_path)
  cleaned_ontology = ontology.strip().lower() if ontology else ""
  if not cleaned_ontology:
    error_exit("--ontology is required when using --iri", output_path)
  return cleaned_ontology, cleaned_iri


def entity_url(*, ontology: str, collection: str, iri: str) -> str:
  """Return the path-encoded OLS v1 URL for an entity."""
  encoded_onto = _encode_path_segment(ontology)
  encoded_collection = _encode_path_segment(collection)
  encoded_iri = double_encode_iri(iri)
  return (
      f"{BASE_URL}/ontologies/{encoded_onto}/{encoded_collection}/{encoded_iri}"
  )


def relation_link_url(
    *,
    ontology: str,
    collection: str,
    iri: str,
    relation: str,
    links: Mapping[str, Any] | None,
) -> str:
  """Return the HTTPS HAL `_links[relation]` URL, or a path-encoded fallback."""
  link = links.get(relation) if isinstance(links, Mapping) else None
  href = link.get("href") if isinstance(link, Mapping) else None
  if isinstance(href, str):
    resolved = _resolve_api_url(href)
    if resolved is not None:
      return resolved
  base_entity = entity_url(ontology=ontology, collection=collection, iri=iri)
  return f"{base_entity}/{_encode_path_segment(relation)}"


def _fetch_json_or_none(url: str) -> Any:
  """Fetch JSON from `url`, returning `None` on HTTP 404."""
  try:
    return CLIENT.fetch_json(url)
  except http_client.HttpError as err:
    if err.status_code == 404:
      return None
    raise


def _match_entry(entries: Any, *, iri: str) -> dict[str, Any] | None:
  """Return the dict in `entries` matching `iri`, or `None` if absent."""
  if not isinstance(entries, list):
    return None
  for entry in entries:
    if isinstance(entry, dict) and entry.get("iri") == iri:
      return entry
  return None


def fetch_entity(
    *, ontology: str, collection: str, iri: str
) -> dict[str, Any] | None:
  """Fetch an OLS v1 entity via `?iri=`, returning `None` if absent (404/empty).

  Args:
    ontology: Lowercase ontology slug (e.g. `"uberon"`, `"go"`, `"iao"`).
    collection: OLS v1 collection name (`"terms"`, `"properties"`, or
      `"individuals"`).
    iri: Full entity IRI.

  Returns:
    The matching entity dictionary from `_embedded[collection]`, or `None` when
    the server returns HTTP 404 or no entry matches `iri`.
  """
  encoded_onto = _encode_path_segment(ontology)
  encoded_collection = _encode_path_segment(collection)
  query = urllib.parse.urlencode({"iri": iri})
  payload = _fetch_json_or_none(
      f"{BASE_URL}/ontologies/{encoded_onto}/{encoded_collection}?{query}"
  )
  embedded = payload.get("_embedded") if isinstance(payload, Mapping) else None
  entries = embedded.get(collection) if isinstance(embedded, Mapping) else None
  return _match_entry(entries, iri=iri)


def fetch_relation(
    *,
    ontology: str,
    collection: str,
    iri: str,
    relation: str,
    links: Mapping[str, Any] | None,
    embedded_keys: str | Sequence[str] = ("terms",),
    query_param: bool = False,
    max_pages: int = DEFAULT_MAX_RELATION_PAGES,
    errors: dict[str, str] | None = None,
) -> list[dict[str, str]]:
  """Fetch related OLS entities via `?iri=` or a paginated HAL `_links` URL.

  Args:
    ontology: Lowercase ontology slug.
    collection: OLS v1 collection name (`"terms"`, `"properties"`, or
      `"individuals"`).
    iri: Full entity IRI.
    relation: Relation name (e.g. `"parents"`, `"hierarchicalParents"`,
      `"types"`).
    links: `_links` dictionary from the v1 entity response, or `None`.
    embedded_keys: `_embedded` key(s) to read from paginated HAL responses.
    query_param: When True, query `/ontologies/{ontology}/{relation}?iri=...`.
    max_pages: Maximum number of HAL pages to fetch before truncating.
    errors: Optional dictionary populated with `errors[relation]` whenever
      fetching fails or pagination stops early (unexpected URL, cycle, or
      `max_pages` cap).

  Returns:
    List of `{"iri", "label", "obo_id"}` dictionaries collected across pages
    (preserving earlier pages on mid-pagination failures or truncation).

  Raises:
    ValueError: If `max_pages` is less than 1.
  """
  if max_pages < 1:
    raise ValueError(f"max_pages must be >= 1, got {max_pages}")

  def _record_error(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)
    if errors is not None:
      errors[relation] = message

  if query_param:
    encoded_onto = _encode_path_segment(ontology)
    encoded_rel = _encode_path_segment(relation)
    query = urllib.parse.urlencode({"iri": iri})
    rel_url = f"{BASE_URL}/ontologies/{encoded_onto}/{encoded_rel}?{query}"
  else:
    rel_url = relation_link_url(
        ontology=ontology,
        collection=collection,
        iri=iri,
        relation=relation,
        links=links,
    )
  keys = (embedded_keys,) if isinstance(embedded_keys, str) else embedded_keys
  items: list[dict[str, str]] = []
  seen_urls: set[str] = set()
  base_url = f"{BASE_URL}/"
  next_url: str | None = rel_url
  pages_fetched = 0

  while next_url:
    resolved_url = _resolve_api_url(next_url, base=base_url)
    if resolved_url is None:
      _record_error(
          f"Stopped paginating relation '{relation}' at unexpected URL "
          f"{next_url!r} after {pages_fetched} page(s)"
      )
      break
    if resolved_url in seen_urls:
      _record_error(
          f"Stopped paginating relation '{relation}' at repeated URL "
          f"{resolved_url!r} after {pages_fetched} page(s)"
      )
      break
    if pages_fetched >= max_pages:
      _record_error(
          f"Truncated relation '{relation}' after {max_pages} page(s); "
          "additional pages remain"
      )
      break
    seen_urls.add(resolved_url)
    base_url = resolved_url

    try:
      payload = CLIENT.fetch_json(resolved_url)
    except http_client.HttpError as err:
      if pages_fetched > 0:
        _record_error(
            f"Failed to fetch relation '{relation}' after {pages_fetched} "
            f"page(s) (returning partial results): {err}"
        )
      else:
        _record_error(f"Failed to fetch relation '{relation}': {err}")
      break

    pages_fetched += 1
    embedded = (
        payload.get("_embedded") if isinstance(payload, Mapping) else None
    )
    entries = None
    if isinstance(embedded, Mapping):
      for key in keys:
        candidate = embedded.get(key)
        if isinstance(candidate, list) and candidate:
          entries = candidate
          break
    if entries:
      items.extend(
          {
              "iri": entry.get("iri") or "",
              "label": entry.get("label") or "",
              "obo_id": entry.get("obo_id") or "",
          }
          for entry in entries
          if isinstance(entry, Mapping)
      )
    page_links = payload.get("_links") if isinstance(payload, Mapping) else None
    next_link = (
        page_links.get("next") if isinstance(page_links, Mapping) else None
    )
    href = next_link.get("href") if isinstance(next_link, Mapping) else None
    next_url = href if isinstance(href, str) and href.strip() else None

  return items


def error_exit(message: str, output_path: str | None = None) -> NoReturn:
  """Write a JSON error object and exit with status 1."""
  write_output({"status": "error", "message": message}, output_path)
  sys.exit(1)
