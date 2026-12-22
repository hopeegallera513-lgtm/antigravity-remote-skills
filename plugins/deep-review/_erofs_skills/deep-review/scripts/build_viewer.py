"""Builds a self-contained Deep Review HTML viewer from an exported folder.

Reads a Deep Review export bundle (`review_comments.json`, plus optional
`review_report.md`, `manuscript.pdf`, and pre-rendered page images) and writes
a single self-contained HTML artifact using only the Python standard library.
"""

from __future__ import annotations

import argparse
import base64
from collections.abc import Sequence
import errno
import json
import os
import pathlib
import re
import stat
import subprocess
import sys
import tempfile
from typing import Any, TypedDict

_PageDataUrl = TypedDict('_PageDataUrl', {'page': int, 'dataUrl': str})


_MAX_JSON_BYTES = 10 * 1024 * 1024
_MAX_TEXT_BYTES = 10 * 1024 * 1024
_MAX_IMAGE_BYTES = 15 * 1024 * 1024
_MAX_EMBEDDED_PDF_BYTES = 12 * 1024 * 1024
_MAX_EMBEDDED_PDF_HTML_BYTES = 19_500_000
_MAX_TOTAL_IMAGES_BYTES = 100 * 1024 * 1024
_MAX_RASTERIZE_PAGES = 200
_PDFTOPPM_TIMEOUT_S = 60

_PAGE_IMAGE_RE = re.compile(
    r'^page[-_]?(\d+)\.(png|jpe?g|webp)$', re.IGNORECASE
)
_IMAGE_MIME_TYPES: dict[str, str] = {
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.webp': 'image/webp',
}
_SCRIPT_DATA_RE = re.compile(
    r'(<script\s+id="deep-review-data"\s+type="application/json">)(.*?)(</script>)',
    re.DOTALL,
)

_SCRIPT_DIR = pathlib.Path(__file__).parent
_DEFAULT_TEMPLATE_PATH = (
    _SCRIPT_DIR.parent / 'resources' / 'viewer_template.html'
)
_SIDECAR_UI_DIR = _SCRIPT_DIR.parents[2] / 'sidecars' / 'deep_review_viewer'
_PDFJS_VENDOR_DIR = _SIDECAR_UI_DIR / 'vendor'
_PDFJS_LIB_NAME = 'pdf.min.mjs'
_PDFJS_WORKER_NAME = 'pdf.worker.min.mjs'
_PRELOAD_TAG_RE = re.compile(
    r'<script\s+src="/preload\.js"\s*>\s*</script>\s*', re.IGNORECASE
)
_STYLES_LINK_RE = re.compile(
    r'<link\s+rel="stylesheet"\s+href="/styles\.css"\s*/?>', re.IGNORECASE
)
_APP_SCRIPT_RE = re.compile(
    r'<script\s+type="module"\s+src="/app\.mjs"\s*>\s*</script>', re.IGNORECASE
)


class _FileTooLargeError(ValueError):
  """Raised when an input file exceeds its permitted byte limit."""


def _is_os_root_dir_symlink(path: pathlib.Path, depth: int) -> bool:
  """Returns whether ``path`` is an allowed OS-managed top-level dir symlink."""
  return depth == 1 and path.is_symlink() and path.is_dir()


def _reject_symlink_ancestors(
    path: pathlib.Path,
    *,
    error_prefix: str = 'Symlinks are not allowed',
) -> pathlib.Path:
  """Rejects symlinks on ``path`` and its non-OS-root ancestor directories.

  Resolves only an allowed OS-managed top-level directory symlink prefix (for
  example, ``/var`` -> ``/private/var`` on macOS) without resolving any
  subsequent path components.

  Args:
    path: Filesystem path to validate (relative paths are anchored to CWD).
    error_prefix: Prefix for the raised ``ValueError`` message.

  Returns:
    Absolute path with only an allowed OS-managed top-level symlink prefix
    normalized.

  Raises:
    ValueError: If ``path`` contains ``..`` or traverses any non-OS-root
      symlink component.
  """
  if '..' in path.parts:
    raise ValueError(f'Path traversal is not allowed: {path}')
  abs_path = path if path.is_absolute() else (pathlib.Path.cwd() / path)
  current = pathlib.Path(abs_path.anchor)
  normalized = current
  for idx, part in enumerate(abs_path.parts[1:], start=1):
    if part in ('', '.'):
      continue
    current = current / part
    if current.is_symlink():
      # Allow OS-managed top-level root symlinks (for example, /var on macOS).
      if _is_os_root_dir_symlink(current, idx):
        normalized = current.resolve(strict=True)
        continue
      raise ValueError(f'{error_prefix}: {current}')
    normalized = normalized / part
  return normalized


