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
# requires-python = ">=3.11"
# dependencies = [
#   "alphagenome>=2.1.0",
#   "grpcio",
#   "pandas",
#   "polite-http>=0.1.4",
#   "python-dotenv",
#   "pyarrow",
# ]
# ///
"""Read-only reference sequence, GENCODE gene, and AG2 condition helper."""

import argparse
import dataclasses
import http.client
import io
import os
import pathlib
import re
import sys
import tempfile
import types

from alphagenome.models.v2 import dna_client
import dotenv
import grpc
import pandas as pd
from polite_http import http_client

_CLIENT_TIMEOUT_S = 30.0
_GCS_BASE_URL = 'https://storage.googleapis.com/alphagenome/reference/gencode/'
_HTTP_CLIENT = http_client.HttpClient(
    _GCS_BASE_URL,
    qps=5.0,
    max_retries=3,
    backoff_max=15.0,
)
_FASTA_SPECS = types.MappingProxyType({
    'human': (
        'hg38/GRCh38.p13.genome.fa.fai',
        'hg38/GRCh38.p13.genome.fa',
        'grch38_ref',
    ),
    'mouse': (
        'mm10/GRCm38.p6.genome.fa.fai',
        'mm10/GRCm38.p6.genome.fa',
        'mm10_ref',
    ),
})
_GTF_URLS = types.MappingProxyType({
    'human': 'hg38/gencode.v46.annotation.gtf.gz.feather',
    'mouse': 'mm10/gencode.vM23.annotation.gtf.gz.feather',
})
_GTF_COLS = (
    'Chromosome',
    'Start',
    'End',
    'Strand',
    'Feature',
    'Frame',
    'gene_name',
    'gene_id',
    'gene_type',
    'transcript_id',
    'transcript_type',
    'tag',
)
_RC_TABLE = str.maketrans('ACGTNacgtn', 'TGCANtgcan')
_CONDITION_METADATA_COLS = ('condition', 'biosample_type', 'biosample_name')
_IMPUTATION_MODES = ('observed', 'imputed_supported', 'imputed_exploratory')
_APPRIS_RE = re.compile(r'appris_principal_(\d+)')
_ENSEMBL_VERSION_RE = re.compile(r'\.\d+(?=_|$)')
_LOCUS_RE = re.compile(
    r'(?P<chrom>[^:]+):(?P<pos>\d+)'
    r'(?:-(?P<end>\d+)|:(?P<ref>[^:>]+)>(?P<alt>[^:>]*))?'
)
_INTERVAL_RE = re.compile(r'(?P<chrom>[^:\s]+):(?P<start>\d+)-(?P<end>\d+)')


@dataclasses.dataclass(frozen=True)
class _LocusSpec:
  """Parsed 1-based genomic position, closed span, or variant."""

  chrom: str
  start_1b: int
  span: int
  ref: str | None = None
  alt: str | None = None


def _cache_file(url: str, cache_dir: pathlib.Path) -> pathlib.Path:
  """Downloads `url` atomically into `cache_dir` if not already cached."""
  cache_dir.mkdir(parents=True, exist_ok=True)
  dest = cache_dir / pathlib.PurePosixPath(url).name
  if not dest.exists():
    with tempfile.NamedTemporaryFile(
        dir=cache_dir, prefix=f'{dest.name}.', suffix='.tmp', delete=False
    ) as handle:
      tmp = pathlib.Path(handle.name)
    try:
      with tmp.open('wb') as out:
        for chunk in _HTTP_CLIENT.stream_bytes(
            url, timeout=60, chunk_size=65536
        ):
          out.write(chunk)
      tmp.replace(dest)
    except http.client.HTTPException as exc:
      tmp.unlink(missing_ok=True)
      raise http_client.HttpError(
          f'HTTP stream error caching {url}: {exc}', url=url
      ) from exc
    except BaseException:
      tmp.unlink(missing_ok=True)
      raise
  return dest


def _revcomp(seq: str) -> str:
  return seq.translate(_RC_TABLE)[::-1]


