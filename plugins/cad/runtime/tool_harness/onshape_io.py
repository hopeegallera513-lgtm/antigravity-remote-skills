"""Local filesystem I/O validation and symlink-safe helpers for Onshape."""

from __future__ import annotations

from collections.abc import Mapping
import errno
import os
import re
import stat
import sys
import types as py_types
from typing import Any

# pylint: disable=g-import-not-at-top
if (
    __name__.startswith("_gemcad_dynamic_")
    and "_gemcad_dynamic_onshape_policy" in sys.modules
):
  _policy: Any = sys.modules["_gemcad_dynamic_onshape_policy"]
else:
  try:
    from tool_harness import onshape_policy as _policy
  except ImportError:
    try:
      from tool_harness import onshape_policy as _policy  # type: ignore[no-redef]
    except ImportError:
      import onshape_policy as _policy  # type: ignore[no-redef]
# pylint: enable=g-import-not-at-top

_CITC_PREFIXES = _policy._CITC_PREFIXES  # pylint: disable=protected-access
_resolve_plugin_data_dir = _policy._resolve_plugin_data_dir  # pylint: disable=protected-access
_resolve_facade_override = _policy._resolve_facade_override  # pylint: disable=protected-access
secret_store = _policy.secret_store


# ---------------------------------------------------------------------------
# Local File I/O Validation & Symlink-Safe Helpers
# ---------------------------------------------------------------------------

_ONSHAPE_IMPORT_ALLOWED_EXTENSIONS: frozenset[str] = frozenset({
    ".step",
    ".stp",
    ".stl",
    ".obj",
    ".3mf",
    ".x_t",
    ".x_b",
    ".igs",
    ".iges",
    ".sat",
    ".sldprt",
    ".sldasm",
    ".prt",
    ".asm",
    ".catpart",
    ".catproduct",
    ".ipt",
    ".iam",
    ".dxf",
    ".dwg",
    ".3dm",
    ".glb",
    ".gltf",
    ".jt",
    ".f3d",
    ".fcstd",
    ".zip",
})
_DEFAULT_ONSHAPE_IMPORT_MAX_BYTES = 250 * 1024 * 1024  # 250 MiB
_ONSHAPE_IMPORT_MAX_BYTES = _DEFAULT_ONSHAPE_IMPORT_MAX_BYTES


def _get_onshape_import_max_bytes() -> int:
  return int(
      _resolve_facade_override(
          "_ONSHAPE_IMPORT_MAX_BYTES",
          _ONSHAPE_IMPORT_MAX_BYTES,
          _DEFAULT_ONSHAPE_IMPORT_MAX_BYTES,
      )
  )


_ONSHAPE_VIEW_PREFIX_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
_ONSHAPE_EXPORT_ALLOWED_EXTENSIONS: Mapping[str, frozenset[str]] = (
    py_types.MappingProxyType({
        "STEP": frozenset({".step", ".stp"}),
        "STL": frozenset({".stl"}),
        "PARASOLID": frozenset({".x_t", ".x_b"}),
        "GLTF": frozenset({".glb", ".gltf"}),
    })
)
_ONSHAPE_DRAWING_PDF_EXTENSIONS: frozenset[str] = frozenset({".pdf"})
_SENSITIVE_HOME_RELDIRS: tuple[tuple[str, ...], ...] = (
    (".ssh",),
    (".aws",),
    (".gnupg",),
    (".config", "gcloud"),
    (".kube",),
    (".config", "gemcad", "secrets"),
    (".local", "share", "gemcad", "secrets"),
)
_PLUGIN_DATA_SECRET_SUBDIRS: tuple[str, ...] = (
    "secrets",
    "vault",
    "credentials",
    "oauth",
)
_SENSITIVE_SYSTEM_WRITE_DIRS: tuple[str, ...] = (
    "/etc",
    "/private/etc",
    *(prefix.rstrip("/") for prefix in _CITC_PREFIXES),
)


def _norm_compare_path(path: str) -> str:
  """Normalizes a path for containment/equality comparisons across OSes."""
  normed = os.path.normcase(os.path.normpath(path))
  if sys.platform == "win32":
    if normed.startswith("\\\\?\\unc\\"):
      normed = "\\\\" + normed[len("\\\\?\\unc\\") :]
    elif normed.startswith(("\\\\?\\", "\\\\.\\")):
      normed = normed[4:]
    return os.path.normcase(os.path.normpath(normed))
  if sys.platform == "darwin":
    return normed.lower()
  return normed