def _ensure_no_symlink_components(
    path: pathlib.Path,
    root: pathlib.Path | None,
) -> pathlib.Path:
  """Verifies ``path`` has no symlink ancestors or target and stays in ``root``.

  Args:
    path: Target filesystem path to validate. Relative paths are resolved
      against the current working directory.
    root: Optional ancestor directory that ``path`` must stay within without
      traversing symlinks. Passing ``None`` still rejects symlinks on ``path``
      and any non-OS-root ancestor directory.

  Returns:
    The canonical resolved path of ``path``.

  Raises:
    ValueError: If ``root``, ``path``, or any non-OS-root ancestor or
      intermediate component is a symlink or resolves outside ``root``.
  """
  if root is not None:
    abs_root = _reject_symlink_ancestors(root)
    canonical_root = abs_root.resolve(strict=True)
    candidate = _reject_symlink_ancestors(path)
    # Check each component relative to root before resolving symlinks.
    try:
      rel = candidate.relative_to(abs_root)
    except ValueError:
      try:
        rel = candidate.relative_to(canonical_root)
      except ValueError as exc:
        raise ValueError(
            f'Path {path} escapes allowed root {canonical_root}'
        ) from exc
    current = canonical_root
    for part in rel.parts:
      if part in ('', '.'):
        continue
      if part == '..':
        raise ValueError(f'Path traversal is not allowed: {path}')
      current = current / part
      if current.is_symlink():
        raise ValueError(f'Symlinks are not allowed: {current}')
    resolved = current.resolve(strict=True)
    if resolved != canonical_root and canonical_root not in resolved.parents:
      raise ValueError(f'Path {path} resolves outside {canonical_root}')
    return resolved

  abs_path = _reject_symlink_ancestors(path)
  return abs_path.resolve(strict=True)


def _read_regular_file_bytes(
    path: pathlib.Path,
    *,
    root: pathlib.Path | None = None,
    max_bytes: int,
) -> bytes:
  """Safely reads a regular non-symlink file up to ``max_bytes``.

  Args:
    path: Path to the file to read.
    root: Optional directory root to confine ``path`` within, or ``None`` to
      allow any non-symlink regular file path.
    max_bytes: Maximum permitted file size in bytes.

  Returns:
    Raw bytes read from the file.

  Raises:
    ValueError: If the path is a symlink, escapes ``root``, is not a regular
      file, or exceeds ``max_bytes``.
    OSError: If opening or reading the file fails.
  """
  resolved = _ensure_no_symlink_components(path, root)
  flags = os.O_RDONLY
  flags |= getattr(os, 'O_NOFOLLOW', 0)
  flags |= getattr(os, 'O_NONBLOCK', 0)
  flags |= getattr(os, 'O_BINARY', 0)
  fd = os.open(resolved, flags)
  try:
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
      raise ValueError(f'Expected a regular file: {resolved}')
    if st.st_size > max_bytes:
      raise _FileTooLargeError(
          f'File {resolved} exceeds {max_bytes}-byte limit ({st.st_size} bytes)'
      )
    chunks: list[bytes] = []
    total = 0
    while True:
      chunk = os.read(fd, 65536)
      if not chunk:
        break
      total += len(chunk)
      if total > max_bytes:
        raise _FileTooLargeError(
            f'File {resolved} grew past {max_bytes}-byte limit'
        )
      chunks.append(chunk)
    return b''.join(chunks)
  finally:
    os.close(fd)