def _lookup_fai_entry(
    fai_path: pathlib.Path, chrom: str, organism: str
) -> tuple[int, int, int, int]:
  """Returns `(seq_len, offset, line_bases, line_width)` for `chrom`."""
  for line in fai_path.read_text(encoding='utf-8').splitlines():
    cols = line.split('\t')
    if cols[0] == chrom and len(cols) >= 5:
      return (int(cols[1]), int(cols[2]), int(cols[3]), int(cols[4]))
  raise ValueError(f'Chromosome {chrom!r} not found in {organism} .fai.')


def _fetch_ref_seq(
    chrom: str,
    start_1b: int,
    end_1b: int,
    organism: str,
    cache_dir: pathlib.Path,
) -> str:
  """Fetches a 1-based inclusive reference slice via cached `.fai` + `Range`."""
  if start_1b < 1 or end_1b < start_1b:
    raise ValueError(
        f'Invalid 1-based inclusive range: {chrom}:{start_1b}-{end_1b}.'
    )
  fai_url, fa_url, _ = _FASTA_SPECS[organism]
  fai_path = _cache_file(fai_url, cache_dir)
  seq_len, offset, line_bases, line_width = _lookup_fai_entry(
      fai_path, chrom, organism
  )
  s0 = start_1b - 1
  e0 = min(seq_len, end_1b)
  if s0 >= e0:
    raise ValueError(
        f'Requested slice {chrom}:{start_1b}-{end_1b} is out of bounds for'
        f' length {seq_len}.'
    )
  b0 = offset + (s0 // line_bases) * line_width + (s0 % line_bases)
  b1 = offset + ((e0 - 1) // line_bases) * line_width + ((e0 - 1) % line_bases)
  expected_bytes = b1 - b0 + 1
  chunks: list[bytes] = []
  total_bytes = 0
  stream = _HTTP_CLIENT.stream_bytes(
      fa_url,
      headers={
          'Range': f'bytes={b0}-{b1}',
          'Accept-Encoding': 'identity',
      },
      timeout=30,
      chunk_size=min(expected_bytes + 1, 65536),
  )
  try:
    for chunk in stream:
      chunks.append(chunk)
      total_bytes += len(chunk)
      if total_bytes > expected_bytes:
        raise RuntimeError(
            f'Expected {expected_bytes} bytes from FASTA range, got'
            f' >{expected_bytes} (server may have ignored Range header).'
        )
  except http.client.HTTPException as exc:
    raise http_client.HttpError(
        f'HTTP stream error fetching FASTA range {fa_url}: {exc}', url=fa_url
    ) from exc
  finally:
    close_fn = getattr(stream, 'close', None)
    if callable(close_fn):
      close_fn()
  if total_bytes != expected_bytes:
    raise RuntimeError(
        f'Expected {expected_bytes} bytes from FASTA range, got {total_bytes}.'
    )
  return b''.join(chunks).decode('ascii').replace('\n', '').replace('\r', '')


def _parse_locus(locus: str) -> _LocusSpec:
  """Parses `chr:pos`, `chr:start-end`, or `chr:pos:ref>alt` (1-based)."""
  match = _LOCUS_RE.fullmatch(locus)
  if match is None:
    raise ValueError(
        'Expected locus chr:pos, chr:start-end, or chr:pos:ref>alt, got'
        f' {locus!r}.'
    )
  chrom = match.group('chrom')
  start_1b = int(match.group('pos'))
  if start_1b < 1:
    raise ValueError(f'Position must be >= 1 (1-based), got {start_1b}.')
  if (end_str := match.group('end')) is not None:
    end_1b = int(end_str)
    if end_1b < start_1b:
      raise ValueError(f'Invalid 1-based inclusive range in locus {locus!r}.')
    return _LocusSpec(
        chrom=chrom, start_1b=start_1b, span=end_1b - start_1b + 1
    )
  if (ref := match.group('ref')) is not None:
    ref_up = ref.upper()
    alt_up = (match.group('alt') or '').upper()
    return _LocusSpec(
        chrom=chrom, start_1b=start_1b, span=len(ref_up), ref=ref_up, alt=alt_up
    )
  return _LocusSpec(chrom=chrom, start_1b=start_1b, span=1)


def cmd_ref_seq(args: argparse.Namespace, out: io.TextIOBase) -> None:
  """Verifies GRCh38/mm10 REF allele and prints +/- strand sequence context."""
  if args.flank < 0:
    raise ValueError(f'--flank must be >= 0, got {args.flank}.')
  spec = _parse_locus(args.locus)
  win_start = max(1, spec.start_1b - args.flank)
  win_end = spec.start_1b + spec.span - 1 + args.flank
  seq = _fetch_ref_seq(
      spec.chrom, win_start, win_end, args.organism, args.cache_dir
  ).upper()
  rel = spec.start_1b - win_start
  if rel + spec.span > len(seq):
    raise ValueError(
        f'Position {spec.chrom}:{spec.start_1b} (+{spec.span} bp) exceeds'
        ' chromosome length.'
    )
  obs_ref = seq[rel : rel + spec.span]
  left, right = seq[:rel], seq[rel + spec.span :]
  actual_end = win_start + len(seq) - 1
  _, _, ref_label = _FASTA_SPECS[args.organism]
  print(
      f'locus={args.locus} window={spec.chrom}:{win_start}-{actual_end}'
      ' (1-based)',
      file=out,
  )
  match_str = (
      f' ref_match={obs_ref == spec.ref}' if spec.ref is not None else ''
  )
  print(f'{ref_label}={obs_ref}{match_str}', file=out)
  print(f'+ REF: {left}[{obs_ref}]{right}', file=out)
  print(
      f'- REF: {_revcomp(right)}[{_revcomp(obs_ref)}]{_revcomp(left)}', file=out
  )
  if spec.alt is not None:
    print(f'+ ALT: {left}[{spec.alt}]{right}', file=out)
    print(
        f'- ALT: {_revcomp(right)}[{_revcomp(spec.alt)}]{_revcomp(left)}',
        file=out,
    )


def _select_canonical_transcript(txs: pd.DataFrame) -> pd.Series | None:
  """Selects canonical transcript: MANE > Ensembl > APPRIS > longest coding."""
  if txs.empty:
    return None
  tags = txs['tag'].fillna('')
  for marker in ('MANE_Select', 'Ensembl_canonical'):
    sub = txs[tags.str.contains(marker, regex=False)]
    if not sub.empty:
      return sub.iloc[0]

  def _appris_rank(tag_str: str) -> int:
    ranks = [int(m) for m in _APPRIS_RE.findall(tag_str)]
    return min(ranks) if ranks else 999

  ranked = txs.assign(
      _appris=tags.map(_appris_rank),
      _len=txs['End'].astype(int) - txs['Start'].astype(int),
      _is_pc=txs['transcript_type'].fillna('') == 'protein_coding',
      _is_basic=tags.str.contains('basic', regex=False),
  )
  appris = ranked[ranked['_appris'] < 999]
  if not appris.empty:
    return appris.sort_values(
        ['_appris', '_len'], ascending=[True, False]
    ).iloc[0]
  pc = ranked[ranked['_is_pc']]
  if not pc.empty:
    return pc.sort_values(['_is_basic', '_len'], ascending=[False, False]).iloc[
        0
    ]
  return ranked.sort_values('_len', ascending=False).iloc[0]


def _match_gene_rows(genes: pd.DataFrame, query: str) -> pd.DataFrame:
  """Matches `query` by exact/casefold symbol or exact/unversioned Ensembl ID."""
  exact = genes[genes['gene_name'] == query]
  if not exact.empty:
    return exact
  folded = genes[genes['gene_name'].str.casefold() == query.casefold()]
  if not folded.empty:
    return folded
  exact_id = genes[genes['gene_id'] == query]
  if not exact_id.empty:
    return exact_id
  stripped_query = _ENSEMBL_VERSION_RE.sub('', query)
  return genes[
      genes['gene_id'].str.replace(_ENSEMBL_VERSION_RE, '', regex=True)
      == stripped_query
  ]


def _parse_interval(interval: str) -> tuple[str, int, int]:
  """Parses a 1-based inclusive genomic interval `chr:start-end`."""
  match = _INTERVAL_RE.fullmatch(interval)
  if match is None:
    raise ValueError(
        f'Expected 1-based inclusive interval chr:start-end, got {interval!r}.'
    )
  start_1b = int(match.group('start'))
  end_1b = int(match.group('end'))
  if start_1b < 1:
    raise ValueError(f'Interval start must be >= 1 (1-based), got {start_1b}.')
  if end_1b < start_1b:
    raise ValueError(
        f'Invalid 1-based inclusive interval {interval!r}: end ({end_1b}) <'
        f' start ({start_1b}).'
    )
  return (match.group('chrom'), start_1b, end_1b)


def _match_gene_interval(
    genes: pd.DataFrame, chrom: str, start_1b: int, end_1b: int
) -> pd.DataFrame:
  """Returns genes overlapping 1-based inclusive `[start_1b, end_1b]`."""
  # GENCODE Feather rows use 0-based half-open [Start, End); convert 1-based
  # inclusive [start_1b, end_1b] to [start_1b - 1, end_1b).
  mask = (
      (genes['Chromosome'] == chrom)
      & (genes['Start'].astype(int) < end_1b)
      & (genes['End'].astype(int) > start_1b - 1)
  )
  return genes[mask].sort_values(['Start', 'End', 'gene_id'])


def _write_gene_rows(
    df: pd.DataFrame,
    rows: pd.DataFrame,
    *,
    include_exons: bool,
    out: io.TextIOBase,
) -> None:
  """Writes GENCODE gene entries and their canonical transcripts/exons."""
  sub_df = df[df['gene_id'].isin(rows['gene_id'])]
  txs_by_gene = {
      gid: grp
      for gid, grp in sub_df[sub_df['Feature'] == 'transcript'].groupby(
          'gene_id', sort=False, observed=True
      )
  }
  if include_exons:
    exons_by_tx = {
        tid: grp
        for tid, grp in sub_df[sub_df['Feature'] == 'exon'].groupby(
            'transcript_id', sort=False, observed=True
        )
    }
  else:
    exons_by_tx = {}
  for _, row in rows.iterrows():
    s1, e1 = int(row['Start']) + 1, int(row['End'])
    tss = e1 if row['Strand'] == '-' else s1
    gid = row['gene_id']
    print(
        f"{row['gene_name']}\t{gid}\t{row['Chromosome']}:{s1}-{e1}"
        f"\tstrand={row['Strand']}\ttss_1b={tss}\ttype={row['gene_type']}",
        file=out,
    )
    txs = txs_by_gene.get(gid)
    trow = _select_canonical_transcript(txs) if txs is not None else None
    if trow is not None:
      ts1, te1 = int(trow['Start']) + 1, int(trow['End'])
      ttss = te1 if trow['Strand'] == '-' else ts1
      tid = trow['transcript_id']
      print(
          f'  canonical_tx={tid}\t{trow["Chromosome"]}:{ts1}-{te1}'
          f'\ttss_1b={ttss}\ttag={trow["tag"]}',
          file=out,
      )
      if include_exons and (tx_exons := exons_by_tx.get(tid)) is not None:
        exons = tx_exons.sort_values('Start', ascending=(trow['Strand'] != '-'))
        for idx, (_, er) in enumerate(exons.iterrows(), 1):
          es1, ee1 = int(er['Start']) + 1, int(er['End'])
          print(f'    exon_{idx}\t{er["Chromosome"]}:{es1}-{ee1}', file=out)


def cmd_gene(args: argparse.Namespace, out: io.TextIOBase) -> None:
  """Looks up GENCODE gene spans, PAR copies, TSS, and canonical exons."""
  if args.interval is not None and args.queries:
    raise ValueError(
        'Specify either positional gene queries or --interval, not both.'
    )
  if args.interval is None and not args.queries:
    raise ValueError(
        'Provide at least one gene query or --interval chr:start-end.'
    )
  interval_spec = (
      _parse_interval(args.interval) if args.interval is not None else None
  )
  gtf_path = _cache_file(_GTF_URLS[args.organism], args.cache_dir)
  df = pd.read_feather(gtf_path, columns=list(_GTF_COLS))
  all_genes = df[df['Feature'] == 'gene']
  genes = (
      all_genes[all_genes['gene_type'].fillna('') == 'protein_coding']
      if args.protein_coding
      else all_genes
  )
  if interval_spec is not None:
    chrom, start_1b, end_1b = interval_spec
    sub = _match_gene_interval(genes, chrom, start_1b, end_1b)
    if sub.empty:
      if not (all_genes['Chromosome'] == chrom).any():
        raise ValueError(
            f'Chromosome {chrom!r} not found in {args.organism} GENCODE'
            ' annotation.'
        )
      print(f'NOT_FOUND\t{args.interval}', file=out)
      return
    _write_gene_rows(df, sub, include_exons=args.exons, out=out)
    return
  for query in args.queries:
    sub = _match_gene_rows(genes, query)
    if sub.empty:
      print(f'NOT_FOUND\t{query}', file=out)
      continue
    _write_gene_rows(df, sub, include_exons=args.exons, out=out)


def cmd_gtf_path(args: argparse.Namespace, out: io.TextIOBase) -> None:
  """Caches the GENCODE Feather file and prints its absolute path."""
  gtf_path = _cache_file(_GTF_URLS[args.organism], args.cache_dir)
  print(gtf_path.resolve(), file=out)


def _filter_conditions_by_query(df: pd.DataFrame, query: str) -> pd.DataFrame:
  """Filters `supported_conditions()` rows by case-insensitive substring."""
  if not query:
    return df
  needle = query.casefold()
  mask = (
      df['condition']
      .fillna('')
      .str.casefold()
      .str.contains(needle, regex=False)
      | df['biosample_name']
      .fillna('')
      .str.casefold()
      .str.contains(needle, regex=False)
      | df['biosample_type']
      .fillna('')
      .str.casefold()
      .str.contains(needle, regex=False)
  )
  return df[mask]


def _filter_conditions_by_any_modality(
    df: pd.DataFrame, mode: str
) -> pd.DataFrame:
  """Keeps rows where any modality equals `mode` and lists those modalities."""
  modality_cols = [c for c in df.columns if c not in _CONDITION_METADATA_COLS]
  hits = pd.DataFrame(
      {c: df[c].fillna('').str.lower() == mode for c in modality_cols},
      index=df.index,
  )
  keep = hits.any(axis=1)
  matching = [
      ','.join(c for c, hit in zip(modality_cols, row) if hit)
      for row in hits[keep].itertuples(index=False)
  ]
  return df[keep].assign(matching_modalities=matching)


def cmd_conditions(args: argparse.Namespace, out: io.TextIOBase) -> None:
  """Queries AlphaGenome 2 `supported_conditions()` with optional filters."""
  if args.limit <= 0:
    raise SystemExit(f'--limit must be > 0, got {args.limit}.')
  dotenv.load_dotenv(os.path.expanduser('~/.env'))
  api_key = os.environ.get('ALPHAGENOME_API_KEY')
  if not api_key:
    raise SystemExit('ALPHAGENOME_API_KEY not found in environment or ~/.env.')
  org = (
      dna_client.Organism.MUS_MUSCULUS
      if args.organism == 'mouse'
      else dna_client.Organism.HOMO_SAPIENS
  )
  try:
    client = dna_client.create(api_key, timeout=_CLIENT_TIMEOUT_S)
  except grpc.FutureTimeoutError as err:
    raise SystemExit(
        f'Timed out after {_CLIENT_TIMEOUT_S:.0f}s connecting to the'
        ' AlphaGenome API. Check network connectivity to'
        ' gdmscience.googleapis.com:443.'
    ) from err
  raw_df = client.supported_conditions(organism=org)
  queried_df = _filter_conditions_by_query(raw_df, args.query)
  base_cols = list(_CONDITION_METADATA_COLS)
  if args.modality:
    col = args.modality.lower()
    if col not in queried_df.columns or col in base_cols:
      raise SystemExit(f'Unknown modality {args.modality!r}.')
    filtered_df = (
        queried_df[queried_df[col].fillna('').str.lower() == args.mode]
        if args.mode
        else queried_df
    )
    cols = [*base_cols, col]
  elif args.mode:
    filtered_df = _filter_conditions_by_any_modality(queried_df, args.mode)
    cols = [*base_cols, 'matching_modalities']
  else:
    filtered_df = queried_df
    cols = base_cols
  print(
      filtered_df[cols].head(args.limit).to_csv(sep='\t', index=False).rstrip(),
      file=out,
  )


def _add_shared_flags(
    parser: argparse.ArgumentParser, *, is_subparser: bool
) -> None:
  """Adds `--cache-dir` and `--output` so they work before or after subcommands."""
  parser.add_argument(
      '--cache-dir',
      type=pathlib.Path,
      default=(
          argparse.SUPPRESS
          if is_subparser
          else pathlib.Path.home() / '.cache' / 'alphagenome'
      ),
      help='Directory for cached GENCODE Feather and FASTA .fai files.',
  )
  parser.add_argument(
      '--output',
      type=pathlib.Path,
      default=argparse.SUPPRESS if is_subparser else None,
      help='Optional output file path (defaults to stdout).',
  )


def build_parser() -> argparse.ArgumentParser:
  """Builds the CLI argument parser for `ag_ref.py`."""
  parser = argparse.ArgumentParser(description=__doc__)
  _add_shared_flags(parser, is_subparser=False)
  sub = parser.add_subparsers(dest='command', required=True)

  p_ref = sub.add_parser(
      'ref-seq', help='Verify GRCh38/mm10 REF & dual-strand seq.'
  )
  _add_shared_flags(p_ref, is_subparser=True)
  p_ref.add_argument(
      'locus', help='chr:pos, chr:start-end, or chr:pos:ref>alt (1-based)'
  )
  p_ref.add_argument('--flank', type=int, default=20)
  p_ref.add_argument('--organism', choices=['human', 'mouse'], default='human')
  p_ref.set_defaults(func=cmd_ref_seq)

  p_gene = sub.add_parser('gene', help='Look up GENCODE gene/MANE coordinates.')
  _add_shared_flags(p_gene, is_subparser=True)
  p_gene.add_argument(
      'queries',
      nargs='*',
      help='Gene symbol(s) or Ensembl ID(s); omit when using --interval.',
  )
  p_gene.add_argument(
      '--interval',
      default=None,
      help=(
          '1-based inclusive genomic interval chr:start-end; lists all'
          ' overlapping genes.'
      ),
  )
  p_gene.add_argument(
      '--protein-coding',
      action='store_true',
      help='Restrict results to protein_coding genes.',
  )
  p_gene.add_argument('--organism', choices=['human', 'mouse'], default='human')
  p_gene.add_argument('--exons', action='store_true')
  p_gene.set_defaults(func=cmd_gene)

  p_gtf = sub.add_parser(
      'gtf-path',
      help='Print the cached GENCODE Feather path (downloads it if missing).',
  )
  _add_shared_flags(p_gtf, is_subparser=True)
  p_gtf.add_argument('--organism', choices=['human', 'mouse'], default='human')
  p_gtf.set_defaults(func=cmd_gtf_path)

  p_cond = sub.add_parser('conditions', help='Search AG2 supported_conditions.')
  _add_shared_flags(p_cond, is_subparser=True)
  p_cond.add_argument('--query', default='')
  p_cond.add_argument('--modality', default='')
  p_cond.add_argument(
      '--mode',
      default='',
      type=str.lower,
      choices=['', *_IMPUTATION_MODES],
      help=(
          'Keep conditions with this imputation mode in --modality, or in any'
          ' modality when --modality is omitted.'
      ),
  )
  p_cond.add_argument('--organism', choices=['human', 'mouse'], default='human')
  p_cond.add_argument('--limit', type=int, default=30)
  p_cond.set_defaults(func=cmd_conditions)
  return parser


def main(argv: list[str] | None = None) -> None:
  args = build_parser().parse_args(argv)
  if args.output is not None:
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', encoding='utf-8') as handle:
      args.func(args, handle)
  else:
    args.func(args, sys.stdout)


if __name__ == '__main__':
  main(sys.argv[1:])