def _is_path_within(candidate: str, root: str) -> bool:
  """Returns True when `candidate` is equal to or inside `root`."""
  norm_candidate = _norm_compare_path(candidate)
  norm_root = _norm_compare_path(root)
  try:
    return os.path.commonpath([norm_candidate, norm_root]) == norm_root
  except ValueError:
    return False


def _blocked_sensitive_dirs(*, include_system_write_dirs: bool) -> list[str]:
  """Returns normalized sensitive directories blocked for Onshape file I/O."""
  blocked: list[str] = []
  home_dir = os.path.abspath(os.path.expanduser("~"))
  for parts in _SENSITIVE_HOME_RELDIRS:
    blocked.append(os.path.join(home_dir, *parts))

  plugin_data_roots: list[str] = []
  if secret_store is not None:
    try:
      plugin_data_roots.append(str(secret_store.resolve_data_dir()))
    except (secret_store.SecretStoreError, OSError, ValueError):
      pass
  resolved_data_dir = _resolve_plugin_data_dir()
  if resolved_data_dir is not None:
    plugin_data_roots.append(str(resolved_data_dir))
  for env_key in ("GEMCAD_DATA_DIR", "ANTIGRAVITY_PLUGIN_DATA", "PLUGIN_DATA"):
    raw_dir = os.environ.get(env_key, "").strip()
    if raw_dir:
      plugin_data_roots.append(os.path.abspath(os.path.expanduser(raw_dir)))
  xdg_data_home = os.environ.get("XDG_DATA_HOME", "").strip()
  if xdg_data_home:
    plugin_data_roots.append(
        os.path.join(
            os.path.abspath(os.path.expanduser(xdg_data_home)), "gemcad"
        )
    )
  local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
  if local_app_data:
    plugin_data_roots.append(
        os.path.join(
            os.path.abspath(os.path.expanduser(local_app_data)), "GemCAD"
        )
    )
  plugin_data_roots.extend((
      os.path.join(home_dir, ".config", "gemcad"),
      os.path.join(home_dir, ".local", "share", "gemcad"),
      os.path.join(home_dir, "Library", "Application Support", "GemCAD"),
  ))
  for root in dict.fromkeys(plugin_data_roots):
    for subdir in _PLUGIN_DATA_SECRET_SUBDIRS:
      blocked.append(os.path.join(root, subdir))

  if include_system_write_dirs:
    for sys_dir in _SENSITIVE_SYSTEM_WRITE_DIRS:
      blocked.append(os.path.abspath(sys_dir))
  return blocked


def _check_not_in_sensitive_dir(
    abs_path: str, *, include_system_write_dirs: bool, label: str
) -> None:
  """Rejects paths inside blocked credential, system, or CitC directories."""
  resolved_path = os.path.realpath(abs_path)
  for blocked in _blocked_sensitive_dirs(
      include_system_write_dirs=include_system_write_dirs
  ):
    blocked_abs = os.path.abspath(blocked)
    blocked_real = os.path.realpath(blocked_abs)
    for candidate in (abs_path, resolved_path):
      for root in (blocked_abs, blocked_real):
        if _is_path_within(candidate, root):
          raise ValueError(
              f"Refusing to access {label} inside blocked directory: {abs_path}"
          )


def _validate_onshape_import_path(file_path: str) -> str:
  """Validates a local CAD file path before uploading to Onshape."""
  if not isinstance(file_path, str) or not file_path.strip():
    raise ValueError("`file_path` must be a non-empty local CAD file path.")
  if "\x00" in file_path:
    raise ValueError("`file_path` must not contain null bytes.")
  abs_file = os.path.abspath(os.path.expanduser(file_path.strip()))
  if os.path.islink(abs_file):
    raise ValueError(f"Refusing to upload symlink: {abs_file}")
  _check_not_in_sensitive_dir(
      abs_file, include_system_write_dirs=False, label="CAD upload file"
  )
  ext = os.path.splitext(abs_file)[1].lower()
  if ext not in _ONSHAPE_IMPORT_ALLOWED_EXTENSIONS:
    allowed = ", ".join(sorted(_ONSHAPE_IMPORT_ALLOWED_EXTENSIONS))
    raise ValueError(
        f"Unsupported CAD import extension {ext!r} for {abs_file}. "
        f"Allowed extensions: {allowed}"
    )
  return abs_file