def mime_for_image(path: pathlib.Path) -> str:
  """Returns the image MIME type for a supported page image filename.

  Args:
    path: Page image path whose suffix is inspected.

  Returns:
    One of ``image/png``, ``image/jpeg``, or ``image/webp``.

  Raises:
    ValueError: If the file extension is not a supported image format.
  """
  ext = path.suffix.lower()
  mime = _IMAGE_MIME_TYPES.get(ext)
  if mime is None:
    raise ValueError(f'Unsupported image extension: {path.suffix}')
  return mime


def find_page_images(
    pages_dir: pathlib.Path,
    *,
    root: pathlib.Path | None = None,
    max_pages: int = _MAX_RASTERIZE_PAGES,
) -> list[tuple[int, pathlib.Path]]:
  """Finds numerically sorted ``page-N.{png,jpg,jpeg,webp}`` files.

  Args:
    pages_dir: Directory containing rendered page images.
    root: Optional ancestor root to confine ``pages_dir`` within, or ``None`` to
      check only that ``pages_dir`` and each image file are not symlinks.
    max_pages: Maximum number of pages to return.

  Returns:
    Sorted list of ``(page_number, resolved_path)`` pairs, capped at
    ``max_pages``. Returns an empty list if ``pages_dir`` does not exist.

  Raises:
    ValueError: If ``pages_dir`` is a symlink, escapes ``root``, or is not a
      directory.
  """
  if not pages_dir.exists() and not pages_dir.is_symlink():
    return []
  resolved_dir = _ensure_no_symlink_components(pages_dir, root)
  if not resolved_dir.is_dir():
    raise ValueError(f'Pages path is not a directory: {resolved_dir}')

  by_page: dict[int, pathlib.Path] = {}
  for entry in sorted(resolved_dir.iterdir(), key=lambda p: p.name):
    match = _PAGE_IMAGE_RE.match(entry.name)
    if not match or entry.is_symlink():
      continue
    page_num = int(match.group(1))
    if page_num <= 0 or not entry.is_file():
      continue
    if page_num not in by_page:
      by_page[page_num] = entry.resolve(strict=True)

  ordered = sorted(by_page.items(), key=lambda item: item[0])
  return ordered[:max_pages]


def rasterize_pdf(
    pdf_path: pathlib.Path,
    out_dir: pathlib.Path,
    *,
    root: pathlib.Path | None = None,
    dpi: int = 120,
    jpeg_quality: int = 80,
    max_pages: int = _MAX_RASTERIZE_PAGES,
    timeout_s: int = _PDFTOPPM_TIMEOUT_S,
) -> list[tuple[int, pathlib.Path]]:
  """Rasterizes a PDF into JPEG page images using ``pdftoppm`` if installed.

  Args:
    pdf_path: Path to the input PDF file.
    out_dir: Writable directory where ``page-*.jpg`` images will be written.
    root: Optional ancestor root to confine ``pdf_path`` within, or ``None`` to
      check only that ``pdf_path`` itself is not a symlink.
    dpi: Render resolution in dots per inch.
    jpeg_quality: JPEG quality passed to ``pdftoppm -jpegopt`` (1-100).
    max_pages: Maximum number of pages to rasterize and return.
    timeout_s: Subprocess timeout in seconds for ``pdftoppm``.

  Returns:
    Sorted list of ``(page_number, image_path)`` pairs on success, or an empty
    list when ``pdftoppm`` is unavailable, times out, or fails.
  """
  resolved_pdf = _ensure_no_symlink_components(pdf_path, root)
  if not resolved_pdf.is_file():
    return []
  canonical_out_dir = _ensure_no_symlink_components(out_dir, None)
  if not canonical_out_dir.is_dir():
    raise ValueError(f'Output path is not a directory: {canonical_out_dir}')
  with tempfile.TemporaryDirectory(
      dir=canonical_out_dir, prefix='.raster-'
  ) as tmp_dir:
    tmp_root = pathlib.Path(tmp_dir)
    out_prefix = str(tmp_root / 'page')
    cmd = [
        'pdftoppm',
        '-jpeg',
        '-jpegopt',
        f'quality={jpeg_quality}',
        '-r',
        str(dpi),
        '-f',
        '1',
        '-l',
        str(max_pages),
        str(resolved_pdf),
        out_prefix,
    ]
    try:
      result = subprocess.run(
          cmd,
          check=False,
          stdout=subprocess.DEVNULL,
          stderr=subprocess.DEVNULL,
          timeout=timeout_s,
      )
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
      return []
    if result.returncode != 0:
      return []
    rendered = find_page_images(tmp_root, root=tmp_root, max_pages=max_pages)
    if not rendered:
      return []
    # Clear stale page-* files before committing the new run's pages.
    for existing in canonical_out_dir.iterdir():
      if (
          _PAGE_IMAGE_RE.match(existing.name)
          and not existing.is_symlink()
          and existing.is_file()
      ):
        existing.unlink()
    committed: list[tuple[int, pathlib.Path]] = []
    for page_num, src_path in rendered:
      ext = src_path.suffix.lower() or '.jpg'
      dest = canonical_out_dir / f'page-{page_num}{ext}'
      os.replace(src_path, dest)
      committed.append((page_num, dest.resolve(strict=True)))
    return committed


