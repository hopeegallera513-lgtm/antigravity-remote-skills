"""Pure-stdlib loader and renderer for standalone GemCAD remote/venv scripts.

Replaces giant inline Python and PowerShell f-strings across GemCAD adapters
and checkers with real standalone `.py` and `.ps1` source files that get full
formatting, linting, type checking, and direct unit testing.

Works identically in:
  - Google3 Blaze runfiles (via `data = [...]` on `py_library` / `py_test`).
  - Installed internal Antigravity plugins
  (`~/.gemini/config/plugins/gemcad/runtime/`).
  - External Antigravity `cad_full.zip` (`runtime/`).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import functools
import json
import os
import pathlib
import re
import sys
from typing import Any
import zipfile

_RUNTIME_PYLIB_FILENAME = "gemcad_runtime.pylib"

_FUTURE_ANNOTATIONS_RE = re.compile(
    r"^[ \t]*from[ \t]+__future__[ \t]+import[ \t]+annotations["
    r" \t]*(?:#.*)?\r?\n?",
    re.MULTILINE,
)
_UNREPLACED_PS_PLACEHOLDER_RE = re.compile(r"__[A-Z][A-Z0-9_]{2,}__")
_RENDERED_CONFIG_CALL_RE = re.compile(
    r"_gemcad_cfg_json\.loads\((?P<lit>\"(?:\\.|[^\"\\])*\")\)"
)


def extract_rendered_config(rendered_script: str) -> dict[str, Any]:
  """Extracts the JSON config dict embedded by `render_python_script`.

  Useful in unit tests that inspect the configuration passed into a rendered
  driver script without fragile regexes over generated Python assignments.

  Args:
    rendered_script: Full Python script returned by `render_python_script`.

  Returns:
    Parsed JSON configuration dictionary passed to `main(cfg)`.
  """
  matches = list(_RENDERED_CONFIG_CALL_RE.finditer(rendered_script))
  if not matches:
    raise ValueError(
        "No script_loader JSON config payload found in rendered script"
    )
  cfg_json_str = json.loads(matches[-1].group("lit"))
  parsed = json.loads(cfg_json_str)
  if not isinstance(parsed, dict):
    raise ValueError(
        f"Expected rendered config dict, got {type(parsed).__name__}"
    )
  return parsed


def _validate_script_args(filename: str, subdir: str) -> tuple[str, str]:
  """Validates and normalizes `filename` and `subdir` against path traversal."""
  raw_name = str(filename or "").strip()
  clean_name = raw_name.lstrip("/\\")
  if not clean_name:
    raise ValueError("filename must be non-empty")
  if (
      "/" in clean_name
      or "\\" in clean_name
      or clean_name in (".", "..")
      or ".." in pathlib.PurePosixPath(raw_name.replace("\\", "/")).parts
  ):
    raise ValueError(f"filename must be a single basename, got {filename!r}")
  raw_sub = str(subdir or "").strip()
  clean_sub = raw_sub.strip("/\\")
  if (
      clean_sub
      and ".." in pathlib.PurePosixPath(clean_sub.replace("\\", "/")).parts
  ):
    raise ValueError(f"subdir must not contain '..' traversal: {subdir!r}")
  return clean_name, clean_sub


def _candidate_script_filenames(clean_name: str) -> tuple[str, ...]:
  """Returns exact filename plus `.ps1.tmpl` fallback for `.ps1` templates."""
  if clean_name.lower().endswith(".ps1"):
    return (clean_name, f"{clean_name}.tmpl")
  return (clean_name,)


def _find_archive_ancestor(
    file_path: str, *, resolve: bool
) -> pathlib.Path | None:
  """Returns enclosing `.pylib`/`.zip` file if `file_path` points inside one."""
  base = (
      pathlib.Path(file_path).resolve()
      if resolve
      else pathlib.Path(os.path.abspath(file_path))
  ).parent
  for ancestor in (base, *base.parents):
    try:
      if ancestor.suffix.lower() in (".pylib", ".zip") and ancestor.is_file():
        return ancestor
    except OSError:
      continue
  return None


def _anchor_base_dir(file_path: str, *, resolve: bool) -> pathlib.Path:
  """Returns the directory containing `file_path` (unwrapping `.pylib`/`.zip`)."""
  archive = _find_archive_ancestor(file_path, resolve=resolve)
  if archive is not None:
    return archive.parent
  return (
      pathlib.Path(file_path).resolve()
      if resolve
      else pathlib.Path(os.path.abspath(file_path))
  ).parent


def _candidate_pylib_archives(
    anchor_file: str | None = None,
) -> tuple[pathlib.Path, ...]:
  """Returns deduplicated existing `gemcad_runtime.pylib` archive paths."""
  raw_candidates: list[pathlib.Path] = []
  base_dirs: list[pathlib.Path] = []
  if anchor_file:
    for resolve in (False, True):
      archive = _find_archive_ancestor(anchor_file, resolve=resolve)
      if archive is not None:
        raw_candidates.append(archive)
      base_dirs.append(_anchor_base_dir(anchor_file, resolve=resolve))
  base_dirs.append(_anchor_base_dir(__file__, resolve=False))
  base_dirs.append(_anchor_base_dir(__file__, resolve=True))
  plugin_root = str(os.environ.get("GEMCAD_PLUGIN_ROOT") or "").strip()
  if plugin_root:
    base_dirs.append(pathlib.Path(plugin_root) / "runtime")

  for base_dir in base_dirs:
    raw_candidates.append(base_dir / _RUNTIME_PYLIB_FILENAME)
    raw_candidates.append(base_dir / "runtime" / _RUNTIME_PYLIB_FILENAME)
    raw_candidates.append(base_dir.parent / _RUNTIME_PYLIB_FILENAME)

  for entry in sys.path:
    if isinstance(entry, str) and entry.lower().endswith(".pylib"):
      raw_candidates.append(pathlib.Path(entry))

  seen: set[str] = set()
  existing: list[pathlib.Path] = []
  for cand in raw_candidates:
    key = str(cand)
    if key in seen:
      continue
    seen.add(key)
    try:
      if cand.is_file():
        existing.append(cand)
    except OSError:
      continue
  return tuple(existing)


def _load_script_source_from_pylib(
    clean_name: str,
    clean_sub: str,
    *,
    anchor_file: str | None = None,
) -> tuple[str | None, tuple[pathlib.Path, ...]]:
  """Loads a script template from bundled `gemcad_runtime.pylib` if present."""
  archives = _candidate_pylib_archives(anchor_file=anchor_file)
  if not archives:
    return None, ()
  member_candidates: list[str] = []
  for cand_name in _candidate_script_filenames(clean_name):
    if clean_sub:
      member_candidates.append(f"{clean_sub}/{cand_name}")
    member_candidates.append(cand_name)
  for archive_path in archives:
    try:
      with zipfile.ZipFile(archive_path, "r") as zf:
        names = set(zf.namelist())
        for member in member_candidates:
          if member in names:
            return zf.read(member).decode("utf-8"), archives
    except (zipfile.BadZipFile, OSError, UnicodeDecodeError):
      continue
  return None, archives


@functools.lru_cache(maxsize=256)
def resolve_script_path(
    filename: str,
    *,
    subdir: str = "remote_scripts",
    anchor_file: str | None = None,
) -> pathlib.Path:
  """Resolves a standalone script file across Bazel, plugin, and zip layouts.

  Args:
    filename: Relative filename (e.g. `"occt_step_check_driver.py"`).
    subdir: Subdirectory under `gemcad/` or `runtime/` (e.g. `"cad_checks"` or
      `"remote_scripts"`). Pass `""` to search directly beside `anchor_file`.
    anchor_file: Optional `__file__` of the calling module.

  Returns:
    Resolved existing `pathlib.Path` to the script file.

  Raises:
    FileNotFoundError: If no candidate path exists.
  """
  clean_name, clean_sub = _validate_script_args(filename, subdir)

  # Check logical (non-symlink-dereferenced) paths FIRST so Bazel/Forge
  # runfiles symlinks into `/build/cas/...` keep sibling `data` files visible.
  here_logical = _anchor_base_dir(__file__, resolve=False)
  here_resolved = _anchor_base_dir(__file__, resolve=True)
  candidates: list[pathlib.Path] = []

  def _add_dir_candidates(
      base_dir: pathlib.Path,
      target_name: str,
      *,
      include_runtime: bool,
  ) -> None:
    if clean_sub:
      candidates.append(base_dir / clean_sub / target_name)
    candidates.append(base_dir / target_name)
    if clean_sub:
      candidates.append(base_dir.parent / clean_sub / target_name)
      if include_runtime:
        candidates.append(base_dir / "runtime" / clean_sub / target_name)
        candidates.append(base_dir.parent / "gemcad" / clean_sub / target_name)

  for target_name in _candidate_script_filenames(clean_name):
    if anchor_file:
      _add_dir_candidates(
          _anchor_base_dir(anchor_file, resolve=False),
          target_name,
          include_runtime=False,
      )
      _add_dir_candidates(
          _anchor_base_dir(anchor_file, resolve=True),
          target_name,
          include_runtime=False,
      )

    _add_dir_candidates(here_logical, target_name, include_runtime=True)
    _add_dir_candidates(here_resolved, target_name, include_runtime=True)

    for env_key in ("TEST_SRCDIR", "PYTHON_RUNFILES"):
      rf_root = str(os.environ.get(env_key) or "").strip()
      if rf_root:
        gemcad_rf = (
            pathlib.Path(rf_root)
            / "google3"
            / "prototypes"
            / "projects"
            / "physical_engineering"
            / "gemcad"
        )
        if clean_sub:
          candidates.append(gemcad_rf / clean_sub / target_name)
        candidates.append(gemcad_rf / target_name)

  seen: set[str] = set()
  unique_candidates: list[pathlib.Path] = []
  for cand in candidates:
    key = str(cand)
    if key not in seen:
      seen.add(key)
      unique_candidates.append(cand)
      if cand.is_file():
        return cand

  searched = ", ".join(str(c) for c in unique_candidates)
  raise FileNotFoundError(
      f"GemCAD script {clean_name!r} (subdir={clean_sub!r}) not found;"
      f" searched: {searched}"
  )


@functools.lru_cache(maxsize=256)
def load_script_source(
    filename: str,
    *,
    subdir: str = "remote_scripts",
    anchor_file: str | None = None,
) -> str:
  """Reads and caches the UTF-8 source text of a standalone or `.pylib` script."""
  clean_name, clean_sub = _validate_script_args(filename, subdir)
  try:
    path = resolve_script_path(filename, subdir=subdir, anchor_file=anchor_file)
    return path.read_text(encoding="utf-8")
  except FileNotFoundError as disk_err:
    source, searched_archives = _load_script_source_from_pylib(
        clean_name, clean_sub, anchor_file=anchor_file
    )
    if source is not None:
      return source
    if searched_archives:
      archives_str = ", ".join(str(a) for a in searched_archives)
      raise FileNotFoundError(
          f"{disk_err}; also searched pylib archives: {archives_str}"
      ) from disk_err
    raise


def _strip_future_annotations(source: str) -> tuple[str, bool]:
  """Removes `from __future__ import annotations` lines, returning `(src, had_it)`."""
  cleaned, count = _FUTURE_ANNOTATIONS_RE.subn("", source)
  return cleaned, count > 0


def render_python_script(
    filename: str,
    config: Mapping[str, Any] | None = None,
    *,
    subdir: str = "remote_scripts",
    anchor_file: str | None = None,
    entrypoint: str = "main",
    preamble_sources: Sequence[str] = (),
    pass_globals: bool = False,
) -> str:
  """Renders a self-contained Python script from a real standalone `.py` module.

  Concatenates any optional `preamble_sources` plus the standalone script body
  (deduplicating `from __future__ import annotations` at line 1 so syntax is
  always valid) and appends a single JSON-encoded call to `entrypoint(...)`.

  This eliminates Python f-string `{{` / `}}` escaping inside remote and venv
  scripts while preserving single-file execution via `python -c`, temp `.py`
  files, Uplink `/run_python`, and CAD worker daemons.

  Args:
    filename: Standalone `.py` file name to load.
    config: Optional JSON-serializable configuration dict passed to
      `entrypoint`. When `None` and `entrypoint` is non-empty, calls
      `entrypoint()` (or `entrypoint(globals())` when `pass_globals=True`).
    subdir: Subdirectory holding `filename`.
    anchor_file: Optional `__file__` of caller.
    entrypoint: Function name to invoke at script end (empty string skips the
      invocation footer and returns the combined source verbatim).
    preamble_sources: Optional raw Python source blocks prepended before the
      loaded module (e.g. shared OCCT helpers or contact-audit routines).
    pass_globals: If True, passes `globals()` as the second argument (or first
      when `config is None`) so scripts running inside an `exec()` worker
      namespace can access live handles like `swApp` cleanly.

  Returns:
    Complete, syntax-valid standalone Python source string.
  """
  body = load_script_source(filename, subdir=subdir, anchor_file=anchor_file)
  chunks: list[str] = []
  saw_future = False
  for raw_part in (*preamble_sources, body):
    if not raw_part:
      continue
    stripped, had_future = _strip_future_annotations(raw_part)
    saw_future = saw_future or had_future
    chunks.append(stripped.rstrip())

  parts: list[str] = []
  if saw_future:
    parts.append("from __future__ import annotations")
  parts.extend(chunks)

  ep = str(entrypoint or "").strip()
  if ep:
    if not ep.isidentifier():
      raise ValueError(f"Invalid Python entrypoint identifier: {ep!r}")
    if config is not None:
      cfg_json_literal = json.dumps(json.dumps(dict(config), ensure_ascii=True))
      cfg_assign_line = (
          f"_gemcad_cfg_data = _gemcad_cfg_json.loads({cfg_json_literal})"
      )
      if pass_globals:
        call_line = f"{ep}(_gemcad_cfg_data, globals())"
      else:
        call_line = f"{ep}(_gemcad_cfg_data)"
      parts.append(
          "# --- GemCAD script_loader entrypoint ---\n"
          "import json as _gemcad_cfg_json\n"
          f"{cfg_assign_line}\n"
          f"{call_line}\n"
      )
    else:
      call_line = f"{ep}(globals())" if pass_globals else f"{ep}()"
      parts.append(f"# --- GemCAD script_loader entrypoint ---\n{call_line}\n")

  return "\n\n".join(parts) + "\n"


def render_powershell_template(
    filename: str,
    replacements: Mapping[str, str],
    *,
    subdir: str = "remote_scripts",
    anchor_file: str | None = None,
    allow_unreplaced: bool = False,
) -> str:
  """Renders a standalone `.ps1` template using single-pass `__TOKEN__` substitution.

  Never uses Python f-strings for PowerShell templates, structurally preventing
  `{{` / `}}` brace-escaping bugs while keeping `.ps1` files lintable directly.

  Args:
    filename: Standalone `.ps1` filename.
    replacements: Mapping from placeholder token (e.g. `"__HOST__"`) to
      already-escaped PowerShell literal/fragment string.
    subdir: Subdirectory holding `filename`.
    anchor_file: Optional `__file__` of caller.
    allow_unreplaced: If False (default), raises `ValueError` if any
      `__UPPER_SNAKE__` token remains unreplaced after substitution.

  Returns:
    Rendered PowerShell script string.

  Raises:
    ValueError: If any replacement key is empty or an unreplaced placeholder
      token remains.
  """
  template = load_script_source(
      filename, subdir=subdir, anchor_file=anchor_file
  )
  if replacements:
    for key in replacements:
      if not key:
        raise ValueError("Placeholder key must be non-empty")
  if not allow_unreplaced:
    provided = set(replacements or ())
    leftovers = sorted(
        tok
        for tok in set(_UNREPLACED_PS_PLACEHOLDER_RE.findall(template))
        if tok not in provided
    )
    if leftovers:
      raise ValueError(
          f"Unreplaced PowerShell template placeholder(s) in {filename!r}:"
          f" {leftovers}"
      )
  if replacements:
    pattern = re.compile(
        "|".join(
            re.escape(k) for k in sorted(replacements, key=len, reverse=True)
        )
    )
    return pattern.sub(lambda m: str(replacements[m.group(0)]), template)
  return template