def _preflight_onshape_import_file(
    abs_file: str, *, max_bytes: int | None = None
) -> None:
  """Checks existence, non-symlink regular file status, and size cap."""
  if max_bytes is None:
    max_bytes = _get_onshape_import_max_bytes()
  try:
    st = os.lstat(abs_file)
  except FileNotFoundError as err:
    raise FileNotFoundError(f"CAD file not found: {abs_file}") from err
  if stat.S_ISLNK(st.st_mode):
    raise ValueError(f"Refusing to upload symlink: {abs_file}")
  if not stat.S_ISREG(st.st_mode):
    raise ValueError(f"Refusing to upload non-regular file: {abs_file}")
  if st.st_size > max_bytes:
    raise ValueError(
        f"CAD file exceeds maximum upload size ({max_bytes} bytes): "
        f"{abs_file} ({st.st_size} bytes)"
    )


def _read_file_bytes_nofollow(
    abs_file: str, *, max_bytes: int | None = None
) -> bytes:
  """Reads a regular local file without following symlinks, enforcing size."""
  if max_bytes is None:
    max_bytes = _get_onshape_import_max_bytes()
  if os.path.islink(abs_file):
    raise ValueError(f"Refusing to upload symlink: {abs_file}")
  flags = (
      os.O_RDONLY
      | getattr(os, "O_NOFOLLOW", 0)
      | getattr(os, "O_NONBLOCK", 0)
      | getattr(os, "O_BINARY", 0)
  )
  try:
    fd = os.open(abs_file, flags)
  except FileNotFoundError as err:
    raise FileNotFoundError(f"CAD file not found: {abs_file}") from err
  except OSError as err:
    if err.errno in (errno.ELOOP, getattr(errno, "EMLINK", -1)):
      raise ValueError(f"Refusing to upload symlink: {abs_file}") from err
    raise
  try:
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
      raise ValueError(f"Refusing to upload non-regular file: {abs_file}")
    if st.st_size > max_bytes:
      raise ValueError(
          f"CAD file exceeds maximum upload size ({max_bytes} bytes): "
          f"{abs_file} ({st.st_size} bytes)"
      )
  except BaseException:
    os.close(fd)
    raise
  with os.fdopen(fd, "rb") as handle:
    payload = handle.read(max_bytes + 1)
  if len(payload) > max_bytes:
    raise ValueError(
        f"CAD file exceeds maximum upload size ({max_bytes} bytes): {abs_file}"
    )
  return payload


def _validate_onshape_view_prefix(prefix: str) -> str:
  """Validates shaded-view filename prefix against strict slug rules."""
  if not isinstance(prefix, str):
    raise ValueError("`prefix` must be a string.")
  if (
      not prefix
      or ".." in prefix
      or "/" in prefix
      or "\\" in prefix
      or not _ONSHAPE_VIEW_PREFIX_RE.match(prefix)
  ):
    raise ValueError(
        f"Invalid shaded-view prefix {prefix!r}: must match "
        r"\A[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z without '..', '/', or '\\'."
    )
  return prefix


def _validate_onshape_output_dir(raw_dir: str) -> str:
  """Validates a local output directory for Onshape artifacts."""
  if not isinstance(raw_dir, str) or not raw_dir.strip():
    raise ValueError("Output directory must be non-empty.")
  if "\x00" in raw_dir:
    raise ValueError("Output directory must not contain null bytes.")
  abs_dir = os.path.abspath(os.path.expanduser(raw_dir.strip()))
  _check_not_in_sensitive_dir(
      abs_dir, include_system_write_dirs=True, label="output directory"
  )
  return abs_dir


def _reject_existing_non_regular_dest(abs_dest: str) -> None:
  """Rejects pre-existing symlinks or non-regular files at write targets."""
  try:
    st = os.lstat(abs_dest)
  except FileNotFoundError:
    return
  if stat.S_ISLNK(st.st_mode):
    raise ValueError(f"Refusing to overwrite symlink destination: {abs_dest}")
  if not stat.S_ISREG(st.st_mode):
    raise ValueError(
        f"Refusing to write to non-regular destination: {abs_dest}"
    )