def _reject_non_finite_json(token: str) -> Any:
  """Rejects non-standard JSON numeric constants like ``NaN`` or ``Infinity``."""
  raise ValueError(f'Non-standard JSON constant is not allowed: {token}')


def serialize_json_for_script(value: Any) -> str:
  """Serializes ``value`` to JSON safe for embedding inside HTML ``<script>``.

  Args:
    value: JSON-serializable object.

  Returns:
    JSON string with ``<``, ``>``, ``&``, U+2028, and U+2029 escaped so it
    cannot break out of ``<script>`` tags or HTML comments.
  """
  raw = json.dumps(value, ensure_ascii=False, allow_nan=False)
  return (
      raw.replace('&', '\\u0026')
      .replace('<', '\\u003c')
      .replace('>', '\\u003e')
      .replace('\u2028', '\\u2028')
      .replace('\u2029', '\\u2029')
  )


def _escape_inline_tag(content: str, tag_name: str) -> str:
  """Escapes closing HTML tags inside inline ``<style>`` or ``<script>``.

  Args:
    content: Raw CSS or JavaScript source text.
    tag_name: HTML element name (``style`` or ``script``) to neutralize.

  Returns:
    Source string with ``</tag_name`` escaped so it cannot close the element.
  """
  return re.sub(
      rf'</({re.escape(tag_name)})',
      r'<\/\1',
      content,
      flags=re.IGNORECASE,
  )


def _encode_page_data_urls(
    pages: Sequence[tuple[int, pathlib.Path]],
    *,
    root: pathlib.Path,
) -> list[_PageDataUrl]:
  """Encodes page image files as base64 data URLs within size budgets.

  Args:
    pages: Ordered ``(page_number, image_path)`` pairs to embed.
    root: Ancestor directory that every page image must stay confined within.

  Returns:
    List of ``_PageDataUrl`` entries for the viewer payload.
  """
  encoded: list[_PageDataUrl] = []
  total_bytes = 0
  for page_num, img_path in pages:
    remaining = _MAX_TOTAL_IMAGES_BYTES - total_bytes
    if remaining <= 0:
      break
    resolved = _ensure_no_symlink_components(img_path, root)
    try:
      st = os.lstat(resolved)
    except OSError:
      continue
    if not stat.S_ISREG(st.st_mode) or st.st_size > _MAX_IMAGE_BYTES:
      continue
    if st.st_size > remaining:
      break
    try:
      img_bytes = _read_regular_file_bytes(
          img_path, root=root, max_bytes=min(_MAX_IMAGE_BYTES, remaining)
      )
    except _FileTooLargeError:
      if remaining < _MAX_IMAGE_BYTES:
        break
      continue
    except OSError:
      continue
    total_bytes += len(img_bytes)
    mime = mime_for_image(img_path)
    b64 = base64.b64encode(img_bytes).decode('ascii')
    encoded.append({'page': page_num, 'dataUrl': f'data:{mime};base64,{b64}'})
  return encoded


def _has_bundled_pdfjs() -> bool:
  """Returns whether bundled PDF.js worker and library files are available."""
  return (_PDFJS_VENDOR_DIR / _PDFJS_WORKER_NAME).is_file() and (
      _PDFJS_VENDOR_DIR / _PDFJS_LIB_NAME
  ).is_file()


def _load_bundled_pdfjs_scripts() -> tuple[str, str] | None:
  """Returns ``(worker_js, lib_js)`` when bundled PDF.js assets are present.

  Returns:
    ``(worker_js, lib_js)`` script sources, or ``None`` if they are missing.
  """
  if not _has_bundled_pdfjs():
    return None
  worker_src = _escape_inline_tag(
      (_PDFJS_VENDOR_DIR / _PDFJS_WORKER_NAME).read_text(encoding='utf-8'),
      'script',
  )
  lib_src = _escape_inline_tag(
      (_PDFJS_VENDOR_DIR / _PDFJS_LIB_NAME).read_text(encoding='utf-8'),
      'script',
  )
  return worker_src, lib_src


def build_self_contained_html(
    payload: dict[str, Any],
    *,
    template_path: pathlib.Path | None = None,
    report_markdown: str = '',
    manuscript_text: str = '',
    pages: Sequence[_PageDataUrl] = (),
    pdf_base64: str = '',
) -> str:
  """Builds a self-contained HTML viewer document from a review bundle.

  Uses the shared split-pane frontend under ``sidecars/deep_review_viewer`` when
  present and ``template_path`` is ``None``; otherwise injects the payload into
  ``template_path`` (or ``resources/viewer_template.html``).

  Args:
    payload: Parsed ``review_comments.json`` dictionary.
    template_path: Optional override path for a single-file HTML template, or
      ``None`` to use the bundled split-pane UI (falling back to
      ``viewer_template.html``).
    report_markdown: Optional Markdown review report text.
    manuscript_text: Optional plain-text manuscript content.
    pages: Optional sequence of ``{'page': int, 'dataUrl': str}`` entries.
    pdf_base64: Optional base64-encoded PDF bytes for client-side PDF.js
      rendering when rasterized ``pages`` are unavailable.

  Returns:
    Complete self-contained HTML document string.

  Raises:
    ValueError: If ``payload`` is not a dict or the template is missing the
      expected injection markers.
  """
  if not isinstance(payload, dict):
    raise ValueError('review_comments.json root must be a JSON object')

  index_file = _SIDECAR_UI_DIR / 'index.html'
  css_file = _SIDECAR_UI_DIR / 'styles.css'
  js_file = _SIDECAR_UI_DIR / 'app.mjs'
  if (
      template_path is None
      and index_file.exists()
      and css_file.exists()
      and js_file.exists()
  ):
    html_src = index_file.read_text(encoding='utf-8')
    css_src = _escape_inline_tag(css_file.read_text(encoding='utf-8'), 'style')
    js_src = _escape_inline_tag(js_file.read_text(encoding='utf-8'), 'script')
    pdfjs_scripts = (
        _load_bundled_pdfjs_scripts() if (pdf_base64 and not pages) else None
    )
    embedded_pdf_b64 = pdf_base64 if pdfjs_scripts is not None else ''

    def _assemble_split_html(
        b64_pdf: str, scripts: tuple[str, str] | None
    ) -> str:
      bundle = {
          'payload': payload,
          'reportMarkdown': report_markdown,
          'manuscriptText': manuscript_text,
          'pages': list(pages),
          'pdfBase64': b64_pdf,
          'hasPdf': bool(b64_pdf),
      }
      safe_json = serialize_json_for_script(bundle)
      data_tag = (
          '<script id="deep-review-data" type="application/json">\n'
          f'{safe_json}\n'
          '</script>'
      )
      pdfjs_tags = ''
      if scripts is not None:
        worker_src, lib_src = scripts
        pdfjs_tags = (
            f'<script type="module">\n{worker_src}\n</script>\n<script'
            f' type="module">\n{lib_src}\nglobalThis.__deepReviewPdfjs = {{'
            ' getDocument, GlobalWorkerOptions };\n</script>\n'
        )
      out = _PRELOAD_TAG_RE.sub('', html_src, count=1)
      out, css_count = _STYLES_LINK_RE.subn(
          lambda _: f'<style>\n{css_src}\n</style>', out, count=1
      )
      out, js_count = _APP_SCRIPT_RE.subn(
          lambda _: (
              f'{data_tag}\n{pdfjs_tags}<script type="module">\n{js_src}\n'
              '</script>'
          ),
          out,
          count=1,
      )
      if css_count != 1 or js_count != 1:
        raise ValueError('Sidecar index.html is missing expected asset tags')
      return out

    rendered = _assemble_split_html(embedded_pdf_b64, pdfjs_scripts)
    if (
        embedded_pdf_b64
        and len(rendered.encode('utf-8')) > _MAX_EMBEDDED_PDF_HTML_BYTES
    ):
      rendered = _assemble_split_html('', None)
    return rendered

  if template_path is None:
    template_html = _DEFAULT_TEMPLATE_PATH.read_text(encoding='utf-8')
  else:
    template_html = _read_regular_file_bytes(
        template_path, max_bytes=_MAX_TEXT_BYTES
    ).decode('utf-8')
  safe_json = serialize_json_for_script(payload)
  rendered, count = _SCRIPT_DATA_RE.subn(
      lambda m: f'{m.group(1)}\n{safe_json}\n{m.group(3)}',
      template_html,
      count=1,
  )
  if count != 1:
    raise ValueError(
        'HTML template is missing <script id="deep-review-data" '
        'type="application/json">'
    )
  return rendered