def _validate_onshape_view_output_path(
    out_dir: str, prefix: str, view_name: str
) -> str:
  """Validates a shaded-view PNG path stays inside `out_dir` without symlinks."""
  out_path = os.path.abspath(os.path.join(out_dir, f"{prefix}_{view_name}.png"))
  _call_reject_existing_non_regular_dest(out_path)
  real_out_dir = os.path.realpath(out_dir)
  real_out_path = os.path.realpath(out_path)
  if not _is_path_within(real_out_path, real_out_dir) or _norm_compare_path(
      real_out_path
  ) == _norm_compare_path(real_out_dir):
    raise ValueError(
        f"Shaded-view output path escapes output directory: {out_path}"
    )
  _check_not_in_sensitive_dir(
      out_path, include_system_write_dirs=True, label="shaded-view output file"
  )
  return out_path


def _validate_onshape_export_path(
    raw_path: str,
    *,
    allowed_extensions: frozenset[str],
    format_label: str,
) -> str:
  """Validates an Onshape export destination path (extension, symlink, dir)."""
  if not isinstance(raw_path, str) or not raw_path.strip():
    raise ValueError("`output_path` must be a non-empty file path.")
  if "\x00" in raw_path:
    raise ValueError("`output_path` must not contain null bytes.")
  abs_dest = os.path.abspath(os.path.expanduser(raw_path.strip()))
  _call_reject_existing_non_regular_dest(abs_dest)
  _check_not_in_sensitive_dir(
      abs_dest, include_system_write_dirs=True, label=f"{format_label} export"
  )
  ext = os.path.splitext(abs_dest)[1].lower()
  if ext not in allowed_extensions:
    expected = ", ".join(sorted(allowed_extensions))
    raise ValueError(
        f"Invalid output extension {ext!r} for {format_label} export "
        f"({abs_dest}); expected one of: {expected}"
    )
  return abs_dest


def _safe_default_export_dest(
    scratch_dir: str,
    stem_prefix: str,
    raw_eid: str,
    ext: str,
    *,
    allowed_extensions: frozenset[str],
    format_label: str,
) -> str:
  """Builds and validates an auto-named export path inside `scratch_dir`."""
  abs_scratch = os.path.abspath(os.path.expanduser(scratch_dir))
  safe_eid = re.sub(r"[^A-Za-z0-9_-]", "_", str(raw_eid or "")).strip("_")[:8]
  if not safe_eid:
    safe_eid = "element"
  dest = _validate_onshape_export_path(
      os.path.join(abs_scratch, f"{stem_prefix}_{safe_eid}{ext}"),
      allowed_extensions=allowed_extensions,
      format_label=format_label,
  )
  real_scratch = os.path.realpath(abs_scratch)
  real_dest = os.path.realpath(dest)
  if not _is_path_within(real_dest, real_scratch) or _norm_compare_path(
      real_dest
  ) == _norm_compare_path(real_scratch):
    raise ValueError(
        f"Default {format_label} export path escapes scratch directory: {dest}"
    )
  return dest


def _write_file_bytes_nofollow(abs_dest: str, data: bytes) -> None:
  """Writes bytes to a regular file without following symlinks."""
  _call_reject_existing_non_regular_dest(abs_dest)
  flags = (
      os.O_WRONLY
      | os.O_CREAT
      | os.O_TRUNC
      | getattr(os, "O_NOFOLLOW", 0)
      | getattr(os, "O_NONBLOCK", 0)
      | getattr(os, "O_BINARY", 0)
  )
  try:
    fd = os.open(abs_dest, flags, 0o600)
  except OSError as err:
    if err.errno in (errno.ELOOP, getattr(errno, "EMLINK", -1)):
      raise ValueError(
          f"Refusing to overwrite symlink destination: {abs_dest}"
      ) from err
    if err.errno == errno.ENXIO:
      raise ValueError(
          f"Refusing to write to non-regular destination: {abs_dest}"
      ) from err
    raise
  try:
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
      raise ValueError(
          f"Refusing to write to non-regular destination: {abs_dest}"
      )
  except BaseException:
    os.close(fd)
    raise
  with os.fdopen(fd, "wb") as handle:
    handle.write(data)


_orig_reject_existing_non_regular_dest = _reject_existing_non_regular_dest


def _call_reject_existing_non_regular_dest(abs_dest: str) -> None:
  fn = _resolve_facade_override(
      "_reject_existing_non_regular_dest",
      _reject_existing_non_regular_dest,
      _orig_reject_existing_non_regular_dest,
  )
  fn(abs_dest)