def _write_file_atomic(out_path: pathlib.Path, content: bytes) -> pathlib.Path:
  """Writes ``content`` atomically to ``out_path`` without following symlinks.

  Args:
    out_path: Destination file path.
    content: Bytes to write.

  Returns:
    Canonical path of the written output file.

  Raises:
    ValueError: If ``out_path`` or an existing parent is a symlink, or if
      ``out_path`` is an existing directory.
  """
  if out_path.is_symlink():
    raise ValueError(f'Output path must not be a symlink: {out_path}')
  if out_path.exists() and out_path.is_dir():
    raise ValueError(f'Output path is a directory: {out_path}')
  abs_out = _reject_symlink_ancestors(
      out_path, error_prefix='Output ancestor must not be a symlink'
  )
  parent = abs_out.parent
  parent.mkdir(parents=True, exist_ok=True)
  canonical_parent = parent.resolve(strict=True)
  target = canonical_parent / abs_out.name
  if target.is_symlink():
    raise ValueError(f'Output path must not be a symlink: {target}')

  tmp_path: pathlib.Path | None = None
  try:
    with tempfile.NamedTemporaryFile(
        dir=canonical_parent,
        prefix='.viewer-',
        suffix='.tmp',
        delete=False,
    ) as handle:
      tmp_path = pathlib.Path(handle.name)
      handle.write(content)
      handle.flush()
    os.replace(tmp_path, target)
    tmp_path = None
    return target
  finally:
    if tmp_path is not None:
      try:
        tmp_path.unlink()
      except OSError as err:
        if err.errno != errno.ENOENT:
          raise


def build_viewer_from_dir(
    input_dir: pathlib.Path,
    out_path: pathlib.Path,
    *,
    template_path: pathlib.Path | None = None,
) -> pathlib.Path:
  """Builds a self-contained HTML viewer from an exported review folder.

  Args:
    input_dir: Folder containing ``review_comments.json`` and optional bundle
      files.
    out_path: Destination ``.html`` path to write atomically.
    template_path: Optional override path for the HTML template, or ``None`` to
      use the bundled template.

  Returns:
    Canonical path to the written HTML viewer file.

  Raises:
    ValueError: If ``input_dir`` is invalid or ``review_comments.json`` is not
      valid JSON object data.
  """
  canonical_input = _ensure_no_symlink_components(input_dir, None)
  if not canonical_input.is_dir():
    raise ValueError(f'Input path is not a directory: {canonical_input}')

  comments_path = canonical_input / 'review_comments.json'
  raw_bytes = _read_regular_file_bytes(
      comments_path, root=canonical_input, max_bytes=_MAX_JSON_BYTES
  )
  try:
    payload = json.loads(
        raw_bytes.decode('utf-8'), parse_constant=_reject_non_finite_json
    )
  except (UnicodeDecodeError, json.JSONDecodeError) as exc:
    raise ValueError(f'Invalid review_comments.json: {exc}') from exc

  report_markdown = ''
  report_path = canonical_input / 'review_report.md'
  if report_path.exists() and not report_path.is_symlink():
    report_markdown = _read_regular_file_bytes(
        report_path, root=canonical_input, max_bytes=_MAX_TEXT_BYTES
    ).decode('utf-8', errors='replace')

  manuscript_text = ''
  text_path = canonical_input / 'manuscript.txt'
  if text_path.exists() and not text_path.is_symlink():
    manuscript_text = _read_regular_file_bytes(
        text_path, root=canonical_input, max_bytes=_MAX_TEXT_BYTES
    ).decode('utf-8', errors='replace')

  encoded_pages: list[_PageDataUrl] = []
  pdf_base64 = ''
  pages_dir = canonical_input / 'pages'
  if pages_dir.exists() or pages_dir.is_symlink():
    existing_pages = find_page_images(pages_dir, root=canonical_input)
    encoded_pages = _encode_page_data_urls(existing_pages, root=canonical_input)
  if not encoded_pages:
    pdf_path = canonical_input / 'manuscript.pdf'
    if pdf_path.exists() and not pdf_path.is_symlink():
      with tempfile.TemporaryDirectory(prefix='deep-review-pages-') as tmp_dir:
        tmp_root = pathlib.Path(tmp_dir)
        rendered_pages = rasterize_pdf(pdf_path, tmp_root, root=canonical_input)
        encoded_pages = _encode_page_data_urls(rendered_pages, root=tmp_root)
      if not encoded_pages and _has_bundled_pdfjs():
        try:
          pdf_bytes = _read_regular_file_bytes(
              pdf_path, root=canonical_input, max_bytes=_MAX_EMBEDDED_PDF_BYTES
          )
        except (_FileTooLargeError, OSError):
          pdf_bytes = b''
        if pdf_bytes:
          pdf_base64 = base64.b64encode(pdf_bytes).decode('ascii')

  html_doc = build_self_contained_html(
      payload,
      template_path=template_path,
      report_markdown=report_markdown,
      manuscript_text=manuscript_text,
      pages=encoded_pages,
      pdf_base64=pdf_base64,
  )
  return _write_file_atomic(out_path, html_doc.encode('utf-8'))


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
  """Parses CLI arguments for ``build_viewer.py``.

  Args:
    argv: Argument list to parse, or ``None`` to read ``sys.argv[1:]``.

  Returns:
    Parsed ``argparse.Namespace`` with ``input`` and ``out`` paths.
  """
  parser = argparse.ArgumentParser(
      description='Build a self-contained Deep Review HTML comments viewer.'
  )
  parser.add_argument(
      '--input',
      required=True,
      type=pathlib.Path,
      help='Directory containing review_comments.json.',
  )
  parser.add_argument(
      '--out',
      required=True,
      type=pathlib.Path,
      help='Output HTML file path.',
  )
  return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
  """CLI entry point for building a standalone Deep Review HTML viewer.

  Args:
    argv: Optional CLI argument sequence, or ``None`` to read ``sys.argv[1:]``.

  Returns:
    Process exit code (``0`` on success, ``1`` on validation or I/O error).
  """
  args = _parse_args(argv)
  try:
    written = build_viewer_from_dir(args.input, args.out)
  except (OSError, ValueError) as exc:
    print(f'Error: {exc}', file=sys.stderr)
    return 1
  print(f'Wrote {written}')
  return 0


if __name__ == '__main__':
  raise SystemExit(main())
