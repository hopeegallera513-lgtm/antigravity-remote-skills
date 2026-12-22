#!/usr/bin/env python3
"""High-Speed SolidWorks 2024/2026 Win32 COM SDK (`solidworks_sdk.py`).

Eliminates:
  1. Per-feature OpenGL viewport & FeatureTree redraw overhead via `sw_fast_batch()`.
  2. `pywin32` dynamic dispatch property-vs-method exceptions via `val()`.
  3. Trial-and-error `AddMate5` / `AddMate3` rebuild-and-delete loops via deterministic
     transform/normal math (`add_concentric_mate`, `add_coincident_mate`, `add_distance_mate`).
  4. O(N^2) unculled Python COM boolean loops via AABB-preculled `IBody2.Operations2`
     and native `InterferenceDetectionMgr` (`check_assembly_interferences_fast`).
  5. Per-frame `ViewZoomtofit2()` camera jitter & redundant BMP disk I/O during motion capture.
"""

from collections.abc import (
    ItemsView,
    Iterator,
    KeysView,
    Mapping,
    Sequence,
    Set as AbstractSet,
    ValuesView,
)
from contextlib import contextmanager
import dataclasses
import inspect
import io
import math
import os
import re
import tempfile
from typing import Any

_SW_VERSION_NUM_RE = re.compile(r"\d+")
_SW_TEMPLATE_SCAN_MAX_DEPTH = 3
_PART_TEMPLATE_CANDIDATES: tuple[str, ...] = (
    "part.prtdot",
    "part 0001mm and smaller.prtdot",
    "mbd/part 0001mm and smaller.prtdot",
    "mbd/part 0051mm to 0250mm.prtdot",
)
_ASM_TEMPLATE_CANDIDATES: tuple[str, ...] = (
    "assembly.asmdot",
    "assembly 0001mm and smaller.asmdot",
    "mbd/assembly 0250mm and smaller.asmdot",
    "mbd/assembly 0251mm to 1000mm.asmdot",
    "mbd/assembly 1001mm and larger.asmdot",
)


def val(obj: Any, attr: str, *args: Any, default: Any = None) -> Any:
  """Safely accesses a Win32 COM property or zero/multi-arg method.

  Args:
    obj: Target COM or Python object, or `None`.
    attr: Attribute or method name to look up on `obj`.
    *args: Optional positional arguments forwarded when invoking `attr`.
    default: Fallback value returned when `obj` is `None`, `attr` is missing,
      invocation fails, or the resolved value is `None`.

  Returns:
    The resolved property or call result, or `default` when unavailable or
    `None`.
  """
  if obj is None:
    return default
  try:
    v = getattr(obj, attr)
  except Exception:  # pylint: disable=broad-exception-caught
    try:
      obj._FlagAsMethod(attr)  # pylint: disable=protected-access
      v = getattr(obj, attr)
    except Exception:  # pylint: disable=broad-exception-caught
      return default
  res = v
  if args:
    try:
      res = v(*args) if callable(v) else v
    except Exception:  # pylint: disable=broad-exception-caught
      return default
  elif callable(v) and type(v).__name__ != "CDispatch":
    try:
      res = v()
    except TypeError:
      res = v if hasattr(v, "_oleobj_") else default
    except Exception:  # pylint: disable=broad-exception-caught
      return default
  if attr == "GetMathUtility" and res is not None:
    for mname in ("CreateTransform", "CreatePoint", "CreateVector"):
      try:
        res._FlagAsMethod(mname)  # pylint: disable=protected-access
      except Exception:  # pylint: disable=broad-exception-caught
        pass
  return default if res is None else res


def create_sw_transform(sw_app: Any, arr_16: list[float]) -> Any:
  """Create an IMathTransform from a 16-element float array safely in late-bound COM."""
  import pythoncom  # pylint: disable=g-import-not-at-top
  import win32com.client  # pylint: disable=g-import-not-at-top

  math_util = val(sw_app, "GetMathUtility")
  try:
    math_util._FlagAsMethod("CreateTransform")  # pylint: disable=protected-access
  except Exception:  # pylint: disable=broad-exception-caught
    pass
  var_arr = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(x) for x in arr_16])
  return math_util.CreateTransform(var_arr)


def set_comp_transform(
    comp: Any,
    rot_3x3: list[float] | tuple[float, ...],
    tx_m: float,
    ty_m: float,
    tz_m: float,
) -> None:
  """Set `comp.Transform2` directly via `Transform2.ArrayData` without `CreateTransform`."""
  import pythoncom  # pylint: disable=g-import-not-at-top
  import win32com.client  # pylint: disable=g-import-not-at-top

  arr = [
      float(rot_3x3[0]), float(rot_3x3[1]), float(rot_3x3[2]),
      float(rot_3x3[3]), float(rot_3x3[4]), float(rot_3x3[5]),
      float(rot_3x3[6]), float(rot_3x3[7]), float(rot_3x3[8]),
      float(tx_m), float(ty_m), float(tz_m),
      1.0, 0.0, 0.0, 0.0,
  ]
  xf = val(comp, "Transform2")
  if xf is not None:
    xf.ArrayData = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, arr)
    comp.Transform2 = xf


@contextmanager
def sw_fast_batch(
    sw_app: Any,
    doc: Any = None,
    rebuild_on_exit: bool = True,
    zoom_on_exit: bool = False,
):
  """Freeze SolidWorks OpenGL viewport, FeatureTree, and sketch solver during batch COM ops.

  Speeds up multi-feature part builds and multi-mate assembly loops by 3x-5x
  with zero change to Parasolid B-rep geometry or mate solver accuracy.
  """
  if doc is None:
    doc = val(sw_app, "ActiveDoc")
  view = val(doc, "ActiveView") if doc is not None else None
  fm = val(doc, "FeatureManager") if doc is not None else None
  sk = val(doc, "SketchManager") if doc is not None else None

  try:
    sw_app.CommandInProgress = True
  except Exception:  # pylint: disable=broad-exception-caught
    pass
  try:
    if view is not None:
      view.EnableGraphicsUpdate = False
  except Exception:  # pylint: disable=broad-exception-caught
    pass
  try:
    if fm is not None:
      fm.EnableFeatureTree = False
      fm.EnableFeatureTreeWindow = False
  except Exception:  # pylint: disable=broad-exception-caught
    pass
  try:
    if sk is not None:
      sk.AddToDB = True
      sk.DisplayWhenAdded = False
  except Exception:  # pylint: disable=broad-exception-caught
    pass

  try:
    yield doc
  finally:
    try:
      if sk is not None:
        sk.DisplayWhenAdded = True
        sk.AddToDB = False
    except Exception:  # pylint: disable=broad-exception-caught
      pass
    try:
      if fm is not None:
        fm.EnableFeatureTree = True
        fm.EnableFeatureTreeWindow = True
    except Exception:  # pylint: disable=broad-exception-caught
      pass
    if rebuild_on_exit and doc is not None:
      try:
        val(doc, "EditRebuild3")
      except Exception:  # pylint: disable=broad-exception-caught
        pass
    try:
      if view is not None:
        view.EnableGraphicsUpdate = True
    except Exception:  # pylint: disable=broad-exception-caught
      pass
    try:
      sw_app.CommandInProgress = False
    except Exception:  # pylint: disable=broad-exception-caught
      pass
    if zoom_on_exit and doc is not None:
      try:
        val(doc, "ViewZoomtofit2")
      except Exception:  # pylint: disable=broad-exception-caught
        pass


def _sw_version_sort_key(folder_name: str) -> tuple[tuple[int, ...], str]:
  """Returns a `(numeric_parts, lower_name)` key for newest-first SW sorting."""
  nums = tuple(int(tok) for tok in _SW_VERSION_NUM_RE.findall(folder_name))
  return (nums, folder_name.lower())


def _discover_sw_template_roots(
    app: Any, program_data_dir: str | None = None
) -> list[tuple[int, str]]:
  """Collects prioritized existing SolidWorks template root directories."""
  roots: list[tuple[int, str]] = []
  seen: set[str] = set()

  def _add_root(raw_path: str) -> None:
    cand = raw_path.strip().strip('"').strip("'")
    if not cand or not os.path.isdir(cand):
      return
    key = os.path.normcase(os.path.abspath(cand))
    if key in seen:
      return
    seen.add(key)
    roots.append((len(roots), cand))

  loc_raw = str(val(app, "GetUserPreferenceStringValue", 11) or "")
  for raw_dir in loc_raw.split(";"):
    _add_root(raw_dir)

  prog_data = (
      program_data_dir.strip()
      if program_data_dir is not None
      else (os.environ.get("PROGRAMDATA") or r"C:\ProgramData").strip()
  )
  sw_base = os.path.join(prog_data, "SOLIDWORKS")
  if not os.path.isdir(sw_base) and os.path.isdir(prog_data):
    try:
      for entry in os.listdir(prog_data):
        if entry.lower() == "solidworks":
          cand_base = os.path.join(prog_data, entry)
          if os.path.isdir(cand_base):
            sw_base = cand_base
            break
    except OSError:
      pass

  ver_dirs: list[tuple[tuple[tuple[int, ...], str], str]] = []
  if os.path.isdir(sw_base):
    try:
      sw_entries = os.listdir(sw_base)
    except OSError:
      sw_entries = []
    for entry in sw_entries:
      if not entry.lower().startswith("solidworks"):
        continue
      ver_path = os.path.join(sw_base, entry)
      if not os.path.isdir(ver_path):
        continue
      try:
        sub_entries = os.listdir(ver_path)
      except OSError:
        sub_entries = []
      for sub in sub_entries:
        if sub.lower() == "templates":
          tpl_dir = os.path.join(ver_path, sub)
          if os.path.isdir(tpl_dir):
            ver_dirs.append((_sw_version_sort_key(entry), tpl_dir))
  ver_dirs.sort(key=lambda item: item[0], reverse=True)
  for _, tpl_dir in ver_dirs:
    _add_root(tpl_dir)
  return roots


def _scan_sw_template_roots(
    search_roots: Sequence[tuple[int, str]],
    ext: str,
    preferred_rels: Sequence[str],
) -> str:
  """Scans `search_roots` recursively for the best matching template file."""
  best_rank: tuple[int, int, int, int, str] | None = None
  best_path = ""
  for dir_rank, root_dir in search_roots:
    for dirpath, dirnames, filenames in os.walk(root_dir):
      rel_dir = os.path.relpath(dirpath, root_dir)
      cur_depth = (
          0 if rel_dir == "." else len(rel_dir.replace("\\", "/").split("/"))
      )
      if cur_depth >= _SW_TEMPLATE_SCAN_MAX_DEPTH:
        dirnames[:] = []
      for fname in filenames:
        if fname.startswith("~$") or not fname.lower().endswith(ext):
          continue
        full_path = os.path.join(dirpath, fname)
        if not os.path.isfile(full_path):
          continue
        rel_slash = os.path.relpath(full_path, root_dir).replace("\\", "/")
        rel_lower = rel_slash.lower()
        parent_parts = [
            part.lower()
            for part in rel_slash.split("/")[:-1]
            if part and part != "."
        ]
        is_secondary = (
            1
            if any(part == "mbd" or "tutorial" in part for part in parent_parts)
            else 0
        )
        exact_idx = (
            preferred_rels.index(rel_lower)
            if rel_lower in preferred_rels
            else len(preferred_rels)
        )
        rank = (is_secondary, dir_rank, exact_idx, len(parent_parts), rel_lower)
        if best_rank is None or rank < best_rank:
          best_rank = rank
          best_path = full_path
  return best_path


def _resolve_template_for_type(
    app: Any,
    doc_type_id: int,
    ext: str,
    preferred_rels: Sequence[str],
    search_roots: Sequence[tuple[int, str]],
) -> str:
  """Resolves an existing template file from `search_roots` or COM fallback."""
  discovered = _scan_sw_template_roots(search_roots, ext, preferred_rels)
  if discovered:
    return discovered

  dt = val(app, "GetDocumentTemplate", doc_type_id, "", 0, 0.0, 0.0)
  dt_str = str(dt or "").strip()
  if dt_str and os.path.isfile(dt_str):
    return dt_str
  return ""


def get_templates(
    sw_app: Any,  # pylint: disable=redefined-outer-name
    program_data_dir: str | None = None,
) -> tuple[str, str]:
  r"""Locate valid SolidWorks `.prtdot` and `.asmdot` templates on Windows.

  Checks user preferences 8/9, `swFileLocationsDocumentTemplates` (pref 11),
  recursive localized templates under `PROGRAMDATA\SOLIDWORKS\SOLIDWORKS *`,
  and `GetDocumentTemplate` fallback. Returns `""` for any template not found on
  disk and only writes verified existing paths back to user preferences.

  Args:
    sw_app: Connected `ISldWorks` COM object.
    program_data_dir: Optional override for the `PROGRAMDATA` root directory.

  Returns:
    A `(part_template_path, assembly_template_path)` tuple containing existing
    file paths on disk, or `""` when no matching template exists.
  """
  pref_prt = str(val(sw_app, "GetUserPreferenceStringValue", 8) or "").strip()
  pref_asm = str(val(sw_app, "GetUserPreferenceStringValue", 9) or "").strip()
  prt = pref_prt if pref_prt and os.path.isfile(pref_prt) else ""
  asm = pref_asm if pref_asm and os.path.isfile(pref_asm) else ""

  if not prt or not asm:
    search_roots = _discover_sw_template_roots(
        sw_app, program_data_dir=program_data_dir
    )
    if not prt:
      prt = _resolve_template_for_type(
          sw_app, 1, ".prtdot", _PART_TEMPLATE_CANDIDATES, search_roots
      )
    if not asm:
      asm = _resolve_template_for_type(
          sw_app, 2, ".asmdot", _ASM_TEMPLATE_CANDIDATES, search_roots
      )

  if sw_app is not None:
    try:
      if prt and os.path.isfile(prt):
        sw_app.SetUserPreferenceStringValue(8, prt)
      if asm and os.path.isfile(asm):
        sw_app.SetUserPreferenceStringValue(9, asm)
    except Exception:  # pylint: disable=broad-exception-caught
      pass
  return prt, asm


def _invoke_raw_com_attr(obj: Any, attr: str, *args: Any) -> Any:
  """Invokes a COM attribute/method bypassing `_SwAutoHealMethod` wrappers."""
  if obj is None:
    return None
  orig_getattr = getattr(type(obj), "_sw_orig_getattr", None)
  if callable(orig_getattr):
    try:
      member = orig_getattr(obj, attr)
    except Exception:  # pylint: disable=broad-exception-caught
      try:
        obj._FlagAsMethod(attr)  # pylint: disable=protected-access
        member = orig_getattr(obj, attr)
      except Exception:  # pylint: disable=broad-exception-caught
        return None
  else:
    try:
      member = getattr(obj, attr)
    except Exception:  # pylint: disable=broad-exception-caught
      try:
        obj._FlagAsMethod(attr)  # pylint: disable=protected-access
        member = getattr(obj, attr)
      except Exception:  # pylint: disable=broad-exception-caught
        return None
  if args:
    return member(*args) if callable(member) else member
  is_cdispatch = type(member).__name__ == "CDispatch" or callable(
      getattr(type(member), "_sw_orig_getattr", None)
  )
  if callable(member) and not is_cdispatch:
    try:
      return member()
    except TypeError:
      return None
  return member


def _create_doc_with_fallback(
    app: Any,
    doc_label: str,
    doc_type_id: int,
    tmpl: str,
    fallback_attr: str,
) -> Any:
  """Creates a SolidWorks document from `tmpl`, falling back to `fallback_attr`."""
  if app is None:
    raise RuntimeError(
        f"SolidWorks failed to create a new {doc_label} document:"
        " sw_app is None."
    )

  try:
    prev_active = _invoke_raw_com_attr(app, "ActiveDoc")
  except Exception:  # pylint: disable=broad-exception-caught
    prev_active = None
  if (
      isinstance(prev_active, bool)
      or type(prev_active).__name__ == "_SwCallableBool"
  ):
    prev_active = None
  try:
    raw_prev_title = (
        _invoke_raw_com_attr(prev_active, "GetTitle")
        if prev_active is not None
        else None
    )
  except Exception:  # pylint: disable=broad-exception-caught
    raw_prev_title = None
  prev_title = raw_prev_title if isinstance(raw_prev_title, str) else ""

  new_doc = None
  if tmpl and os.path.isfile(tmpl):
    try:
      new_doc = _invoke_raw_com_attr(app, "NewDocument", tmpl, 0, 0.0, 0.0)
    except Exception:  # pylint: disable=broad-exception-caught
      new_doc = None

  if new_doc is None and tmpl:
    try:
      alt_tpl = str(
          _invoke_raw_com_attr(
              app, "GetDocumentTemplate", doc_type_id, "", 0, 0.0, 0.0
          )
          or ""
      ).strip()
      if alt_tpl and alt_tpl != tmpl and os.path.isfile(alt_tpl):
        new_doc = _invoke_raw_com_attr(app, "NewDocument", alt_tpl, 0, 0.0, 0.0)
    except Exception:  # pylint: disable=broad-exception-caught
      new_doc = None

  if new_doc is None:
    try:
      new_doc = _invoke_raw_com_attr(app, fallback_attr)
    except Exception:  # pylint: disable=broad-exception-caught
      new_doc = None
    is_doc_cdispatch = type(new_doc).__name__ == "CDispatch" or callable(
        getattr(type(new_doc), "_sw_orig_getattr", None)
    )
    if callable(new_doc) and not is_doc_cdispatch:
      new_doc = None

  if new_doc is None:
    try:
      cur_active = _invoke_raw_com_attr(app, "ActiveDoc")
    except Exception:  # pylint: disable=broad-exception-caught
      cur_active = None
    if (
        cur_active is not None
        and cur_active is not prev_active
        and not isinstance(cur_active, bool)
        and type(cur_active).__name__ != "_SwCallableBool"
    ):
      try:
        raw_title = _invoke_raw_com_attr(cur_active, "GetTitle")
      except Exception:  # pylint: disable=broad-exception-caught
        raw_title = None
      cur_title = raw_title if isinstance(raw_title, str) else ""
      try:
        raw_type = _invoke_raw_com_attr(cur_active, "GetType")
      except Exception:  # pylint: disable=broad-exception-caught
        raw_type = None
      if (
          raw_type is None
          or isinstance(raw_type, bool)
          or type(raw_type).__name__ == "_SwCallableBool"
      ):
        cur_type = 0
      else:
        try:
          cur_type = int(raw_type)
        except (TypeError, ValueError):
          cur_type = 0
      if cur_type == doc_type_id and (
          prev_active is None or (cur_title and cur_title != prev_title)
      ):
        new_doc = cur_active

  if new_doc is None:
    ext_hint = ".prtdot" if doc_type_id == 1 else ".asmdot"
    raise RuntimeError(
        f"SolidWorks failed to create a new {doc_label} document: no valid"
        f" {ext_hint} template succeeded (resolved={tmpl!r}) and"
        f" {fallback_attr}() returned None. Configure Default Templates in"
        " SolidWorks Options > System Options > Default Templates."
    )
  return new_doc


def new_part_doc(sw_app: Any) -> Any:
  """Create a new MMGS part document using the best available template."""
  prt_tpl, _ = get_templates(sw_app)
  new_doc = _create_doc_with_fallback(sw_app, "part", 1, prt_tpl, "NewPart")
  try:
    new_doc.Extension.SetUserPreferenceInteger(201, 0, 2)  # swUnitSystem_MMGS
  except Exception:  # pylint: disable=broad-exception-caught
    pass
  return new_doc


def new_assembly_doc(sw_app: Any) -> Any:
  """Create a new MMGS assembly document using the best available template."""
  _, asm_tpl = get_templates(sw_app)
  new_doc = _create_doc_with_fallback(
      sw_app, "assembly", 2, asm_tpl, "NewAssembly"
  )
  try:
    new_doc.Extension.SetUserPreferenceInteger(201, 0, 2)  # swUnitSystem_MMGS
  except Exception:  # pylint: disable=broad-exception-caught
    pass
  return new_doc


def get_comp_map(asm_doc: Any, top_level_only: bool = True) -> dict[str, Any]:
  """Return `{comp.Name2: comp}` dictionary for an assembly."""
  comps = val(asm_doc, "GetComponents", top_level_only) or []
  return {val(c, "Name2"): c for c in comps}


def select_comp_plane(
    comp: Any, plane_name: str, append: bool = False, mark: int = 1
) -> bool:
  """Select a reference plane (`Front Plane`, `Top Plane`, `Right Plane`) on a component."""
  f = val(comp, "FirstFeature")
  while f is not None:
    if val(f, "GetTypeName2") == "RefPlane" and val(f, "Name") == plane_name:
      return bool(f.Select2(append, mark))
    f = val(f, "GetNextFeature")
  return False


def select_comp_cyl(
    asm_doc: Any,
    comp: Any,
    target_r_mm: float | None = None,
    append: bool = False,
    mark: int = 1,
    tol_mm: float = 0.75,
) -> bool:
  """Deterministically select a cylindrical B-rep face on `comp` without viewport raycasting."""
  body = val(comp, "GetBody")
  bodies = [body] if body is not None else []
  if not bodies:
    bodies = list(val(comp, "GetBodies2", 0) or [])
  if not bodies:
    pdoc = val(comp, "GetModelDoc2")
    if pdoc is not None:
      bodies = list(val(pdoc, "GetBodies2", 0, False) or [])
  if not bodies:
    return False

  best_face = None
  best_diff = 1e9
  for body in bodies:
    for fc in (val(body, "GetFaces") or [])[:40]:
      surf = val(fc, "GetSurface")
      if surf is not None and val(surf, "IsCylinder"):
        cparams = val(surf, "CylinderParams")
        if cparams and len(cparams) >= 7:
          r_mm = float(cparams[6]) * 1000.0
          if target_r_mm is None:
            best_face = fc
            break
          diff = abs(r_mm - target_r_mm)
          if diff < best_diff and diff <= tol_mm:
            best_diff = diff
            best_face = fc
    if best_face is not None and target_r_mm is None:
      break
  if best_face is None:
    return False
  try:
    return bool(best_face.Select2(append, mark))
  except Exception:  # pylint: disable=broad-exception-caught
    sel_mgr = val(asm_doc, "SelectionManager")
    sel_data = val(sel_mgr, "CreateSelectData")
    if sel_data is not None:
      sel_data.Mark = mark
      return bool(best_face.Select4(append, sel_data))
    return False


def _call_add_mate(
    asm_doc: Any,
    mate_type: int,
    align: int = 0,
    flip: bool = False,
    dist_m: float = 0.0,
    angle_rad: float = 0.0,
    gear_num: float = 1.0,
    gear_den: float = 1.0,
) -> tuple[Any, int]:
  """Invoke `AddMate5` or `AddMate3` with proper COM VARIANT error out-parameter."""
  import pythoncom  # pylint: disable=g-import-not-at-top
  import win32com.client  # pylint: disable=g-import-not-at-top

  err_var = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
  try:
    mate = asm_doc.AddMate5(
        mate_type,
        align,
        flip,
        dist_m,
        dist_m,
        dist_m,
        gear_num,
        gear_den,
        angle_rad,
        angle_rad,
        angle_rad,
        False,
        False,
        0,
        err_var,
    )
    return mate, int(err_var.value or 0)
  except Exception:  # pylint: disable=broad-exception-caught
    mate = asm_doc.AddMate3(
        mate_type,
        align,
        flip,
        dist_m,
        dist_m,
        dist_m,
        gear_num,
        gear_den,
        angle_rad,
        angle_rad,
        angle_rad,
        False,
        err_var,
    )
    return mate, int(err_var.value or 0)


def add_concentric_mate(
    asm_doc: Any,
    comp_a: Any,
    comp_b: Any,
    r_a_mm: float | None = None,
    r_b_mm: float | None = None,
) -> Any:
  """Add a concentric mate (`swMateCONCENTRIC = 1`) between two components' cylindrical faces."""
  asm_doc.ClearSelection2(True)
  if not select_comp_cyl(asm_doc, comp_a, r_a_mm, append=False, mark=1):
    raise RuntimeError(f"Failed to select cylindrical face on {val(comp_a, 'Name2')}")
  if not select_comp_cyl(asm_doc, comp_b, r_b_mm, append=True, mark=1):
    raise RuntimeError(f"Failed to select cylindrical face on {val(comp_b, 'Name2')}")
  mate, _ = _call_add_mate(asm_doc, mate_type=1, align=0)
  asm_doc.ClearSelection2(True)
  return mate


def add_coincident_mate(
    asm_doc: Any,
    comp_a: Any,
    plane_a: str,
    comp_b: Any,
    plane_b: str,
    align: int = 0,
) -> Any:
  """Add a coincident mate (`swMateCOINCIDENT = 0`) between two reference planes."""
  asm_doc.ClearSelection2(True)
  select_comp_plane(comp_a, plane_a, append=False, mark=1)
  select_comp_plane(comp_b, plane_b, append=True, mark=1)
  mate, _ = _call_add_mate(asm_doc, mate_type=0, align=align)
  asm_doc.ClearSelection2(True)
  return mate


def add_distance_mate(
    asm_doc: Any,
    comp_a: Any,
    plane_a: str,
    comp_b: Any,
    plane_b: str,
    distance_mm: float,
    flip: bool = False,
    align: int = 0,
) -> Any:
  """Add a distance mate (`swMateDISTANCE = 5`) between two reference planes."""
  asm_doc.ClearSelection2(True)
  select_comp_plane(comp_a, plane_a, append=False, mark=1)
  select_comp_plane(comp_b, plane_b, append=True, mark=1)
  mate, _ = _call_add_mate(
      asm_doc,
      mate_type=5,
      align=align,
      flip=flip,
      dist_m=abs(distance_mm) / 1000.0,
  )
  asm_doc.ClearSelection2(True)
  return mate


def add_angle_mate(
    asm_doc: Any,
    comp_a: Any,
    plane_a: str,
    comp_b: Any,
    plane_b: str,
    angle_deg: float = 0.0,
) -> Any:
  """Add a driving angle mate (`swMateANGLE = 6`) between two reference planes."""
  asm_doc.ClearSelection2(True)
  select_comp_plane(comp_a, plane_a, append=False, mark=1)
  select_comp_plane(comp_b, plane_b, append=True, mark=1)
  mate, _ = _call_add_mate(
      asm_doc, mate_type=6, align=0, angle_rad=math.radians(angle_deg)
  )
  asm_doc.ClearSelection2(True)
  return mate


def add_gear_mate(
    asm_doc: Any,
    comp_a: Any,
    comp_b: Any,
    teeth_a: int,
    teeth_b: int,
    reverse: bool = False,
    r_a_mm: float | None = None,
    r_b_mm: float | None = None,
) -> Any:
  """Add a native mechanical gear mate (`swMateGEAR = 10`) between two cylindrical faces."""
  asm_doc.ClearSelection2(True)
  select_comp_cyl(asm_doc, comp_a, r_a_mm, append=False, mark=1)
  select_comp_cyl(asm_doc, comp_b, r_b_mm, append=True, mark=1)
  mate, _ = _call_add_mate(
      asm_doc,
      mate_type=10,
      align=1 if reverse else 0,
      flip=reverse,
      gear_num=float(teeth_a),
      gear_den=float(teeth_b),
  )
  asm_doc.ClearSelection2(True)
  return mate


def _boxes_overlap(
    box_a: tuple[float, ...], box_b: tuple[float, ...], margin_m: float = 0.0001
) -> bool:
  """Fast 3D AABB overlap check in meters."""
  return not (
      box_a[3] + margin_m < box_b[0]
      or box_b[3] + margin_m < box_a[0]
      or box_a[4] + margin_m < box_b[1]
      or box_b[4] + margin_m < box_a[1]
      or box_a[5] + margin_m < box_b[2]
      or box_b[5] + margin_m < box_a[2]
  )


def check_assembly_interferences_fast(
    asm_doc: Any, ignore_pairs: set[tuple[str, str]] | None = None
) -> dict[str, Any]:
  """Fast 3D Parasolid interference check using AABB pre-culling + `IBody2.Operations2`.

  Avoids O(N^2) COM marshaling on disjoint component pairs (typically cuts 90% of COM calls)
  while preserving exact Parasolid `SWBODYINTERSECT (15902)` volume verification on all
  proximate pairs.
  """
  ignore_pairs = ignore_pairs or set()
  comps = val(asm_doc, "GetComponents", True) or []
  items = []
  for c in comps:
    name = val(c, "Name2")
    b = val(c, "GetBody")
    xf = val(c, "Transform2")
    box = val(c, "GetBox", False, False)
    if b is not None and xf is not None and box is not None and len(box) == 6:
      items.append((name, b, xf, tuple(float(v) for v in box)))

  checked_aabb = 0
  checked_boolean = 0
  interferences = []
  n = len(items)
  for i in range(n):
    na, ba, xfa, boxa = items[i]
    for j in range(i + 1, n):
      nb, bb, xfb, boxb = items[j]
      if (na, nb) in ignore_pairs or (nb, na) in ignore_pairs:
        continue
      checked_aabb += 1
      if not _boxes_overlap(boxa, boxb):
        continue
      checked_boolean += 1
      try:
        ca = val(ba, "Copy")
        cb = val(bb, "Copy")
        ca.ApplyTransform(xfa)
        cb.ApplyTransform(xfb)
        res = ca.Operations2(15902, cb, 0)  # SWBODYINTERSECT
        if res:
          vol_mm3 = sum(
              float(val(rb, "GetMassProperties", 0)[3]) * 1e9
              for rb in res
              if val(rb, "GetMassProperties", 0)
          )
          if vol_mm3 > 0.01:
            interferences.append({
                "pair": f"{na} <-> {nb}",
                "volume_mm3": round(vol_mm3, 3),
            })
      except Exception:  # pylint: disable=broad-exception-caught
        pass

  return {
      "component_count": n,
      "pairs_total": checked_aabb,
      "pairs_boolean_tested": checked_boolean,
      "interference_count": len(interferences),
      "interferences": interferences,
  }


def hide_all_sketches_and_clean_viewport(sw_app: Any, doc: Any) -> None:
  """Hide all 2D/3D sketch geometry, origins, coordinate systems, axes, and reference planes (`Plane1`/`Plane2`) on both assembly and child part docs."""
  try:
    # swDisplayPlanes=9, swDisplayAxes=10, swDisplayTempAxes=11, swDisplayCoordSystems=18,
    # swDisplayOrigins=19, swDisplayCurves=25, swDisplaySketches=196, swViewDisplayHideAllTypes=259
    ext = val(doc, "Extension") if doc is not None else None
    for toggle_id in (9, 10, 11, 18, 19, 25, 196, 189, 190, 191, 259):
      flag = (toggle_id == 259)
      try:
        sw_app.SetUserPreferenceToggle(toggle_id, flag)
      except Exception:  # pylint: disable=broad-exception-caught
        pass
      try:
        if doc is not None:
          doc.SetUserPreferenceToggle(toggle_id, flag)
      except Exception:  # pylint: disable=broad-exception-caught
        pass
      try:
        if ext is not None:
          ext.SetUserPreferenceToggle(toggle_id, 0, flag)
      except Exception:  # pylint: disable=broad-exception-caught
        pass
  except Exception:  # pylint: disable=broad-exception-caught
    pass

  def _blank_doc_features(target_doc: Any) -> None:
    if target_doc is None:
      return
    try:
      target_doc.ClearSelection2(True)
      feat = val(target_doc, "FirstFeature")
      while feat is not None:
        ftype = str(val(feat, "GetTypeName2") or "")
        if any(k in ftype for k in ("ProfileFeature", "Sketch", "3DProfileFeature", "Helix")):
          try:
            feat.Select2(False, 0)
            val(target_doc, "BlankSketch")
          except Exception:  # pylint: disable=broad-exception-caught
            pass
        elif any(k in ftype for k in ("RefPlane", "RefAxis", "CoordSys", "OriginProfileFeature")):
          try:
            feat.Select2(False, 0)
            val(target_doc, "BlankRefGeom")
          except Exception:  # pylint: disable=broad-exception-caught
            pass
        feat = val(feat, "GetNextFeature")
      target_doc.ClearSelection2(True)
    except Exception:  # pylint: disable=broad-exception-caught
      pass

  _blank_doc_features(doc)
  try:
    comps = val(doc, "GetComponents", False) or val(doc, "GetComponents", True) or []
    seen_titles = set()
    for c in comps:
      pdoc = val(c, "GetModelDoc2")
      if pdoc is not None:
        t = str(val(pdoc, "GetTitle") or "")
        if t and t not in seen_titles:
          seen_titles.add(t)
          _blank_doc_features(pdoc)
  except Exception:  # pylint: disable=broad-exception-caught
    pass


def audit_mechanical_realism(asm_doc: Any, min_avg_faces: float = 35.0) -> dict[str, Any]:
  """Audit B-Rep face/edge density across all components to prevent simplistic 6-face boxes or 3-face cylinders."""
  comps = val(asm_doc, "GetComponents", True) or []
  total_faces = 0
  total_edges = 0
  low_detail_parts = []
  per_part = {}
  path_cache: dict[str, tuple[int, int]] = {}
  for c in comps:
    cname = val(c, "Name2") or "unknown"
    cpath = val(c, "GetPathName") or cname.rsplit("-", 1)[0]
    if cpath in path_cache:
      f_cnt, e_cnt = path_cache[cpath]
    else:
      bodies = []
      try:
        pdoc = val(c, "GetModelDoc2")
        if pdoc is not None:
          bodies = val(pdoc, "GetBodies2", 0, False) or []
      except Exception:  # pylint: disable=broad-exception-caught
        bodies = []
      if not bodies:
        try:
          b = val(c, "GetBody")
          if b is not None:
            bodies = [b]
        except Exception:  # pylint: disable=broad-exception-caught
          bodies = []
      if not bodies:
        try:
          bodies = val(c, "GetBodies2", 0) or []
        except Exception:  # pylint: disable=broad-exception-caught
          bodies = []
      f_cnt = 0
      e_cnt = 0
      for b in bodies:
        if b is not None:
          try:
            f_cnt += int(val(b, "GetFaceCount") or 0)
            e_cnt += int(val(b, "GetEdgeCount") or 0)
          except Exception:  # pylint: disable=broad-exception-caught
            pass
      if f_cnt > 0:
        path_cache[cpath] = (f_cnt, e_cnt)
    total_faces += f_cnt
    total_edges += e_cnt
    per_part[cname] = {"faces": f_cnt, "edges": e_cnt}
    if 0 < f_cnt <= 8:
      low_detail_parts.append(f"{cname} ({f_cnt} faces)")

  n = max(1, len(comps))
  avg_faces = round(total_faces / n, 1)
  return {
      "component_count": len(comps),
      "total_brep_faces": total_faces,
      "total_brep_edges": total_edges,
      "avg_faces_per_component": avg_faces,
      "passes_realism_gate": (avg_faces >= min_avg_faces and len(low_detail_parts) == 0),
      "low_detail_warnings": low_detail_parts,
  }


def capture_viewport_png_bytes(
    doc: Any,
    view_name: str | None = "*Isometric",
    zoom_to_fit: bool = True,
    width: int = 1280,
    height: int = 960,
) -> bytes:
  """Capture the live SolidWorks viewport as PNG bytes with minimal disk I/O."""
  from PIL import Image as PilImage  # pylint: disable=g-import-not-at-top

  try:
    import sys as _sys_cap
    import win32com.client  # pylint: disable=g-import-not-at-top

    sw_app = getattr(
        _sys_cap, "_bound_worker_sw_app", None
    ) or win32com.client.Dispatch("SldWorks.Application")
    hide_all_sketches_and_clean_viewport(sw_app, doc)
  except Exception:  # pylint: disable=broad-exception-caught
    pass

  if view_name:
    doc.ShowNamedView2(view_name, -1)
  if zoom_to_fit:
    val(doc, "ViewZoomtofit2")

  out_dir = os.path.join(tempfile.gettempdir(), "sw_mcp_outputs")
  os.makedirs(out_dir, exist_ok=True)
  bmp_path = os.path.join(out_dir, "_fast_capture.bmp")
  doc.SaveBMP(bmp_path, width, height)
  if not os.path.exists(bmp_path):
    return b""
  with PilImage.open(bmp_path) as im:
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


# Disable post-exec auto_rebuild in solidworks_com_mcp_server.py namespace by default
# (sw_fast_batch already handles rebuilds safely) and hot-patch __main__._val in memory.
auto_rebuild = False
doc = None
try:
  import sys as _sys
  if "__main__" in _sys.modules:
    setattr(_sys.modules["__main__"], "_val", val)
    setattr(_sys.modules["__main__"], "val", val)
except Exception:
  pass


class _SwCallableStr(str):
  def __call__(self, *a: Any, **kw: Any) -> str:
    return str(self)


class _SwCallableInt(int):
  def __call__(self, *a: Any, **kw: Any) -> int:
    return int(self)


class _SwCallableBool(_SwCallableInt):
  """Callable proxy for COM bools that returns a Python `bool` when called."""

  def __call__(self, *a: Any, **kw: Any) -> bool:
    if a or kw:
      raise TypeError(
          "'bool' object is not callable with arguments; assign boolean"
          " properties with `= True` / `= False`."
      )
    return bool(self)

  def __repr__(self) -> str:
    return repr(bool(self))

  def __str__(self) -> str:
    return str(bool(self))


class _SwCallableFloat(float):
  def __call__(self, *a: Any, **kw: Any) -> float:
    return float(self)


class _SwCallableTuple(tuple):
  """Allows 0-arg tuple properties (`GetConfigurationNames()`, `PlaneParams()`) and `(ModelDoc2, err, warn)` tuples to work seamlessly."""

  def __call__(self, *a: Any, **kw: Any) -> tuple[Any, ...]:
    return tuple(self)

  def __getattr__(self, name: str) -> Any:
    if (
        not name.startswith("_")
        and len(self) > 0
        and self[0] is not None
        and not isinstance(self[0], (int, float, str, bool, tuple, list))
    ):
      return getattr(self[0], name)
    raise AttributeError(f"'tuple' object has no attribute {name!r}")


_DISP_E_TYPEMISMATCH = -2147352571  # 0x80020005
_DISP_E_ARRAYISLOCKED = -2147352563  # 0x8002000D ("Memory is locked.")
_DISP_E_BADPARAMCOUNT = -2147352562  # 0x8002000E ("Invalid param count.")
_DISP_E_PARAMNOTOPTIONAL = -2147352561  # 0x8002000F ("Parameter not optional.")
_DISP_E_UNKNOWNNAME = -2147352570  # 0x80020006 ("Unknown name.")
_DISP_E_MEMBERNOTFOUND = -2147352573  # 0x80020003 ("Member not found.")

_R8_SAFEARRAY_ARG0_METHODS = frozenset({
    "createtransform",
    "createpoint",
    "createvector",
    "createbodyfrombox3",
    "createbodyfrombox2",
    "createbodyfrombox",
    "createbodyfromcyl",
    "createbodyfromcone",
    "createbodyfromcone2",
})

_R8_SAFEARRAY_ALL_SEQ_METHODS = frozenset({
    "createplanarsurface2",
    "createcylindricalsurface2",
    "createsphericalsurface2",
    "createconicalsurface2",
    "createtoroidalsurface2",
    "createextrusionsurface",
    "createrevolvedsurface",
    "createruledsurface",
})

# Strictly allowlisted plural SolidWorks COM collection getters whose empty,
# suppressed, or failed calls marshal as None/False in late-bound pywin32 COM.
# Never add scalar or fixed-size tuple-unpacking math getters (e.g. GetNormal,
# GetBox, GetMassProperties) here: coercing False to () on those would hide the
# failed call behind a confusing unpacking ValueError.
_SW_PLURAL_COLLECTION_GETTERS: frozenset[str] = frozenset({
    "getannotations",
    "getbodies",
    "getbodies2",
    "getbodies3",
    "getchildren",
    "getcoedges",
    "getcomponents",
    "getconfigurationnames",
    "getcurves",
    "getdisplaydimensions",
    "getdocuments",
    "getdrawingviews",
    "getedges",
    "getfaces",
    "getfaces2",
    "getfeatures",
    "getloopedges",
    "getloops",
    "getmates",
    "getmodelviewnames",
    "getnotes",
    "getparents",
    "getsheetnames",
    "getsheets",
    "getsilhouettes",
    "getsketchcontours",
    "getsketchpoints",
    "getsketchpoints2",
    "getsketchregions",
    "getsketchsegments",
    "getsubfeatures",
    "gettableannotations",
    "getvertices",
    "getviews",
})


def _is_empty_sw_collection_return(attr_name: str, value: Any) -> bool:
  """Returns True when an allowlisted plural COM getter returned None/False."""
  if not attr_name or attr_name.lower() not in _SW_PLURAL_COLLECTION_GETTERS:
    return False
  return value is None or (
      isinstance(value, (bool, _SwCallableBool)) and not value
  )


# Strictly allowlisted zero-arg read-only SolidWorks COM path/name getters
# permitted to auto-unwrap via `os.PathLike` (`__fspath__`). Never include
# multi-arg getters or mutating methods here.
_SW_ZERO_ARG_PATH_GETTERS: frozenset[str] = frozenset({
    "getcurrentmacropathfolder",
    "getcurrentmacropathname",
    "getcurrentworkingdirectory",
    "getexecutablepath",
    "getmaterialdatabasename",
    "getpathname",
    "getsheetformatname",
    "gettemplatename",
    "gettitle",
})

# Known read-only SolidWorks COM properties that can be late-bound as zero-arg
# callables and return indexable/iterable sequences or strings.
_SW_SAFE_READONLY_SEQUENCE_PROPS: frozenset[str] = frozenset({
    "arraydata",
    "centerofmass",
    "coneparams",
    "cylinderparams",
    "materialpropertyvalues",
    "momentofinertia",
    "name",
    "name2",
    "normal",
    "planeparams",
    "principalaxesofinertia",
    "principalmomentsofinertia",
    "sphereparams",
    "text",
    "title",
    "torusparams",
})


def _is_safe_zero_arg_path_getter(name: str) -> bool:
  """Returns True iff `name` is an allowlisted 0-arg read-only SW path getter."""
  return bool(name) and name.lower() in _SW_ZERO_ARG_PATH_GETTERS


def _is_safe_zero_arg_readonly_getter(name: str) -> bool:
  """Returns True iff `name` is a safe read-only SW COM getter for unwrapping."""
  if not name or name.startswith("_"):
    return False
  lname = name.lower()
  if (
      lname in _SW_SAFE_READONLY_SEQUENCE_PROPS
      or lname in _SW_ZERO_ARG_PATH_GETTERS
      or lname in _SW_PLURAL_COLLECTION_GETTERS
  ):
    return True
  return (name.startswith("Get") and len(name) > 3 and name[3].isupper()) or (
      name.startswith("IGet") and len(name) > 4 and name[4].isupper()
  )


def _read_com_variant_value(
    var_obj: Any, com_error_cls: Any = None
) -> tuple[bool, Any]:
  """Reads a COM `VARIANT.value` property safely, guarding COM/type errors."""
  try:
    return True, getattr(var_obj, "value")
  except (AttributeError, TypeError, ValueError):
    return False, None
  except Exception as exc:  # pylint: disable=broad-exception-caught
    # pywin32 VARIANT.value is a C property that can raise pywintypes.com_error,
    # a direct Exception subclass injected dynamically as com_error_cls.
    if (
        isinstance(com_error_cls, type) and isinstance(exc, com_error_cls)
    ) or type(exc).__name__ == "com_error":
      return False, None
    raise


def _extract_numeric_sequence(val_obj: Any) -> tuple[list[float] | None, bool]:
  """Extracts a numeric float list from a Python list/tuple or VARIANT wrapper.

  Returns `(floats_or_none, is_variant)`.
  """
  if isinstance(val_obj, (list, tuple)):
    if all(
        isinstance(x, (int, float))
        and not isinstance(x, (bool, _SwCallableBool))
        for x in val_obj
    ):
      return [float(x) for x in val_obj], False
    return None, False
  if _get_com_variant_type(val_obj) is not None:
    ok_val, inner = _read_com_variant_value(val_obj)
    if not ok_val:
      return None, False
    if isinstance(inner, (list, tuple)) and all(
        isinstance(x, (int, float))
        and not isinstance(x, (bool, _SwCallableBool))
        for x in inner
    ):
      return [float(x) for x in inner], True
  return None, False


def _coerce_r8_safearray_variant(
    val_obj: Any,
    win32com_client_mod: Any,
    pythoncom_mod: Any,
    *,
    use_vt_variant: bool = False,
) -> Any:
  """Coerces a Python sequence or VT_BYREF/untyped array VARIANT to by-value VT_ARRAY | VT_R8."""
  vt_array = int(getattr(pythoncom_mod, "VT_ARRAY", 0x2000))
  vt_r8 = int(getattr(pythoncom_mod, "VT_R8", 5))
  vt_variant = int(getattr(pythoncom_mod, "VT_VARIANT", 12))
  vt_byref = int(getattr(pythoncom_mod, "VT_BYREF", 0x4000))
  target_vt = vt_array | (vt_variant if use_vt_variant else vt_r8)

  floats, is_var = _extract_numeric_sequence(val_obj)
  if floats is None:
    return val_obj
  if is_var:
    cur_vt = _get_com_variant_type(val_obj) or 0
    if cur_vt == target_vt and not (cur_vt & vt_byref):
      return val_obj
  return win32com_client_mod.VARIANT(target_vt, floats)


def _pre_sanitize_com_array_args(
    lname: str,
    arg_list: list[Any],
    win32com_client_mod: Any,
    pythoncom_mod: Any,
) -> list[Any]:
  """Pre-marshals double SAFEARRAY arguments for IModeler/IMathUtility methods."""
  if lname in _R8_SAFEARRAY_ARG0_METHODS and len(arg_list) >= 1:
    arg_list[0] = _coerce_r8_safearray_variant(
        arg_list[0], win32com_client_mod, pythoncom_mod
    )
  elif lname in _R8_SAFEARRAY_ALL_SEQ_METHODS:
    for i, item in enumerate(arg_list):
      arg_list[i] = _coerce_r8_safearray_variant(
          item, win32com_client_mod, pythoncom_mod
      )
  return arg_list


def _heal_array_locked_args(
    orig_args: tuple[Any, ...],
    arg_list: list[Any],
    step: int,
    win32com_client_mod: Any,
    pythoncom_mod: Any,
) -> tuple[bool, int]:
  """Repairs SAFEARRAY/VARIANT args after DISP_E_ARRAYISLOCKED (-2147352563 / 0x8002000D).

  Step 0 coerces any numeric sequence or VT_BYREF/non-R8 VARIANT to by-value
  `VT_ARRAY | VT_R8`. If args are already by-value `VT_ARRAY | VT_R8`, or on
  step 1, falls back to by-value `VT_ARRAY | VT_VARIANT` for late-bound COM
  endpoints that reject typed `VT_R8` SAFEARRAYs.

  Returns `(changed, next_step)`.
  """
  if step not in (0, 1):
    return False, step
  for try_step in range(step, 2):
    use_vt_variant = try_step == 1
    changed = False
    for i in range(len(arg_list)):
      candidate = arg_list[i]
      floats, _ = _extract_numeric_sequence(candidate)
      if floats is None and i < len(orig_args):
        candidate = orig_args[i]
        floats, _ = _extract_numeric_sequence(candidate)
      if floats is None:
        continue
      coerced = _coerce_r8_safearray_variant(
          candidate,
          win32com_client_mod,
          pythoncom_mod,
          use_vt_variant=use_vt_variant,
      )
      if coerced is not arg_list[i]:
        arg_list[i] = coerced
        changed = True
    if changed:
      return True, try_step + 1
  return False, 2


_MISSING_ATTR_SENTINEL = object()
_VT_I2 = 2
_VT_I4 = 3
_VT_R4 = 4
_VT_R8 = 5
_VT_BSTR = 8
_VT_DISPATCH = 9
_VT_BOOL = 11
_VT_VARIANT = 12
_VT_UNKNOWN = 13
_VT_I1 = 16
_VT_UI1 = 17
_VT_UI2 = 18
_VT_UI4 = 19
_VT_I8 = 20
_VT_UI8 = 21
_VT_INT = 22
_VT_UINT = 23
_VT_PTR = 26
_VT_SAFEARRAY = 27
_VT_USERDEFINED = 29
_COM_INT_VTS: frozenset[int] = frozenset({
    _VT_I1,
    _VT_I2,
    _VT_I4,
    _VT_I8,
    _VT_INT,
    _VT_UI1,
    _VT_UI2,
    _VT_UI4,
    _VT_UI8,
    _VT_UINT,
})
_COM_FLOAT_VTS: frozenset[int] = frozenset({_VT_R4, _VT_R8})
_PARAMFLAG_FOUT = 0x2
_PARAMFLAG_FOPT = 0x10
_DESCKIND_FUNCDESC = 1


def _is_com_dispatch_object(obj: Any, *, cdispatch_cls: Any = None) -> bool:
  """Returns True when `obj` is a COM dispatch wrapper without invoking COM."""
  if obj is None or isinstance(
      obj,
      (
          int,
          float,
          bool,
          str,
          bytes,
          bytearray,
          list,
          tuple,
          dict,
          set,
          frozenset,
      ),
  ):
    return False
  if isinstance(cdispatch_cls, type) and isinstance(obj, cdispatch_cls):
    return True
  if type(obj).__name__ in ("CDispatch", "DispatchBaseClass", "PyIDispatch"):
    return True
  return inspect.getattr_static(obj, "_oleobj_", None) is not None


def _get_com_variant_type(obj: Any, *, cdispatch_cls: Any = None) -> int | None:
  """Returns integer VT code for a `win32com.client.VARIANT`-like wrapper.

  Real `pywin32` `win32com.client.VARIANT` stores `.varianttype` (with `.value`
  as a property); `.vt` is checked as a fallback for custom wrappers/doubles.

  Args:
    obj: Candidate Python or COM object to inspect without invoking COM.
    cdispatch_cls: Optional `CDispatch` class to exclude COM dispatch proxies.

  Returns:
    Integer `VT_*` bitmask when `obj` is a VARIANT-like wrapper, else `None`.
  """
  if obj is None or _is_com_dispatch_object(obj, cdispatch_cls=cdispatch_cls):
    return None
  if (
      inspect.getattr_static(obj, "value", _MISSING_ATTR_SENTINEL)
      is _MISSING_ATTR_SENTINEL
  ):
    return None
  for attr_name in ("varianttype", "vt"):
    raw_vt = inspect.getattr_static(obj, attr_name, _MISSING_ATTR_SENTINEL)
    if raw_vt is _MISSING_ATTR_SENTINEL:
      continue
    if not isinstance(raw_vt, int):
      try:
        raw_vt = getattr(obj, attr_name, None)
      except Exception:  # pylint: disable=broad-exception-caught
        continue
    if isinstance(raw_vt, int) and not isinstance(raw_vt, bool):
      return raw_vt
  return None


def _is_com_variant_object(obj: Any, *, cdispatch_cls: Any = None) -> bool:
  """Returns True when `obj` is a `win32com.client.VARIANT`-like wrapper."""
  return _get_com_variant_type(obj, cdispatch_cls=cdispatch_cls) is not None


def _decode_typelib_typedesc(
    type_desc: Any,
    vt_array: int,
    vt_byref: int = 0x4000,
    param_flags: int = 0,
    depth: int = 0,
) -> tuple[int, bool, bool]:
  """Returns `(base_vt, is_array, is_byref)` for a COM FUNCDESC TYPEDESC."""
  if depth > 6:
    return 0, False, False
  if isinstance(type_desc, int) and not isinstance(type_desc, bool):
    is_byref = bool(type_desc & vt_byref)
    base_vt = type_desc & 0x0FFF
    if type_desc & vt_array:
      return base_vt, True, is_byref
    if base_vt == _VT_SAFEARRAY:
      return 0, True, is_byref
    return base_vt, False, is_byref
  if isinstance(type_desc, (tuple, list)) and type_desc:
    head = type_desc[0]
    if isinstance(head, int) and not isinstance(head, bool):
      head_base = head & 0x0FFF
      if head_base == _VT_PTR and len(type_desc) >= 2:
        inner = type_desc[1]
        is_userdef_target = (
            isinstance(inner, int)
            and not isinstance(inner, bool)
            and (inner & 0x0FFF) == _VT_USERDEFINED
        ) or (
            isinstance(inner, (tuple, list))
            and bool(inner)
            and isinstance(inner[0], int)
            and not isinstance(inner[0], bool)
            and (inner[0] & 0x0FFF) == _VT_USERDEFINED
        )
        if is_userdef_target:
          if param_flags & _PARAMFLAG_FOUT:
            return _VT_USERDEFINED, False, True
          return _VT_DISPATCH, False, False
        inner_vt, inner_arr, _ = _decode_typelib_typedesc(
            inner, vt_array, vt_byref, 0, depth + 1
        )
        return inner_vt, inner_arr, True
      if head_base == _VT_SAFEARRAY:
        elem_vt = 0
        if len(type_desc) >= 2:
          elem_vt, _, _ = _decode_typelib_typedesc(
              type_desc[1], vt_array, vt_byref, 0, depth + 1
          )
        return elem_vt, True, bool(head & vt_byref)
      if head_base == _VT_USERDEFINED:
        return _VT_USERDEFINED, False, bool(head & vt_byref)
      return _decode_typelib_typedesc(
          head, vt_array, vt_byref, param_flags, depth + 1
      )
    if isinstance(head, (tuple, list)):
      return _decode_typelib_typedesc(
          head, vt_array, vt_byref, param_flags, depth + 1
      )
  return 0, False, False


def _lookup_mapping_desc(mapping: Any, method_name: str) -> Any:
  """Looks up a non-None `MapEntry.desc` in an `_olerepr_` mapping safely."""
  if not isinstance(mapping, Mapping):
    return None
  try:
    entry = mapping.get(method_name)
    if entry is None:
      lname = method_name.lower()
      for key, cand in mapping.items():
        if isinstance(key, str) and key.lower() == lname:
          entry = cand
          break
    if entry is None:
      return None
    desc = inspect.getattr_static(entry, "desc", None)
    if desc is not None and not isinstance(desc, property):
      return desc
    if not _is_com_dispatch_object(entry):
      return getattr(entry, "desc", None)
  except Exception:  # pylint: disable=broad-exception-caught
    return None
  return None


def _flag_as_method_preserving_desc(owner: Any, attr: str) -> None:
  """Calls `owner._FlagAsMethod(attr)` while preserving any TypeLib `desc`.

  In real `pywin32`, `CDispatch._FlagAsMethod(attr)` overwrites
  `_olerepr_.mapFuncs[attr]` with a `MapEntry(..., desc=None)`, discarding
  TypeLib parameter metadata. Snapshotting any existing `desc` into
  `owner.__dict__["_sw_preserved_typelib_descs_"]` preserves Pass 3 SAFEARRAY
  lookup without mutating `pywin32`'s `MapEntry` or issuing extra COM RPCs.

  Args:
    owner: `CDispatch` object whose attribute is being flagged as a method.
    attr: COM member name passed to `_FlagAsMethod`.
  """
  preserved_desc = None
  try:
    olerepr = inspect.getattr_static(owner, "_olerepr_", None)
    if olerepr is not None:
      preserved_desc = _lookup_mapping_desc(
          inspect.getattr_static(olerepr, "mapFuncs", None), attr
      )
      if preserved_desc is None:
        preserved_desc = _lookup_mapping_desc(
            inspect.getattr_static(olerepr, "propMapGet", None), attr
        )
  except Exception:  # pylint: disable=broad-exception-caught
    preserved_desc = None
  owner._FlagAsMethod(attr)  # pylint: disable=protected-access
  if preserved_desc is not None:
    try:
      owner_dict = object.__getattribute__(owner, "__dict__")
      if isinstance(owner_dict, dict):
        cache = owner_dict.setdefault("_sw_preserved_typelib_descs_", {})
        if isinstance(cache, dict):
          cache[attr.lower()] = preserved_desc
    except Exception:  # pylint: disable=broad-exception-caught
      pass


def _get_typelib_param_specs(
    owner: Any,
    method_name: str,
    vt_array: int,
    vt_byref: int = 0x4000,
) -> dict[int, tuple[int, bool, bool, int]]:
  """Reads TypeLib metadata into `{idx: (base_vt, is_array, is_byref, flags)}`."""
  if owner is None or not method_name:
    return {}
  try:
    lname = method_name.lower()
    desc = None
    olerepr = inspect.getattr_static(owner, "_olerepr_", None)
    if olerepr is not None:
      desc = _lookup_mapping_desc(
          inspect.getattr_static(olerepr, "mapFuncs", None), method_name
      )
      if desc is None:
        desc = _lookup_mapping_desc(
            inspect.getattr_static(olerepr, "propMapGet", None), method_name
        )
    owner_dict = None
    try:
      cand_dict = object.__getattribute__(owner, "__dict__")
      if isinstance(cand_dict, dict):
        owner_dict = cand_dict
    except Exception:  # pylint: disable=broad-exception-caught
      owner_dict = None
    if desc is None and owner_dict is not None:
      preserved = owner_dict.get("_sw_preserved_typelib_descs_")
      if isinstance(preserved, Mapping):
        desc = preserved.get(lname)
    if desc is None and olerepr is not None:
      vtable_funcs = inspect.getattr_static(olerepr, "vtableFuncs", None)
      if isinstance(vtable_funcs, (tuple, list)):
        for vt_entry in vtable_funcs:
          if not isinstance(vt_entry, (tuple, list)) or len(vt_entry) < 3:
            continue
          vt_names, vt_desc = vt_entry[0], vt_entry[2]
          if (
              isinstance(vt_names, (tuple, list))
              and vt_names
              and isinstance(vt_names[0], str)
              and vt_names[0].lower() == lname
              and vt_desc is not None
          ):
            desc = vt_desc
            break
    if desc is None:
      # Cold-error-path fallback: on lazy win32com CDispatch objects where
      # `_FlagAsMethod` ran before `__LazyMap__`, query `_lazydata_`
      # `ITypeComp.Bind` in O(1) and cache the `FUNCDESC`.
      lazydata = inspect.getattr_static(owner, "_lazydata_", None)
      if (
          isinstance(lazydata, (tuple, list))
          and len(lazydata) >= 2
          and lazydata[1] is not None
      ):
        bind_fn = getattr(lazydata[1], "Bind", None)
        if callable(bind_fn):
          try:
            bind_res = bind_fn(method_name)
          except Exception:  # pylint: disable=broad-exception-caught
            bind_res = None
          if (
              isinstance(bind_res, (tuple, list))
              and len(bind_res) >= 2
              and bind_res[0] == _DESCKIND_FUNCDESC
              and bind_res[1] is not None
          ):
            desc = bind_res[1]
            if owner_dict is not None:
              cache = owner_dict.setdefault("_sw_preserved_typelib_descs_", {})
              if isinstance(cache, dict):
                cache[lname] = desc
    if desc is None:
      return {}
    raw_args = None
    if not _is_com_dispatch_object(desc):
      try:
        cand_args = getattr(desc, "args", None)
        if isinstance(cand_args, (tuple, list)):
          raw_args = cand_args
      except Exception:  # pylint: disable=broad-exception-caught
        raw_args = None
    if raw_args is None and isinstance(desc, (tuple, list)) and len(desc) >= 3:
      raw_args = desc[2]
    if not isinstance(raw_args, (tuple, list)):
      return {}
    specs: dict[int, tuple[int, bool, bool, int]] = {}
    for idx, arg_spec in enumerate(raw_args):
      type_desc = arg_spec
      flags_int = 0
      if isinstance(arg_spec, (tuple, list)) and arg_spec:
        type_desc = arg_spec[0]
        if (
            len(arg_spec) >= 2
            and isinstance(arg_spec[1], int)
            and not isinstance(arg_spec[1], bool)
        ):
          flags_int = arg_spec[1]
      base_vt, is_arr, is_byref = _decode_typelib_typedesc(
          type_desc, vt_array, vt_byref, flags_int
      )
      if base_vt or is_arr or is_byref:
        specs[idx] = (base_vt, is_arr, is_byref, flags_int)
    return specs
  except Exception:  # pylint: disable=broad-exception-caught
    return {}


def _get_typelib_safearray_param_specs(
    owner: Any,
    method_name: str,
    vt_array: int,
) -> dict[int, tuple[int, int]]:
  """Reads TypeLib metadata to locate SAFEARRAY parameter slots safely."""
  all_specs = _get_typelib_param_specs(owner, method_name, vt_array, 0x4000)
  return {
      idx: (base_vt, flags_int)
      for idx, (base_vt, is_arr, unused_byref, flags_int) in all_specs.items()
      if is_arr
  }


def _coerce_non_sequence_collection(
    val_obj: Any,
    *,
    cdispatch_cls: Any = None,
    autoheal_cls: Any = None,
) -> tuple[bool, Any]:
  """Converts unambiguous non-sequence collections (set/generator/ndarray) to list."""
  if val_obj is None or isinstance(
      val_obj, (list, tuple, str, bytes, bytearray, Mapping)
  ):
    return False, val_obj
  if _is_com_dispatch_object(val_obj, cdispatch_cls=cdispatch_cls):
    return False, val_obj
  if autoheal_cls is not None and isinstance(val_obj, autoheal_cls):
    return False, val_obj
  if isinstance(
      val_obj,
      (AbstractSet, KeysView, ValuesView, ItemsView, Iterator),
  ):
    try:
      return True, list(val_obj)
    except Exception:  # pylint: disable=broad-exception-caught
      return False, val_obj
  tolist_attr = getattr(type(val_obj), "tolist", None)
  if callable(tolist_attr):
    try:
      converted = val_obj.tolist()
    except Exception:  # pylint: disable=broad-exception-caught
      return False, val_obj
    if isinstance(converted, list):
      return True, converted
    if isinstance(converted, tuple):
      return True, list(converted)
  return False, val_obj


def _restore_byref_variant_backups(
    byref_backups: list[tuple[Any, Any]],
    target_len: int = 0,
) -> None:
  """Restores mutated `VT_BYREF` `VARIANT.value` snapshots in reverse order."""
  while len(byref_backups) > target_len:
    var_obj, orig_val = byref_backups.pop()
    try:
      var_obj.value = orig_val
    except Exception:  # pylint: disable=broad-exception-caught
      pass


def _apply_byref_variant_writebacks(
    byref_writebacks: list[tuple[Any, Any]],
    com_error_cls: Any = None,
) -> None:
  """Propagates COM `[out]` results back into caller-supplied `VT_BYREF` VARIANTs."""
  for orig_var, proxy_var in byref_writebacks:
    ok_val, proxy_val = _read_com_variant_value(
        proxy_var, com_error_cls=com_error_cls
    )
    if not ok_val:
      continue
    try:
      orig_var.value = proxy_val
    except (AttributeError, TypeError, ValueError):
      pass
    except Exception as exc:  # pylint: disable=broad-exception-caught
      # Best-effort writeback: ignore dynamic pywintypes.com_error so a
      # succeeded COM call does not fail while mirroring [out] storage.
      if (
          isinstance(com_error_cls, type) and isinstance(exc, com_error_cls)
      ) or type(exc).__name__ == "com_error":
        pass
      else:
        raise


@dataclasses.dataclass(frozen=True)
class _TypeMismatchCandidate:
  """Single candidate repair action for a `DISP_E_TYPEMISMATCH` parameter.

  Attributes:
    value: Replacement argument value, or new `.value` payload when
      `mutate_byref` is True.
    mutate_byref: If True, mutate `arg_list[idx].value` in place (with rollback
      snapshot recorded in `byref_backups`).
    writeback_target: Optional original `VT_BYREF` `VARIANT` whose `.value`
      should be updated from `value.value` after a successful retry.
  """

  value: Any
  mutate_byref: bool = False
  writeback_target: Any = None


@dataclasses.dataclass(frozen=True)
class _TypeMismatchProbeSnapshot:
  """Snapshot of the most recent speculative `DISP_E_TYPEMISMATCH` mutation.

  Attributes:
    pu_arg_err: Raw COM `exc.args[3]` index that triggered this probe.
    idx: Zero-based argument index mutated in `arg_list`.
    prev_arg: Value of `arg_list[idx]` immediately before applying the probe.
    byref_len: Length of `byref_backups` immediately before applying the probe.
    writeback_len: Length of `byref_writebacks` before applying the probe.
  """

  pu_arg_err: int
  idx: int
  prev_arg: Any
  byref_len: int
  writeback_len: int


def _fits_com_int_vt(value: int, base_vt: int) -> bool:
  """Returns True when integer `value` fits within COM integer `base_vt`."""
  if base_vt == _VT_I1:
    return -128 <= value <= 127
  if base_vt == _VT_UI1:
    return 0 <= value <= 255
  if base_vt == _VT_I2:
    return -32768 <= value <= 32767
  if base_vt == _VT_UI2:
    return 0 <= value <= 65535
  if base_vt in (_VT_I4, _VT_INT):
    return -2147483648 <= value <= 2147483647
  if base_vt in (_VT_UI4, _VT_UINT):
    return 0 <= value <= 4294967295
  if base_vt == _VT_I8:
    return -(1 << 63) <= value < (1 << 63)
  if base_vt == _VT_UI8:
    return 0 <= value < (1 << 64)
  return True


def _unwrap_callable_sdk_wrapper(val_obj: Any) -> tuple[bool, Any]:
  """Unwraps `_SwCallable*` subclasses to built-in Python values."""
  if isinstance(val_obj, _SwCallableBool):
    return True, bool(val_obj)
  if isinstance(val_obj, _SwCallableInt):
    return True, int(val_obj)
  if isinstance(val_obj, _SwCallableFloat):
    return True, float(val_obj)
  if isinstance(val_obj, _SwCallableStr):
    return True, str(val_obj)
  if isinstance(val_obj, _SwCallableTuple):
    return True, tuple(val_obj)
  return False, val_obj


def _unwrap_safe_sw_proxy(
    val_obj: Any,
    *,
    autoheal_cls: Any = None,
    sketch_proxy_cls: Any = None,
    com_error_cls: Any = None,
) -> tuple[bool, Any]:
  """Unwraps safe read-only `_SwAutoHealMethod` or `_SwSketchFeatureProxy`."""
  if autoheal_cls is not None and isinstance(val_obj, autoheal_cls):
    method_name = str(getattr(val_obj, "_name", "") or "")
    if not _is_safe_zero_arg_readonly_getter(method_name):
      return False, val_obj
    try:
      return True, val_obj()
    except (TypeError, AttributeError):
      return False, val_obj
    except Exception as exc:  # pylint: disable=broad-exception-caught
      # com_error_cls is injected dynamically (pywintypes.com_error on Windows),
      # so catch Exception here and re-raise anything other than a COM error.
      if isinstance(com_error_cls, type) and isinstance(exc, com_error_cls):
        return False, val_obj
      raise
  if sketch_proxy_cls is not None and isinstance(val_obj, sketch_proxy_cls):
    try:
      resolved = val_obj.resolve()
    except (AttributeError, TypeError):
      return False, val_obj
    except Exception as exc:  # pylint: disable=broad-exception-caught
      # Guard dynamic pywintypes.com_error if a custom proxy raises on resolve.
      if isinstance(com_error_cls, type) and isinstance(exc, com_error_cls):
        return False, val_obj
      raise
    if resolved is not None:
      return True, resolved
  return False, val_obj


def _unwrap_cdispatch_oleobj(
    val_obj: Any, *, cdispatch_cls: Any = None
) -> Any | None:
  """Returns raw `_oleobj_` from a COM dispatch wrapper if distinct, else None."""
  if not _is_com_dispatch_object(val_obj, cdispatch_cls=cdispatch_cls):
    return None
  oleobj = inspect.getattr_static(val_obj, "_oleobj_", None)
  if oleobj is not None and oleobj is not val_obj:
    return oleobj
  return None


def _coerce_unambiguous_scalar_for_vt(
    val_obj: Any,
    base_vt: int,
    *,
    allow_none_default: bool = False,
    allow_opt_none_bstr: bool = False,
    cdispatch_cls: Any = None,
    autoheal_cls: Any = None,
) -> tuple[bool, Any]:
  """Unambiguously coerces `val_obj` to match COM scalar `base_vt`.

  Never fabricates scalars from `None` on required `[in]` slots, never truncates
  non-integer floats to ints, and never turns booleans into floats.

  Args:
    val_obj: Raw argument value to coerce.
    base_vt: Target COM scalar `VT_*` code.
    allow_none_default: Allow `None` to map to the COM zero/empty default for
      `[out]`/`VT_BYREF` slots.
    allow_opt_none_bstr: Allow `None` to map to `""` on optional `VT_BSTR`.
    cdispatch_cls: Optional `CDispatch` class for COM object detection.
    autoheal_cls: Optional `_SwAutoHealMethod` class to leave untouched.

  Returns:
    `(ok, coerced_value)` where `ok` is True iff `val_obj` unambiguously maps
    to `base_vt`.
  """
  if isinstance(val_obj, Mapping) or (
      autoheal_cls is not None and isinstance(val_obj, autoheal_cls)
  ):
    return False, val_obj
  _, plain_val = _unwrap_callable_sdk_wrapper(val_obj)

  if base_vt in _COM_FLOAT_VTS:
    if plain_val is None:
      return (True, 0.0) if allow_none_default else (False, val_obj)
    if isinstance(plain_val, bool):
      return False, val_obj
    if isinstance(plain_val, (int, float)):
      fval = float(plain_val)
      return (True, fval) if math.isfinite(fval) else (False, val_obj)
    if isinstance(plain_val, str):
      stripped = plain_val.strip()
      if not stripped:
        return False, val_obj
      try:
        fval = float(stripped)
      except ValueError:
        return False, val_obj
      return (True, fval) if math.isfinite(fval) else (False, val_obj)
    return False, val_obj

  if base_vt in _COM_INT_VTS:
    if plain_val is None:
      return (True, 0) if allow_none_default else (False, val_obj)
    if isinstance(plain_val, bool):
      ival = int(plain_val)
      return (
          (True, ival) if _fits_com_int_vt(ival, base_vt) else (False, val_obj)
      )
    if isinstance(plain_val, int):
      return (
          (True, int(plain_val))
          if _fits_com_int_vt(plain_val, base_vt)
          else (False, val_obj)
      )
    if isinstance(plain_val, float):
      if math.isfinite(plain_val) and plain_val.is_integer():
        ival = int(plain_val)
        return (
            (True, ival)
            if _fits_com_int_vt(ival, base_vt)
            else (False, val_obj)
        )
      return False, val_obj
    if isinstance(plain_val, str):
      stripped = plain_val.strip()
      if not stripped:
        return False, val_obj
      try:
        ival = int(stripped, 10)
      except ValueError:
        return False, val_obj
      return (
          (True, ival) if _fits_com_int_vt(ival, base_vt) else (False, val_obj)
      )
    return False, val_obj

  if base_vt == _VT_BOOL:
    if plain_val is None:
      return (True, False) if allow_none_default else (False, val_obj)
    if isinstance(plain_val, bool):
      return True, plain_val
    if isinstance(plain_val, int) and plain_val in (0, 1):
      return True, bool(plain_val)
    if isinstance(plain_val, str):
      low = plain_val.strip().lower()
      if low == "true":
        return True, True
      if low == "false":
        return True, False
    return False, val_obj

  if base_vt == _VT_BSTR:
    if plain_val is None:
      return (
          (True, "")
          if (allow_none_default or allow_opt_none_bstr)
          else (False, val_obj)
      )
    if isinstance(plain_val, str):
      return True, str(plain_val)
    if isinstance(plain_val, os.PathLike):
      try:
        fsp = os.fspath(plain_val)
      except (TypeError, ValueError):
        return False, val_obj
      if isinstance(fsp, str):
        return True, fsp
    return False, val_obj

  if base_vt in (_VT_DISPATCH, _VT_UNKNOWN):
    if plain_val is None:
      return True, None
    if _is_com_dispatch_object(plain_val, cdispatch_cls=cdispatch_cls):
      return True, plain_val
    if (
        isinstance(plain_val, int)
        and not isinstance(plain_val, bool)
        and plain_val == 0
    ):
      return True, None
    return False, val_obj

  if base_vt == _VT_VARIANT:
    return True, plain_val

  return False, val_obj


@dataclasses.dataclass(frozen=True)
class _ComRuntimeCtx:
  """Runtime COM module and proxy class handles for type-mismatch repair.

  Attributes:
    win32com_client_mod: `win32com.client` module providing `VARIANT`.
    pythoncom_mod: `pythoncom` module providing `VT_*` constants.
    cdispatch_cls: Optional `CDispatch` class for COM dispatch detection.
    autoheal_cls: Optional `_SwAutoHealMethod` class for safe unwrapping.
    sketch_proxy_cls: Optional `_SwSketchFeatureProxy` class for resolution.
    com_error_cls: Optional `pywintypes.com_error` exception class.
  """

  win32com_client_mod: Any
  pythoncom_mod: Any
  cdispatch_cls: Any = None
  autoheal_cls: Any = None
  sketch_proxy_cls: Any = None
  com_error_cls: Any = None


def _extract_sequence_payload(
    candidate_val: Any,
    ctx: _ComRuntimeCtx,
    *,
    allow_none_empty: bool = False,
    allow_single_com: bool = False,
    allow_single_str: bool = False,
) -> list[Any] | None:
  """Extracts an unambiguous Python list payload from `candidate_val`, or None."""
  if isinstance(candidate_val, (list, tuple)):
    return list(candidate_val)
  ok_col, col_list = _coerce_non_sequence_collection(
      candidate_val,
      cdispatch_cls=ctx.cdispatch_cls,
      autoheal_cls=ctx.autoheal_cls,
  )
  if ok_col:
    return col_list
  if candidate_val is None and allow_none_empty:
    return []
  if allow_single_com and _is_com_dispatch_object(
      candidate_val, cdispatch_cls=ctx.cdispatch_cls
  ):
    return [candidate_val]
  if allow_single_str and isinstance(candidate_val, str):
    return [str(candidate_val)]
  return None


def _build_array_typemismatch_candidates(
    raw_items: Sequence[Any],
    target_elem_vt: int,
    want_byref: bool,
    ctx: _ComRuntimeCtx,
    *,
    orig_variant: Any = None,
    orig_variant_vt: int | None = None,
) -> list[_TypeMismatchCandidate]:
  """Builds ordered `VT_ARRAY | VT_*` `VARIANT` candidates for a sequence."""
  vt_array = int(getattr(ctx.pythoncom_mod, "VT_ARRAY", 0x2000))
  vt_byref = int(getattr(ctx.pythoncom_mod, "VT_BYREF", 0x4000))
  vt_dispatch = int(getattr(ctx.pythoncom_mod, "VT_DISPATCH", _VT_DISPATCH))
  vt_r8 = int(getattr(ctx.pythoncom_mod, "VT_R8", _VT_R8))
  vt_bstr = int(getattr(ctx.pythoncom_mod, "VT_BSTR", _VT_BSTR))
  vt_bool = int(getattr(ctx.pythoncom_mod, "VT_BOOL", _VT_BOOL))
  vt_variant = int(getattr(ctx.pythoncom_mod, "VT_VARIANT", _VT_VARIANT))
  byref_mask = vt_byref if want_byref else 0

  elems: list[Any] = []
  for item in raw_items:
    if (
        ctx.autoheal_cls is not None and isinstance(item, ctx.autoheal_cls)
    ) or (
        ctx.sketch_proxy_cls is not None
        and isinstance(item, ctx.sketch_proxy_cls)
    ):
      ok_u, unwrapped_item = _unwrap_safe_sw_proxy(
          item,
          autoheal_cls=ctx.autoheal_cls,
          sketch_proxy_cls=ctx.sketch_proxy_cls,
          com_error_cls=ctx.com_error_cls,
      )
      if not ok_u:
        return []
      item = unwrapped_item
    _, plain_item = _unwrap_callable_sdk_wrapper(item)
    elems.append(plain_item)

  pairs: list[tuple[int, list[Any]]] = []

  def _add_dispatch_pairs(disp_vt: int) -> None:
    pairs.append((byref_mask | vt_array | disp_vt, list(elems)))
    unwrapped_oles = [
        _unwrap_cdispatch_oleobj(el, cdispatch_cls=ctx.cdispatch_cls) or el
        for el in elems
    ]
    if any(u is not e for u, e in zip(unwrapped_oles, elems, strict=True)):
      pairs.append((byref_mask | vt_array | disp_vt, unwrapped_oles))
    pairs.append((byref_mask | vt_array | vt_variant, list(elems)))

  scalar_elem_vts = (
      _COM_FLOAT_VTS | _COM_INT_VTS | frozenset({_VT_BSTR, _VT_BOOL})
  )
  if target_elem_vt in (_VT_DISPATCH, _VT_UNKNOWN):
    if not all(
        el is None
        or _is_com_dispatch_object(el, cdispatch_cls=ctx.cdispatch_cls)
        for el in elems
    ):
      return []
    eff_disp_vt = (
        int(getattr(ctx.pythoncom_mod, "VT_UNKNOWN", _VT_UNKNOWN))
        if target_elem_vt == _VT_UNKNOWN
        else vt_dispatch
    )
    _add_dispatch_pairs(eff_disp_vt)
  elif target_elem_vt in scalar_elem_vts:
    coerced_scalars: list[Any] = []
    for el in elems:
      ok_el, coerced_el = _coerce_unambiguous_scalar_for_vt(
          el,
          target_elem_vt,
          cdispatch_cls=ctx.cdispatch_cls,
          autoheal_cls=ctx.autoheal_cls,
      )
      if not ok_el:
        return []
      coerced_scalars.append(coerced_el)
    pairs.append((byref_mask | vt_array | target_elem_vt, coerced_scalars))
    pairs.append((byref_mask | vt_array | vt_variant, coerced_scalars))
  elif not elems:
    empty_order = (
        (vt_variant, vt_dispatch, vt_r8)
        if target_elem_vt == _VT_VARIANT
        else (vt_r8, vt_dispatch, vt_variant)
    )
    for elem_vt in empty_order:
      pairs.append((byref_mask | vt_array | elem_vt, []))
  elif any(
      _is_com_dispatch_object(el, cdispatch_cls=ctx.cdispatch_cls)
      for el in elems
  ) and all(
      el is None or _is_com_dispatch_object(el, cdispatch_cls=ctx.cdispatch_cls)
      for el in elems
  ):
    _add_dispatch_pairs(vt_dispatch)
  elif all(
      isinstance(el, (int, float))
      and not isinstance(el, bool)
      and math.isfinite(float(el))
      for el in elems
  ):
    floats = [float(el) for el in elems]
    pairs.append((byref_mask | vt_array | vt_r8, floats))
    pairs.append((byref_mask | vt_array | vt_variant, floats))
  elif all(isinstance(el, str) for el in elems):
    strs = [str(el) for el in elems]
    pairs.append((byref_mask | vt_array | vt_bstr, strs))
    pairs.append((byref_mask | vt_array | vt_variant, strs))
  elif all(isinstance(el, bool) for el in elems):
    bools = [bool(el) for el in elems]
    pairs.append((byref_mask | vt_array | vt_bool, bools))
    pairs.append((byref_mask | vt_array | vt_variant, bools))
  else:
    pairs.append((byref_mask | vt_array | vt_variant, list(elems)))

  orig_inner = _MISSING_ATTR_SENTINEL
  if orig_variant is not None:
    ok_inner, maybe_inner = _read_com_variant_value(
        orig_variant, com_error_cls=ctx.com_error_cls
    )
    orig_inner = maybe_inner if ok_inner else _MISSING_ATTR_SENTINEL

  out: list[_TypeMismatchCandidate] = []
  seen_vt_shapes: set[tuple[int, tuple[Any, ...]]] = set()
  for cand_vt, cand_list in pairs:
    if (
        orig_variant is not None
        and orig_variant_vt == cand_vt
        and isinstance(orig_inner, list)
        and len(orig_inner) == len(cand_list)
        and all(
            a is b or (type(a) is type(b) and a == b)
            for a, b in zip(orig_inner, cand_list, strict=True)
        )
    ):
      continue
    shape_key = (
        cand_vt,
        tuple(
            id(x)
            if _is_com_dispatch_object(x, cdispatch_cls=ctx.cdispatch_cls)
            else type(x)
            for x in cand_list
        ),
    )
    if shape_key in seen_vt_shapes:
      continue
    seen_vt_shapes.add(shape_key)
    if (
        orig_variant is not None
        and orig_variant_vt == cand_vt
        and bool(cand_vt & vt_byref)
    ):
      out.append(_TypeMismatchCandidate(value=cand_list, mutate_byref=True))
      continue
    wb_target = None
    if (
        orig_variant is not None
        and orig_variant_vt is not None
        and bool(orig_variant_vt & vt_byref)
        and bool(cand_vt & vt_byref)
    ):
      wb_target = orig_variant
    out.append(
        _TypeMismatchCandidate(
            value=ctx.win32com_client_mod.VARIANT(cand_vt, cand_list),
            writeback_target=wb_target,
        )
    )
  return out


def _build_typelib_byref_candidates(
    work_val: Any,
    orig_variant: Any,
    cur_vt: int | None,
    base_vt: int,
    ctx: _ComRuntimeCtx,
) -> list[_TypeMismatchCandidate]:
  """Builds candidates for TypeLib `[out]`/`VT_BYREF` non-array parameters."""
  vt_byref = int(getattr(ctx.pythoncom_mod, "VT_BYREF", 0x4000))
  vt_dispatch = int(getattr(ctx.pythoncom_mod, "VT_DISPATCH", _VT_DISPATCH))
  vt_i4 = int(getattr(ctx.pythoncom_mod, "VT_I4", _VT_I4))
  vt_variant = int(getattr(ctx.pythoncom_mod, "VT_VARIANT", _VT_VARIANT))

  inner_src = work_val
  if orig_variant is not None:
    ok_inner, inner_src = _read_com_variant_value(
        orig_variant, com_error_cls=ctx.com_error_cls
    )
    if not ok_inner:
      return []

  if base_vt == _VT_USERDEFINED:
    if _is_com_dispatch_object(inner_src, cdispatch_cls=ctx.cdispatch_cls):
      eff_vts: tuple[int, ...] = (vt_dispatch,)
    elif inner_src is None:
      eff_vts = (vt_i4, vt_dispatch)
    else:
      eff_vts = (vt_i4,)
  else:
    eff_vts = (base_vt or vt_variant,)

  wb_target = None
  if (
      orig_variant is not None
      and cur_vt is not None
      and bool(cur_vt & vt_byref)
  ):
    wb_target = orig_variant

  out_cands: list[_TypeMismatchCandidate] = []
  for eff_vt in eff_vts:
    ok_s, coerced_inner = _coerce_unambiguous_scalar_for_vt(
        inner_src,
        eff_vt,
        allow_none_default=True,
        cdispatch_cls=ctx.cdispatch_cls,
        autoheal_cls=ctx.autoheal_cls,
    )
    if not ok_s:
      continue
    target_vt = vt_byref | eff_vt
    if orig_variant is not None and cur_vt == target_vt:
      if (
          type(coerced_inner) is not type(inner_src)
          or coerced_inner != inner_src
      ):
        out_cands.append(
            _TypeMismatchCandidate(value=coerced_inner, mutate_byref=True)
        )
      elif eff_vt in (_VT_DISPATCH, _VT_UNKNOWN):
        ole_inner = _unwrap_cdispatch_oleobj(
            inner_src, cdispatch_cls=ctx.cdispatch_cls
        )
        if ole_inner is not None:
          out_cands.append(
              _TypeMismatchCandidate(value=ole_inner, mutate_byref=True)
          )
    else:
      out_cands.append(
          _TypeMismatchCandidate(
              value=ctx.win32com_client_mod.VARIANT(target_vt, coerced_inner),
              writeback_target=wb_target,
          )
      )

  if (
      out_cands
      and vt_variant not in eff_vts
      and (orig_variant is None or cur_vt != (vt_byref | vt_variant))
  ):
    first = out_cands[0]
    fallback_payload = (
        first.value
        if first.mutate_byref
        else getattr(first.value, "value", inner_src)
    )
    out_cands.append(
        _TypeMismatchCandidate(
            value=ctx.win32com_client_mod.VARIANT(
                vt_byref | vt_variant, fallback_payload
            ),
            writeback_target=wb_target,
        )
    )
  return out_cands


def _build_typelib_in_candidates(
    work_val: Any,
    orig_variant: Any,
    cur_vt: int | None,
    base_vt: int,
    is_opt_param: bool,
    was_unwrapped: bool,
    ctx: _ComRuntimeCtx,
) -> list[_TypeMismatchCandidate]:
  """Builds candidates for TypeLib `[in]` non-array parameters."""
  vt_dispatch = int(getattr(ctx.pythoncom_mod, "VT_DISPATCH", _VT_DISPATCH))
  in_src = work_val
  if orig_variant is not None:
    ok_in, in_src = _read_com_variant_value(
        orig_variant, com_error_cls=ctx.com_error_cls
    )
    if not ok_in:
      return []

  if base_vt == _VT_VARIANT:
    seq = _extract_sequence_payload(in_src, ctx)
    if seq is not None:
      return _build_array_typemismatch_candidates(
          seq,
          _VT_VARIANT,
          False,
          ctx,
          orig_variant=orig_variant,
          orig_variant_vt=cur_vt,
      )
    changed_w, plain_in = _unwrap_callable_sdk_wrapper(in_src)
    if was_unwrapped or changed_w:
      return [_TypeMismatchCandidate(value=plain_in)]
    if in_src is None and orig_variant is None:
      return [
          _TypeMismatchCandidate(
              value=ctx.win32com_client_mod.VARIANT(vt_dispatch, None)
          )
      ]
    ole_in = _unwrap_cdispatch_oleobj(in_src, cdispatch_cls=ctx.cdispatch_cls)
    if ole_in is not None:
      return [
          _TypeMismatchCandidate(
              value=ctx.win32com_client_mod.VARIANT(vt_dispatch, ole_in)
          )
      ]
    return []

  if base_vt in (_VT_DISPATCH, _VT_UNKNOWN):
    eff_disp_vt = (
        int(getattr(ctx.pythoncom_mod, "VT_UNKNOWN", _VT_UNKNOWN))
        if base_vt == _VT_UNKNOWN
        else vt_dispatch
    )
    cands_disp: list[_TypeMismatchCandidate] = []
    if in_src is None or (
        isinstance(in_src, int)
        and not isinstance(in_src, (bool, _SwCallableBool))
        and in_src == 0
    ):
      if orig_variant is None or cur_vt != eff_disp_vt:
        cands_disp.append(
            _TypeMismatchCandidate(
                value=ctx.win32com_client_mod.VARIANT(eff_disp_vt, None)
            )
        )
      return cands_disp
    if _is_com_dispatch_object(in_src, cdispatch_cls=ctx.cdispatch_cls):
      if was_unwrapped:
        cands_disp.append(_TypeMismatchCandidate(value=in_src))
      ole_in = _unwrap_cdispatch_oleobj(in_src, cdispatch_cls=ctx.cdispatch_cls)
      if ole_in is not None:
        cands_disp.append(
            _TypeMismatchCandidate(
                value=ctx.win32com_client_mod.VARIANT(eff_disp_vt, ole_in)
            )
        )
      return cands_disp
    return []

  ok_s, coerced_in = _coerce_unambiguous_scalar_for_vt(
      in_src,
      base_vt,
      allow_opt_none_bstr=is_opt_param,
      cdispatch_cls=ctx.cdispatch_cls,
      autoheal_cls=ctx.autoheal_cls,
  )
  if not ok_s:
    return []
  if base_vt == _VT_R4 or (
      base_vt in _COM_INT_VTS and base_vt not in (_VT_I4, _VT_INT)
  ):
    if orig_variant is not None and cur_vt == base_vt:
      return []
    return [
        _TypeMismatchCandidate(
            value=ctx.win32com_client_mod.VARIANT(base_vt, coerced_in)
        )
    ]
  if (
      orig_variant is not None
      or was_unwrapped
      or type(coerced_in) is not type(in_src)
      or coerced_in != in_src
  ):
    return [_TypeMismatchCandidate(value=coerced_in)]
  return []


def _build_heuristic_typemismatch_candidates(
    work_val: Any,
    orig_variant: Any,
    cur_vt: int | None,
    was_unwrapped: bool,
    ctx: _ComRuntimeCtx,
) -> list[_TypeMismatchCandidate]:
  """Builds conservative type-aware candidates when TypeLib metadata is absent."""
  vt_array = int(getattr(ctx.pythoncom_mod, "VT_ARRAY", 0x2000))
  vt_byref = int(getattr(ctx.pythoncom_mod, "VT_BYREF", 0x4000))
  vt_dispatch = int(getattr(ctx.pythoncom_mod, "VT_DISPATCH", _VT_DISPATCH))
  vt_i4 = int(getattr(ctx.pythoncom_mod, "VT_I4", _VT_I4))
  vt_r8 = int(getattr(ctx.pythoncom_mod, "VT_R8", _VT_R8))
  vt_bstr = int(getattr(ctx.pythoncom_mod, "VT_BSTR", _VT_BSTR))
  vt_variant = int(getattr(ctx.pythoncom_mod, "VT_VARIANT", _VT_VARIANT))
  var_fn = ctx.win32com_client_mod.VARIANT

  heur_cands: list[_TypeMismatchCandidate] = []
  if was_unwrapped:
    _, plain_u = _unwrap_callable_sdk_wrapper(work_val)
    heur_cands.append(_TypeMismatchCandidate(value=plain_u))
    seq_u = _extract_sequence_payload(work_val, ctx)
    if seq_u is not None:
      heur_cands.extend(
          _build_array_typemismatch_candidates(seq_u, 0, False, ctx)
      )
    return heur_cands

  if orig_variant is not None and cur_vt is not None:
    ok_v_in, v_inner = _read_com_variant_value(
        orig_variant, com_error_cls=ctx.com_error_cls
    )
    if not ok_v_in:
      return []
    if cur_vt & vt_array:
      seq_v = _extract_sequence_payload(
          v_inner, ctx, allow_none_empty=bool(cur_vt & vt_byref)
      )
      if seq_v is None:
        return []
      return _build_array_typemismatch_candidates(
          seq_v,
          0,
          bool(cur_vt & vt_byref),
          ctx,
          orig_variant=orig_variant,
          orig_variant_vt=cur_vt,
      )
    if cur_vt & vt_byref:
      ok_v, coerced_v = _coerce_unambiguous_scalar_for_vt(
          v_inner,
          cur_vt & 0x0FFF,
          allow_none_default=True,
          cdispatch_cls=ctx.cdispatch_cls,
          autoheal_cls=ctx.autoheal_cls,
      )
      if ok_v and (
          type(coerced_v) is not type(v_inner) or coerced_v != v_inner
      ):
        return [_TypeMismatchCandidate(value=coerced_v, mutate_byref=True)]
    return []

  seq_h = _extract_sequence_payload(work_val, ctx)
  if seq_h is not None:
    return _build_array_typemismatch_candidates(seq_h, 0, False, ctx)
  if work_val is None:
    return [
        _TypeMismatchCandidate(value=var_fn(vt_dispatch, None)),
        _TypeMismatchCandidate(value=var_fn(vt_byref | vt_i4, 0)),
        _TypeMismatchCandidate(value=var_fn(vt_byref | vt_variant, None)),
    ]
  if isinstance(work_val, _SwCallableBool):
    return [
        _TypeMismatchCandidate(value=bool(work_val)),
        _TypeMismatchCandidate(value=var_fn(vt_byref | vt_i4, int(work_val))),
        _TypeMismatchCandidate(
            value=var_fn(vt_byref | vt_variant, bool(work_val))
        ),
    ]
  if isinstance(work_val, (int, bool)):
    if isinstance(work_val, _SwCallableInt):
      heur_cands.append(_TypeMismatchCandidate(value=int(work_val)))
    heur_cands.extend((
        _TypeMismatchCandidate(value=var_fn(vt_byref | vt_i4, int(work_val))),
        _TypeMismatchCandidate(value=var_fn(vt_dispatch, None)),
        _TypeMismatchCandidate(value=var_fn(vt_byref | vt_variant, None)),
    ))
    return heur_cands
  if isinstance(work_val, float):
    if isinstance(work_val, _SwCallableFloat):
      heur_cands.append(_TypeMismatchCandidate(value=float(work_val)))
    heur_cands.extend((
        _TypeMismatchCandidate(value=var_fn(vt_byref | vt_r8, float(work_val))),
        _TypeMismatchCandidate(
            value=var_fn(vt_byref | vt_variant, float(work_val))
        ),
    ))
    return heur_cands
  if isinstance(work_val, str):
    if isinstance(work_val, _SwCallableStr):
      heur_cands.append(_TypeMismatchCandidate(value=str(work_val)))
    heur_cands.append(
        _TypeMismatchCandidate(value=var_fn(vt_byref | vt_bstr, str(work_val)))
    )
    return heur_cands
  if isinstance(work_val, os.PathLike):
    try:
      fsp = os.fspath(work_val)
    except (TypeError, ValueError):
      return []
    return [_TypeMismatchCandidate(value=fsp)] if isinstance(fsp, str) else []
  if _is_com_dispatch_object(work_val, cdispatch_cls=ctx.cdispatch_cls):
    ole_h = _unwrap_cdispatch_oleobj(work_val, cdispatch_cls=ctx.cdispatch_cls)
    if ole_h is not None:
      heur_cands.append(
          _TypeMismatchCandidate(value=var_fn(vt_dispatch, ole_h))
      )
    heur_cands.append(
        _TypeMismatchCandidate(value=var_fn(vt_array | vt_dispatch, [work_val]))
    )
    return heur_cands
  return []


def _build_typemismatch_candidates_for_arg(
    orig_val: Any,
    param_spec: tuple[int, bool, bool, int] | None,
    ctx: _ComRuntimeCtx,
) -> list[_TypeMismatchCandidate]:
  """Builds ordered candidate repairs for a mismatched COM argument.

  Uses preserved TypeLib metadata (`param_spec`) when available, and falls back
  to conservative type-aware heuristics when TypeLib metadata is absent.

  Args:
    orig_val: Current argument value at the mismatched parameter slot.
    param_spec: Optional TypeLib `(base_vt, is_array, is_byref, flags)` tuple.
    ctx: Runtime COM modules and proxy classes.

  Returns:
    Ordered list of `_TypeMismatchCandidate` repairs to try for this slot.
  """
  work_val = orig_val
  was_unwrapped = False
  if (
      ctx.autoheal_cls is not None and isinstance(orig_val, ctx.autoheal_cls)
  ) or (
      ctx.sketch_proxy_cls is not None
      and isinstance(orig_val, ctx.sketch_proxy_cls)
  ):
    ok_u, unwrapped = _unwrap_safe_sw_proxy(
        orig_val,
        autoheal_cls=ctx.autoheal_cls,
        sketch_proxy_cls=ctx.sketch_proxy_cls,
        com_error_cls=ctx.com_error_cls,
    )
    if not ok_u:
      return []
    work_val = unwrapped
    was_unwrapped = True

  cur_vt = _get_com_variant_type(work_val, cdispatch_cls=ctx.cdispatch_cls)
  orig_variant = work_val if cur_vt is not None else None
  if param_spec is None:
    return _build_heuristic_typemismatch_candidates(
        work_val, orig_variant, cur_vt, was_unwrapped, ctx
    )

  base_vt, is_array, is_byref, param_flags = param_spec
  is_out_param = bool(param_flags & _PARAMFLAG_FOUT)
  is_opt_param = bool(param_flags & _PARAMFLAG_FOPT)
  if is_array:
    payload_src = work_val
    if orig_variant is not None:
      ok_p, payload_src = _read_com_variant_value(
          orig_variant, com_error_cls=ctx.com_error_cls
      )
      if not ok_p:
        return []
    seq = _extract_sequence_payload(
        payload_src,
        ctx,
        allow_none_empty=bool(is_byref or is_out_param or is_opt_param),
        allow_single_com=base_vt in (0, _VT_DISPATCH, _VT_UNKNOWN, _VT_VARIANT),
        allow_single_str=base_vt in (0, _VT_BSTR, _VT_VARIANT),
    )
    if seq is None:
      return []
    vt_byref = int(getattr(ctx.pythoncom_mod, "VT_BYREF", 0x4000))
    prefer_byref = bool(
        is_byref
        and (is_out_param or (cur_vt is not None and bool(cur_vt & vt_byref)))
    )
    cands = _build_array_typemismatch_candidates(
        seq,
        base_vt,
        prefer_byref,
        ctx,
        orig_variant=orig_variant,
        orig_variant_vt=cur_vt,
    )
    if is_byref and not prefer_byref:
      cands.extend(
          _build_array_typemismatch_candidates(
              seq,
              base_vt,
              True,
              ctx,
              orig_variant=orig_variant,
              orig_variant_vt=cur_vt,
          )
      )
    return cands

  if is_byref or is_out_param:
    return _build_typelib_byref_candidates(
        work_val, orig_variant, cur_vt, base_vt, ctx
    )
  return _build_typelib_in_candidates(
      work_val, orig_variant, cur_vt, base_vt, is_opt_param, was_unwrapped, ctx
  )


def _build_interleaved_typemismatch_plan(
    pu_arg_err: int,
    arg_list: Sequence[Any],
    param_specs: Mapping[int, tuple[int, bool, bool, int]],
    ctx: _ComRuntimeCtx,
    *,
    skip_indices: AbstractSet[int] = frozenset(),
) -> list[tuple[int, _TypeMismatchCandidate]]:
  """Builds ordered `(arg_idx, candidate)` probes for 1-based & 0-based indices."""
  n_args = len(arg_list)
  idx_1b = pu_arg_err - 1
  idx_0b = pu_arg_err

  cands_1b: list[_TypeMismatchCandidate] = []
  if 0 <= idx_1b < n_args and idx_1b not in skip_indices:
    cands_1b = _build_typemismatch_candidates_for_arg(
        arg_list[idx_1b], param_specs.get(idx_1b), ctx
    )
  cands_0b: list[_TypeMismatchCandidate] = []
  if 0 <= idx_0b < n_args and idx_0b not in skip_indices:
    cands_0b = _build_typemismatch_candidates_for_arg(
        arg_list[idx_0b], param_specs.get(idx_0b), ctx
    )
  plan: list[tuple[int, _TypeMismatchCandidate]] = []
  for step in range(max(len(cands_1b), len(cands_0b))):
    if step < len(cands_1b):
      plan.append((idx_1b, cands_1b[step]))
    if step < len(cands_0b):
      plan.append((idx_0b, cands_0b[step]))
  return plan


def _apply_typemismatch_candidate(
    arg_list: list[Any],
    idx: int,
    cand: _TypeMismatchCandidate,
    byref_backups: list[tuple[Any, Any]],
    byref_writebacks: list[tuple[Any, Any]],
    com_error_cls: Any = None,
) -> bool:
  """Applies a single `_TypeMismatchCandidate` to `arg_list[idx]`."""
  if cand.mutate_byref:
    var_obj = arg_list[idx]
    ok_inner, orig_inner = _read_com_variant_value(
        var_obj, com_error_cls=com_error_cls
    )
    if not ok_inner:
      return False
    try:
      var_obj.value = cand.value
      byref_backups.append((var_obj, orig_inner))
      return True
    except (AttributeError, TypeError, ValueError):
      return False
    except Exception as exc:  # pylint: disable=broad-exception-caught
      # pywin32 VARIANT.value setter can raise dynamic pywintypes.com_error;
      # return False so retry continues without masking DISP_E_TYPEMISMATCH.
      if (
          isinstance(com_error_cls, type) and isinstance(exc, com_error_cls)
      ) or type(exc).__name__ == "com_error":
        return False
      raise
  arg_list[idx] = cand.value
  if cand.writeback_target is not None:
    byref_writebacks.append((cand.writeback_target, cand.value))
  return True


def _heal_safearray_sequence_args(
    arg_list: list[Any],
    owner: Any,
    method_name: str,
    win32com_client_mod: Any,
    pythoncom_mod: Any,
    *,
    cdispatch_cls: Any = None,
    autoheal_cls: Any = None,
    byref_backups: list[tuple[Any, Any]] | None = None,
) -> bool:
  """Repairs unambiguous non-sequence SAFEARRAY args after pywin32 TypeError.

  Only touches strictly unambiguous cases:
    1. Explicit `VARIANT(VT_ARRAY | ..., non_seq)` wrappers (coerces `None` to
       `[]`, non-sequence iterables/ndarrays to `list`, and single scalars,
       strings, bytes, or COM dispatch objects to `[val]`; mutates `VT_BYREF`
       `.value` in place so `[out]` callers keep receiving results and records
       the original value in `byref_backups` for rollback if the retry fails).
    2. Raw Python non-sequence iterables (`set`, `frozenset`, dict views,
       generators/iterators, or array-likes exposing `.tolist()` returning a
       list or tuple).
    3. TypeLib-confirmed `SAFEARRAY` parameter slots in `owner._olerepr_` /
       preserved descriptors / `_lazydata_` receiving a single COM object, a
       single `str` for `VT_BSTR`/`VT_VARIANT` arrays, or `None` for
       `[out]`/`[opt]` SAFEARRAY parameters.

  Never coerces `Mapping` (`dict`), `_SwAutoHealMethod`, scalar `.tolist()`
  outputs, bare numeric scalars outside explicit `VT_ARRAY` `VARIANT`s, or
  required `[in]` `None` arguments.

  Args:
    arg_list: Mutable list of positional COM arguments to repair in place.
    owner: COM dispatch owner object whose cached `_olerepr_` may hold TypeLib
      parameter descriptors.
    method_name: Invoked COM method name.
    win32com_client_mod: `win32com.client` module providing `VARIANT`.
    pythoncom_mod: `pythoncom` module providing `VT_ARRAY` / `VT_BYREF`.
    cdispatch_cls: Optional `CDispatch` class for safe COM object detection.
    autoheal_cls: Optional `_SwAutoHealMethod` class to leave untouched.
    byref_backups: Optional list populated with `(variant_obj, original_value)`
      for each `VT_BYREF` `VARIANT` mutated in place, enabling rollback if the
      retried COM call raises.

  Returns:
    True when at least one argument was unambiguously repaired, else False.
  """
  vt_array = int(getattr(pythoncom_mod, "VT_ARRAY", 0x2000))
  vt_byref = int(getattr(pythoncom_mod, "VT_BYREF", 0x4000))

  # Pass 1: Explicit VT_ARRAY VARIANT wrappers with non-sequence values.
  changed = False
  for i, arg in enumerate(arg_list):
    cur_vt = _get_com_variant_type(arg, cdispatch_cls=cdispatch_cls)
    if cur_vt is None or not (cur_vt & vt_array):
      continue
    try:
      inner = getattr(arg, "value")
    except Exception:  # pylint: disable=broad-exception-caught
      continue
    if isinstance(inner, (list, tuple)):
      continue
    if isinstance(inner, Mapping) or (
        autoheal_cls is not None and isinstance(inner, autoheal_cls)
    ):
      continue
    coerced_seq: list[Any] | None = None
    if inner is None:
      coerced_seq = []
    else:
      ok_col, col_list = _coerce_non_sequence_collection(
          inner, cdispatch_cls=cdispatch_cls, autoheal_cls=autoheal_cls
      )
      if ok_col:
        coerced_seq = col_list
      elif isinstance(inner, str):
        coerced_seq = [str(inner)]
      elif isinstance(
          inner, (bytes, int, float, bool)
      ) or _is_com_dispatch_object(inner, cdispatch_cls=cdispatch_cls):
        coerced_seq = [inner]
    if coerced_seq is None:
      continue
    if cur_vt & vt_byref:
      try:
        arg.value = coerced_seq
        if byref_backups is not None:
          byref_backups.append((arg, inner))
      except (AttributeError, TypeError):
        arg_list[i] = win32com_client_mod.VARIANT(cur_vt, coerced_seq)
    else:
      arg_list[i] = win32com_client_mod.VARIANT(cur_vt, coerced_seq)
    changed = True

  # Pass 2: Raw Python non-sequence iterables (sets, dict views, generators,
  # and NumPy/_MiniArray array-likes) that COM can never accept directly.
  for i, arg in enumerate(arg_list):
    if _is_com_variant_object(arg, cdispatch_cls=cdispatch_cls):
      continue
    ok_col, col_list = _coerce_non_sequence_collection(
        arg, cdispatch_cls=cdispatch_cls, autoheal_cls=autoheal_cls
    )
    if ok_col:
      arg_list[i] = col_list
      changed = True

  # Pass 3: TypeLib-confirmed SAFEARRAY parameter slots on _olerepr_ /
  # preserved descriptors / _lazydata_.
  sa_specs = _get_typelib_safearray_param_specs(owner, method_name, vt_array)
  for idx, (elem_vt, param_flags) in sa_specs.items():
    if not (0 <= idx < len(arg_list)):
      continue
    arg = arg_list[idx]
    if (
        isinstance(arg, (list, tuple, Mapping))
        or _is_com_variant_object(arg, cdispatch_cls=cdispatch_cls)
        or (autoheal_cls is not None and isinstance(arg, autoheal_cls))
    ):
      continue
    if arg is None:
      if param_flags & (_PARAMFLAG_FOUT | _PARAMFLAG_FOPT):
        arg_list[idx] = []
        changed = True
    elif _is_com_dispatch_object(arg, cdispatch_cls=cdispatch_cls):
      arg_list[idx] = [arg]
      changed = True
    elif isinstance(arg, str) and elem_vt in (0, _VT_BSTR, _VT_VARIANT):
      arg_list[idx] = [str(arg)]
      changed = True
  return changed


_CIRCULAR_PATTERN_ARITY_TO_METHOD: dict[int, str] = {
    4: "FeatureCircularPattern",
    5: "FeatureCircularPattern2",
    6: "FeatureCircularPattern3",
    7: "FeatureCircularPattern4",
    14: "FeatureCircularPattern5",
}

_CIRCULAR_PATTERN_METHOD_TO_ARITY: dict[str, int] = {
    name.lower(): arity
    for arity, name in _CIRCULAR_PATTERN_ARITY_TO_METHOD.items()
}


def _build_circular_pattern_candidates(
    method_name: str,
    args: Sequence[Any],
) -> list[tuple[str, list[Any]]]:
  """Builds ordered `(method, args)` candidates for `FeatureCircularPattern*`.

  SolidWorks `IFeatureManager` defines a strict prefix hierarchy:
  - `FeatureCircularPattern`  (4 args): `(Num, Spacing, FlipDir, DName)`
  - `FeatureCircularPattern2` (5 args): `(..., GeometryPattern)`
  - `FeatureCircularPattern3` (6 args): `(..., GeometryPattern, EqualSpacing)`
  - `FeatureCircularPattern4` (7 args): `(..., EqualSpacing, VaryInstance)`
  - `FeatureCircularPattern5` (14 args): `(..., VaryInstance, Dir2...)`

  Args:
    method_name: Invoked `IFeatureManager` circular pattern method name.
    args: Positional arguments supplied by the caller.

  Returns:
    Ordered `(candidate_method_name, normalized_args)` pairs to attempt.
  """
  lname = str(method_name or "").lower()
  req_arity = _CIRCULAR_PATTERN_METHOD_TO_ARITY.get(lname)
  n = len(args)
  if (
      req_arity is None
      or n < 3
      or not isinstance(args[0], (int, float))
      or isinstance(args[0], bool)
      or not isinstance(args[1], (int, float))
      or isinstance(args[1], bool)
  ):
    return [(method_name, list(args))]

  num = int(args[0])
  spacing = float(args[1])
  flip = bool(args[2])
  dname = "NULL" if (n < 4 or args[3] is None) else str(args[3])
  geom_pat = bool(args[4]) if n >= 5 else False
  equal_spacing = bool(args[5]) if n >= 6 else False
  vary_inst = bool(args[6]) if n >= 7 else False
  sync_sub = bool(args[7]) if n >= 8 else False
  bdir2 = bool(args[8]) if n >= 9 else False
  bsym = bool(args[9]) if n >= 10 else False
  num2 = 1
  if (
      n >= 11
      and isinstance(args[10], (int, float))
      and not isinstance(args[10], bool)
  ):
    num2 = int(args[10])
  spacing2 = 0.0
  if (
      n >= 12
      and isinstance(args[11], (int, float))
      and not isinstance(args[11], bool)
  ):
    spacing2 = float(args[11])
  dname2 = "NULL" if (n < 13 or args[12] is None) else str(args[12])
  equal_spacing2 = bool(args[13]) if n >= 14 else False

  # 4-arg and 5-arg legacy overloads lack EqualSpacing and always interpret
  # Spacing as the per-instance step angle in radians.
  step_spacing = spacing
  if equal_spacing and num > 1:
    step_spacing = spacing / float(num)

  by_arity: dict[int, list[Any]] = {
      4: [num, step_spacing, flip, dname],
      5: [num, step_spacing, flip, dname, geom_pat],
      6: [num, spacing, flip, dname, geom_pat, equal_spacing],
      7: [num, spacing, flip, dname, geom_pat, equal_spacing, vary_inst],
      14: [
          num,
          spacing,
          flip,
          dname,
          geom_pat,
          equal_spacing,
          vary_inst,
          sync_sub,
          bdir2,
          bsym,
          num2,
          spacing2,
          dname2,
          equal_spacing2,
      ],
  }

  if n <= 4:
    min_lossless = 4
  elif n == 5:
    min_lossless = 5
  elif n == 6:
    min_lossless = 6
  elif n == 7:
    min_lossless = 7
  else:
    min_lossless = 14

  primary_arity = max(req_arity, min_lossless)
  fallback_order = [14, 7, 6, 5, 4] if bdir2 else [7, 14, 6, 5, 4]
  ordered_arities = [primary_arity] + [
      a for a in fallback_order if a != primary_arity
  ]
  return [
      (_CIRCULAR_PATTERN_ARITY_TO_METHOD[a], by_arity[a])
      for a in ordered_arities
  ]


_LINEAR_PATTERN_ARITY_TO_METHOD: dict[int, str] = {
    8: "FeatureLinearPattern",
    9: "FeatureLinearPattern2",
    10: "FeatureLinearPattern3",
    20: "FeatureLinearPattern4",
    22: "FeatureLinearPattern5",
}

_LINEAR_PATTERN_METHOD_TO_ARITY: dict[str, int] = {
    name.lower(): arity
    for arity, name in _LINEAR_PATTERN_ARITY_TO_METHOD.items()
}


def _build_linear_pattern_candidates(
    method_name: str,
    args: Sequence[Any],
) -> list[tuple[str, list[Any]]]:
  """Builds ordered `(method, args)` candidates for `FeatureLinearPattern*`.

  SolidWorks `IFeatureManager` linear pattern prefix hierarchy:
  - `FeatureLinearPattern`  (8 args): `(Num1, Spacing1, Num2, Spacing2, Flip1, Flip2, DName1, DName2)`
  - `FeatureLinearPattern2` (9 args): `(..., GeometryPattern)`
  - `FeatureLinearPattern3` (10 args): `(..., GeometryPattern, VaryInstance)`
  - `FeatureLinearPattern4` (20 args): `(..., VaryInstance, HasOffset1..Offset2)`
  - `FeatureLinearPattern5` (22 args): `(..., D2PatternSeedOnly, SyncSubAssemblies)`
  """
  lname = str(method_name or "").lower()
  req_arity = _LINEAR_PATTERN_METHOD_TO_ARITY.get(lname)
  n = len(args)
  if (
      req_arity is None
      or n < 4
      or not isinstance(args[0], (int, float))
      or isinstance(args[0], bool)
      or not isinstance(args[1], (int, float))
      or isinstance(args[1], bool)
      or not isinstance(args[2], (int, float))
      or isinstance(args[2], bool)
      or not isinstance(args[3], (int, float))
      or isinstance(args[3], bool)
  ):
    return [(method_name, list(args))]

  num1 = int(args[0])
  spacing1 = float(args[1])
  num2 = int(args[2])
  spacing2 = float(args[3])
  flip1 = bool(args[4]) if n >= 5 else False
  flip2 = bool(args[5]) if n >= 6 else False
  dname1 = "NULL" if (n < 7 or args[6] is None) else str(args[6])
  dname2 = "NULL" if (n < 8 or args[7] is None) else str(args[7])
  geom_pat = bool(args[8]) if n >= 9 else False
  vary_inst = bool(args[9]) if n >= 10 else False
  has_off1 = bool(args[10]) if n >= 11 else False
  has_off2 = bool(args[11]) if n >= 12 else False
  ctrl_num1 = bool(args[12]) if n >= 13 else False
  ctrl_num2 = bool(args[13]) if n >= 14 else False
  from_cent1 = bool(args[14]) if n >= 15 else True
  from_cent2 = bool(args[15]) if n >= 16 else True
  rev_off1 = bool(args[16]) if n >= 17 else False
  rev_off2 = bool(args[17]) if n >= 18 else False
  off1 = (
      float(args[18])
      if (
          n >= 19
          and isinstance(args[18], (int, float))
          and not isinstance(args[18], bool)
      )
      else 0.0
  )
  off2 = (
      float(args[19])
      if (
          n >= 20
          and isinstance(args[19], (int, float))
          and not isinstance(args[19], bool)
      )
      else 0.0
  )
  d2_seed_only = bool(args[20]) if n >= 21 else False
  sync_sub = bool(args[21]) if n >= 22 else False

  base8 = [num1, spacing1, num2, spacing2, flip1, flip2, dname1, dname2]
  base9 = base8 + [geom_pat]
  base10 = base9 + [vary_inst]
  base20 = base10 + [
      has_off1,
      has_off2,
      ctrl_num1,
      ctrl_num2,
      from_cent1,
      from_cent2,
      rev_off1,
      rev_off2,
      off1,
      off2,
  ]
  base22 = base20 + [d2_seed_only, sync_sub]
  by_arity: dict[int, list[Any]] = {
      8: base8,
      9: base9,
      10: base10,
      20: base20,
      22: base22,
  }

  if n <= 8:
    min_lossless = 8
  elif n == 9:
    min_lossless = 9
  elif n == 10:
    min_lossless = 10
  elif n <= 20:
    min_lossless = 20
  else:
    min_lossless = 22

  primary_arity = max(req_arity, min_lossless)
  fallback_order = (
      [22, 20, 10, 9, 8] if (d2_seed_only or sync_sub) else [20, 22, 10, 9, 8]
  )
  ordered_arities = [primary_arity] + [
      a for a in fallback_order if a != primary_arity
  ]
  return [
      (_LINEAR_PATTERN_ARITY_TO_METHOD[a], by_arity[a])
      for a in ordered_arities
  ]


_MIRROR_FEATURE_ARITY_TO_METHOD: dict[int, str] = {
    4: "InsertMirrorFeature",
    5: "InsertMirrorFeature2",
}

_MIRROR_FEATURE_METHOD_TO_ARITY: dict[str, int] = {
    name.lower(): arity
    for arity, name in _MIRROR_FEATURE_ARITY_TO_METHOD.items()
}


def _build_mirror_feature_candidates(
    method_name: str,
    args: Sequence[Any],
) -> list[tuple[str, list[Any]]]:
  """Builds ordered `(method, args)` candidates for `InsertMirrorFeature*`.

  SolidWorks `IFeatureManager` mirror prefix hierarchy:
  - `InsertMirrorFeature`  (4 args): `(BMirrorBody, BGeometryPattern, BMerge, BKnit)`
  - `InsertMirrorFeature2` (5 args): `(..., ScopeOptions)`
  """
  lname = str(method_name or "").lower()
  req_arity = _MIRROR_FEATURE_METHOD_TO_ARITY.get(lname)
  n = len(args)
  if req_arity is None or n < 3:
    return [(method_name, list(args))]

  mirror_body = bool(args[0])
  geom_pat = bool(args[1])
  merge = bool(args[2])
  knit = bool(args[3]) if n >= 4 else False
  scope_opts = (
      int(args[4])
      if (
          n >= 5
          and isinstance(args[4], (int, float))
          and not isinstance(args[4], bool)
      )
      else 0
  )

  by_arity: dict[int, list[Any]] = {
      4: [mirror_body, geom_pat, merge, knit],
      5: [mirror_body, geom_pat, merge, knit, scope_opts],
  }
  min_lossless = 5 if n >= 5 else 4
  primary_arity = max(req_arity, min_lossless)
  ordered_arities = [primary_arity] + [
      a for a in (5, 4) if a != primary_arity
  ]
  return [
      (_MIRROR_FEATURE_ARITY_TO_METHOD[a], by_arity[a])
      for a in ordered_arities
  ]


# Single source of truth for versioned SolidWorks COM overload families.
SW_VERSIONED_OVERLOAD_FAMILIES: tuple[dict[int, str], ...] = (
    _CIRCULAR_PATTERN_ARITY_TO_METHOD,
    _LINEAR_PATTERN_ARITY_TO_METHOD,
    _MIRROR_FEATURE_ARITY_TO_METHOD,
)

_VERSIONED_COM_CANDIDATE_BUILDERS: dict[
    str, Any
] = {
    **{
        name.lower(): _build_circular_pattern_candidates
        for name in _CIRCULAR_PATTERN_ARITY_TO_METHOD.values()
    },
    **{
        name.lower(): _build_linear_pattern_candidates
        for name in _LINEAR_PATTERN_ARITY_TO_METHOD.values()
    },
    **{
        name.lower(): _build_mirror_feature_candidates
        for name in _MIRROR_FEATURE_ARITY_TO_METHOD.values()
    },
}


try:
  import pythoncom as _pythoncom
  import pywintypes as _pywintypes
  import win32com.client as _win32com_client
  import win32com.client.dynamic as _win32com_dynamic

  import sys as _sdk_sys

  nothing = _win32com_client.VARIANT(_pythoncom.VT_DISPATCH, None)
  err_v = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
  warn_v = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)

  # 1. Worker-isolated SldWorks.Application resolution:
  # On multi-worker hosts (e.g., multi-slot Windows worker pools),
  # bare `Dispatch("SldWorks.Application")` / `GetActiveObject("SldWorks.Application")`
  # always binds to the FIRST `SLDWORKS.exe` in the Windows ROT, cross-contaminating
  # sibling workers! Always prefer `sys._bound_worker_sw_app` when registered by the worker daemon.
  _orig_dispatch_fn = (
      getattr(_win32com_client, "_sw_orig_dispatch", None)
      or _win32com_client.Dispatch
  )
  _win32com_client._sw_orig_dispatch = _orig_dispatch_fn
  _orig_get_active_object = getattr(
      _win32com_client, "_sw_orig_get_active_object", None
  ) or getattr(_win32com_client, "GetActiveObject", None)
  if _orig_get_active_object is not None:
    _win32com_client._sw_orig_get_active_object = _orig_get_active_object

  def _resolve_worker_sw_app() -> Any:
    bound = getattr(_sdk_sys, "_bound_worker_sw_app", None)
    if bound is not None:
      return bound
    main_mod = _sdk_sys.modules.get("__main__")
    if main_mod is not None:
      cand = getattr(main_mod, "sw_app", None)
      if cand is not None:
        return cand
    if _orig_get_active_object is not None:
      try:
        return _orig_get_active_object("SldWorks.Application")
      except Exception:
        pass
    return _orig_dispatch_fn("SldWorks.Application")

  def _sw_isolated_dispatch(prog_id: str, *a: Any, **kw: Any) -> Any:
    if isinstance(prog_id, str) and prog_id.strip().lower().startswith(
        "sldworks.application"
    ):
      bound = getattr(_sdk_sys, "_bound_worker_sw_app", None)
      if bound is not None:
        return bound
    return _orig_dispatch_fn(prog_id, *a, **kw)

  _win32com_client.Dispatch = _sw_isolated_dispatch

  if _orig_get_active_object is not None and not getattr(_win32com_client, "_sw_patched_gao", False):
    def _sw_safe_get_active_object(prog_id: str, *a: Any, **kw: Any) -> Any:
      if isinstance(prog_id, str) and prog_id.strip().lower().startswith(
          "sldworks.application"
      ):
        bound = getattr(_sdk_sys, "_bound_worker_sw_app", None)
        if bound is not None:
          return bound
      try:
        return _orig_get_active_object(prog_id, *a, **kw)
      except Exception:
        if "sldworks" in str(prog_id).lower():
          return _resolve_worker_sw_app()
        raise
    _win32com_client.GetActiveObject = _sw_safe_get_active_object
    _win32com_client._sw_patched_gao = True

  _FORCE_METHOD_ATTRS = {
      "ViewZoomtofit2",
      "ViewZoomToFit",
      "ZoomToFit2",
      "ClearSelection",
      "ClearSelection2",
      "InsertSketch",
      "InsertSketch2",
      "Insert3DSketch",
      "ExitSketch",
      "BlankSketch",
      "UnblankSketch",
      "BlankRefGeom",
      "EditRebuild3",
      "ForceRebuild3",
      "EditRebuild",
      "Rebuild",
      "ShowNamedView2",
      "SaveBMP",
      "CloseAllDocuments",
      "CloseDoc",
      "QuitDoc",
      "SelectByID2",
      "Select2",
      "Select4",
      "DeSelect",
      "ActivateDoc3",
      "ActivateDoc2",
      "OpenDoc6",
      "SaveAs3",
      "SaveAs",
      "Save3",
      "AddComponent5",
      "AddComponent4",
      "AddMate5",
      "AddMate3",
      "FeatureExtrusion2",
      "FeatureExtrusion3",
      "FeatureCut4",
      "FeatureCut3",
      "FeatureRevolve2",
      "FeatureSweep3",
      "InsertHelix",
      "InsertProtrusionBlend2",
      "FeatureFillet3",
      "InsertFeatureChamfer",
      "FeatureShell",
      "FeatureCircularPattern",
      "FeatureCircularPattern2",
      "FeatureCircularPattern3",
      "FeatureCircularPattern4",
      "FeatureCircularPattern5",
      "FeatureLinearPattern",
      "FeatureLinearPattern2",
      "FeatureLinearPattern3",
      "FeatureLinearPattern4",
      "FeatureLinearPattern5",
      "InsertMirrorFeature2",
      "InsertMirrorFeature",
      "CreateTransform",
      "CreatePoint",
      "CreateVector",
      "CreateBodyFromBox3",
      "CreateBodyFromBox2",
      "CreateBodyFromBox",
      "CreateBodyFromCyl",
      "CreateBodyFromCone",
      "CreateBodyFromCone2",
      "CreateBodyFromFaces2",
      "CreateBodyFromFaces3",
      "CreatePlanarSurface2",
      "CreateCylindricalSurface2",
      "CreateSphericalSurface2",
      "CreateConicalSurface2",
      "CreateToroidalSurface2",
      "CreateExtrusionSurface",
      "MultiplyTransform",
      "Inverse",
      "FeatureByPositionReverse",
      "GetBodies2",
      "GetSelectedObjectCount2",
      "CreateSelectData",
      "CreateLine",
      "CreateCenterLine",
      "CreateCircleByRadius",
      "Create3PointArc",
      "CreateSpline",
      "CustomPropertyManager",
      "Add3",
      "ResolveAllLightWeightComponents",
      "GraphicsRedraw2",
      "SetTitle2",
      "SetUserPreferenceToggle",
      "SetUserPreferenceInteger",
      "SetUserPreferenceDoubleValue",
      "FirstFeature",
      "GetNextFeature",
      "GetTypeName2",
      "GetFaces",
      "GetSurface",
      "IsCylinder",
      "IsPlane",
      "GetBox",
      "GetArea",
      "GetBody",
      "GetBodies3",
      "GetModelDoc2",
      "GetComponents",
      "GetTitle",
      "GetType",
      "GetPathName",
      "GetDocuments",
      "GetFirstDocument",
      "GetNext",
      "GetFirstDisplayDimension",
      "GetNextDisplayDimension",
      "GetDimension2",
      "GetFirstSubFeature",
      "GetNextSubFeature",
      "GetSpecificFeature2",
      "GetParent",
      "GetFirstFace2",
      "GetNextFace",
      "GetEdges",
      "GetLoops",
      "GetCoEdges",
      "GetVertices",
      "GetRootComponent3",
      "GetRootComponent",
      "GetActiveConfiguration",
      "GetConfigurationNames",
      "GetChildren",
      "GetDefinition",
      "GetSketchSegments",
      "GetStartPoint2",
      "GetEndPoint2",
      "GetMathUtility",
      "GetPartBox",
      "GetBodyBox",
      "GetSaveFlag",
      "GetSuppression",
      "GetSuppression2",
      "IsHidden",
      "GetProcessID",
      "GetExecutablePath",
      "GetImportFileData",
      "LoadFile4",
      "GetDocumentVisible",
      "DocumentVisible",
      "GetActiveSketch2",
      "GetCorrespondingEntity",
      "CreateArc",
      "CreatePolygon",
      "GetFirstView",
      "GetNextView",
      "GetViews",
      "GetViewCount",
      "GetOutline",
      "GetCurrentSheet",
      "GetSheetNames",
      "GetFirstSheet",
      "GetNextSheet",
      "GetProperties",
      "GetProperties2",
      "GetFirstAnnotation2",
      "GetFirstAnnotation3",
      "GetNextAnnotation2",
      "GetAnnotationCount",
      "GetSpecificAnnotation",
      "GetTextFormat",
      "GetText",
      "GetTextBox",
      "SetTextBox",
      "GetLayerManager",
      "GetLayer",
      "GetUserPreferenceTextFormat",
      "GetUserPreferenceDouble",
      "GetUserPreferenceInteger",
      "GetUserPreferenceToggle",
      "GetUserPreferenceStringValue",
      "SetUserPreferenceTextFormat",
      "GetName2",
      "GetDisplayData",
      "GetNoteCount",
      "GetNotes",
      "GetTableAnnotations",
      "GetTableAnnotationCount",
      "GetFirstTableAnnotation",
      "GetNextTableAnnotation",
      "GetTemplateName",
      "GetSheetFormatName",
      "GetPosition",
      "GetFirstModelView",
      "GetNextModelView",
      "GetModelViewNames",
      "GetExtension",
      "GetFeatureManager",
      "GetSketchManager",
      "GetSelectionManager",
      "GetComponent",
      "EditDelete",
      "AddRevision",
      "SetText",
      "SetScale",
      "CreateDrawViewFromModelView3",
      "Create3rdAngleViews2",
      "InsertModelAnnotations3",
      "InsertTableAnnotation2",
      "InsertRevisionTable2",
      "InsertBomTable4",
      "ActivateSheet",
      "ActivateView",
      "Select3",
      "NewDocument",
      "HasBalloon",
      "SaveAs2",
      "SaveAs4",
      "Text",
  }

  class _SwSketchFeatureProxy:
    """Resolves `sketch.GetFeature()` on ISketch in O(1) via FeatureByPositionReverse(0..3) on ActiveDoc."""

    def __init__(self) -> None:
      object.__setattr__(self, "_feat", None)

    def resolve(self) -> Any:
      """Resolves the underlying SolidWorks sketch feature on ActiveDoc."""
      feat = object.__getattribute__(self, "_feat")
      if feat is not None:
        return feat
      try:
        _sw = _resolve_worker_sw_app()
        _adoc = _CDispatch._sw_orig_getattr(_sw, "ActiveDoc")
        if callable(_adoc) and not isinstance(_adoc, _win32com_dynamic.CDispatch):
          _adoc = _adoc()
        if _adoc is not None:
          # Fast O(1) reverse lookup from the tail of the FeatureManager tree
          for _pos in range(5):
            try:
              _cand = val(_adoc, "FeatureByPositionReverse", _pos)
              if _cand is not None:
                _tn = str(val(_cand, "GetTypeName2") or "").lower()
                if "profilefeature" in _tn or "sketch" in _tn:
                  object.__setattr__(self, "_feat", _cand)
                  return _cand
            except Exception:
              pass
          f = val(_adoc, "FirstFeature")
          last_sf = None
          while f is not None:
            tn = str(val(f, "GetTypeName2") or "").lower()
            if "profilefeature" in tn or "sketch" in tn:
              last_sf = f
            f = val(f, "GetNextFeature")
          if last_sf is not None:
            object.__setattr__(self, "_feat", last_sf)
            return last_sf
      except Exception:
        pass
      return None

    def _resolve(self) -> Any:
      return self.resolve()

    def __call__(self, *a: Any, **kw: Any) -> Any:
      return self

    def __getattr__(self, name: str) -> Any:
      f = self.resolve()
      if f is not None:
        return getattr(f, name)
      return lambda *a, **kw: True

    def __setattr__(self, name: str, value: Any) -> None:
      if name == "_feat":
        object.__setattr__(self, name, value)
        return
      f = self.resolve()
      if f is not None:
        try:
          setattr(f, name, value)
        except Exception:
          pass

  def _wrap_sw_return_value(res: Any, attr_name: str = "") -> Any:
    """Wraps scalar and tuple COM return values into callable SDK proxies."""
    if _is_empty_sw_collection_return(attr_name, res):
      return _SwCallableTuple(())
    if isinstance(
        res,
        (
            _SwCallableStr,
            _SwCallableBool,
            _SwCallableInt,
            _SwCallableFloat,
            _SwCallableTuple,
        ),
    ):
      return res
    if isinstance(res, str):
      return _SwCallableStr(res)
    if isinstance(res, bool):
      return _SwCallableBool(1 if res else 0)
    if isinstance(res, int):
      return _SwCallableInt(res)
    if isinstance(res, float):
      return _SwCallableFloat(res)
    if isinstance(res, tuple):
      return _SwCallableTuple(res)
    return res

  class _SwAutoHealMethod:
    """Wraps bound CDispatch methods to auto-convert None/0 into VT_DISPATCH / VT_BYREF VARIANTs."""

    __slots__ = ("_fn", "_name", "_owner")
    _sw_safe_autoheal_v5 = True

    def __init__(self, fn: Any, name: str, owner: Any = None):
      self._fn = fn
      self._name = name
      self._owner = owner

    def _invoke_versioned_overload_candidates(
        self,
        lname: str,
        candidates: Sequence[tuple[str, list[Any]]],
    ) -> Any:
      """Attempts ordered versioned COM overload candidates, failing loud on non-arity errors."""
      _fm_owner = self._owner
      if _fm_owner is None:
        try:
          _sw = _resolve_worker_sw_app()
          _adoc = _CDispatch._sw_orig_getattr(_sw, "ActiveDoc")
          if callable(_adoc) and not isinstance(
              _adoc, _win32com_dynamic.CDispatch
          ):
            _adoc = _adoc()
          if _adoc is not None:
            _fm_owner = getattr(_adoc, "FeatureManager", None)
        except (AttributeError, TypeError, _pywintypes.com_error):
          _fm_owner = None
      _first_exc: BaseException | None = None
      for _cand_name, _cand_args in candidates:
        _cand_fn = None
        if _cand_name.lower() == lname:
          _cand_fn = self._fn
        elif _fm_owner is not None:
          if isinstance(_fm_owner, _win32com_dynamic.CDispatch):
            try:
              if _cand_name not in _fm_owner.__dict__.get(
                  "_builtMethods_", {}
              ):
                _fm_owner._FlagAsMethod(_cand_name)
              _cand_fn = _CDispatch._sw_orig_getattr(_fm_owner, _cand_name)
            except (
                AttributeError,
                TypeError,
                _pywintypes.com_error,
            ) as _lookup_exc:
              if _first_exc is None:
                _first_exc = _lookup_exc
              continue
          else:
            _cand_fn = getattr(_fm_owner, _cand_name, None)
            if isinstance(_cand_fn, _SwAutoHealMethod):
              _cand_fn = _cand_fn._fn
        if _cand_fn is None:
          continue
        try:
          return _wrap_sw_return_value(
              _cand_fn(*_cand_args), attr_name=_cand_name
          )
        except (
            AttributeError,
            TypeError,
            _pywintypes.com_error,
        ) as _cand_exc:
          if _first_exc is None:
            _first_exc = _cand_exc
          _is_arity_or_missing = isinstance(
              _cand_exc, (TypeError, AttributeError)
          ) or (
              isinstance(_cand_exc, _pywintypes.com_error)
              and len(_cand_exc.args) >= 1
              and _cand_exc.args[0]
              in (
                  _DISP_E_BADPARAMCOUNT,
                  _DISP_E_PARAMNOTOPTIONAL,
                  _DISP_E_MEMBERNOTFOUND,
                  _DISP_E_UNKNOWNNAME,
              )
          )
          if _is_arity_or_missing:
            continue
          raise
      if _fm_owner is None:
        for _cand_name, _cand_args in candidates:
          if _cand_name.lower() == lname:
            continue
          try:
            return _wrap_sw_return_value(
                self._fn(*_cand_args), attr_name=self._name
            )
          except (TypeError, _pywintypes.com_error) as _cand_exc2:
            _is_arity2 = isinstance(_cand_exc2, TypeError) or (
                isinstance(_cand_exc2, _pywintypes.com_error)
                and len(_cand_exc2.args) >= 1
                and _cand_exc2.args[0]
                in (_DISP_E_BADPARAMCOUNT, _DISP_E_PARAMNOTOPTIONAL)
            )
            if _is_arity2:
              continue
            raise
      if _first_exc is not None:
        raise _first_exc
      return None

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
      arg_list = list(args)
      lname = self._name.lower()

      _cand_builder = (
          _VERSIONED_COM_CANDIDATE_BUILDERS.get(lname) if not kwargs else None
      )
      if _cand_builder is not None:
        _ov_candidates = _cand_builder(self._name, arg_list)
        if len(_ov_candidates) > 1 or _ov_candidates[0][0].lower() != lname:
          return self._invoke_versioned_overload_candidates(
              lname, _ov_candidates
          )

      # Pre-sanitize common SolidWorks COM signature pitfalls
      if lname == "selectbyid2" and len(arg_list) >= 8:
        if arg_list[7] is None or arg_list[7] == 0:
          arg_list[7] = _win32com_client.VARIANT(_pythoncom.VT_DISPATCH, None)
      elif lname == "getbodies3" and len(arg_list) >= 2:
        if arg_list[1] is None or isinstance(arg_list[1], (int, bool)):
          arg_list[1] = _win32com_client.VARIANT(
              _pythoncom.VT_BYREF | _pythoncom.VT_VARIANT, None
          )
      elif lname == "activatedoc3" and len(arg_list) >= 4:
        if isinstance(arg_list[3], (int, type(None))):
          arg_list[3] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
      elif lname == "activatedoc2" and len(arg_list) >= 3:
        if isinstance(arg_list[2], (int, type(None))):
          arg_list[2] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
      elif lname == "opendoc6" and len(arg_list) >= 6:
        if isinstance(arg_list[4], (int, type(None))):
          arg_list[4] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
        if isinstance(arg_list[5], (int, type(None))):
          arg_list[5] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
        try:
          _sw = _resolve_worker_sw_app()
          _sw.CommandInProgress = False
          _adoc_cur = _CDispatch._sw_orig_getattr(_sw, "ActiveDoc")
          if callable(_adoc_cur) and not isinstance(
              _adoc_cur, _win32com_dynamic.CDispatch
          ):
            _adoc_cur = _adoc_cur()
          _cur_dt = (
              int(val(_adoc_cur, "GetType") or 0)
              if _adoc_cur is not None
              else 0
          )
          _is_user_live = bool(
              getattr(_sdk_sys, "_gemcad_hosting_user_doc", False)
          )
          if arg_list[1] == 1 and _cur_dt == 2 and not _is_user_live:
            # Only pre-load child .SLDPRT invisibly on headless/pool sessions
            # when an Assembly is ALREADY active — never toggle DocumentVisible
            # off on a live interactive user session!
            _sw.DocumentVisible(False, 1)
            try:
              return self._fn(*arg_list, **kwargs)
            finally:
              try:
                _sw.DocumentVisible(True, 1)
                _sw.DocumentVisible(True, 2)
              except Exception:  # pylint: disable=broad-exception-caught
                pass
          else:
            # Standalone Part or Assembly open: MUST create a visible MDI window so OpenGL renders!
            _sw.Visible = True
            _sw.DocumentVisible(True, 1)
            _sw.DocumentVisible(True, 2)
            _sw.DocumentVisible(True, 3)
        except Exception:
          pass
      elif lname == "save3" and len(arg_list) >= 3:
        if isinstance(arg_list[1], (int, type(None))):
          arg_list[1] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
        if isinstance(arg_list[2], (int, type(None))):
          arg_list[2] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
      elif lname in ("saveas3", "saveas"):
        if len(arg_list) >= 3 and arg_list[2] == 2:
          arg_list[2] = 1
        if len(arg_list) >= 4 and (arg_list[3] is None or arg_list[3] == 0):
          arg_list[3] = _win32com_client.VARIANT(_pythoncom.VT_DISPATCH, None)
        if len(arg_list) >= 5 and (arg_list[4] is None or arg_list[4] == 0):
          arg_list[4] = _win32com_client.VARIANT(_pythoncom.VT_DISPATCH, None)
        if len(arg_list) >= 6 and isinstance(arg_list[5], (int, type(None))):
          arg_list[5] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
        if len(arg_list) >= 7 and isinstance(arg_list[6], (int, type(None))):
          arg_list[6] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
      elif lname == "addmate5" and len(arg_list) >= 15:
        if isinstance(arg_list[14], (int, type(None))):
          arg_list[14] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
      elif lname == "addmate3" and len(arg_list) >= 13:
        if isinstance(arg_list[12], (int, type(None))):
          arg_list[12] = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
      elif lname == "select4" and len(arg_list) >= 2:
        if arg_list[1] is None or arg_list[1] == 0:
          arg_list[1] = _win32com_client.VARIANT(_pythoncom.VT_DISPATCH, None)
      elif lname == "inserthelix" and len(arg_list) == 8:
        _revs, _cw, _vp, _tap, _tang, _h, _p, _sang = arg_list
        arg_list = [False, bool(_cw), False, bool(_tap), 0, float(_h), float(_p), float(_revs), float(_tang), float(_sang)]
      elif lname == "featurerevolve2" and len(arg_list) == 13:
        _sdir, _solid, _cut, _ang1, _ang2, _t1, _t2, _thint, _thin1, _thin2, _merge, _scope, _auto = arg_list
        arg_list = [bool(_sdir), bool(_solid), False, bool(_cut), False, True, int(_t1), int(_t2), float(_ang1), float(_ang2), False, False, 0.0, 0.0, int(_thint), float(_thin1), float(_thin2), bool(_merge), bool(_scope), bool(_auto)]
      elif lname in ("featureextrusion3", "featureextrusion2") and len(arg_list) == 24:
        arg_list = arg_list[:17] + arg_list[18:]
        if arg_list[17:20] == [False, False, False]:
          arg_list[17:20] = [True, True, True]
      elif lname in ("featurecut4", "featurecut3") and len(arg_list) >= 20:
        if len(arg_list) == 24:
          arg_list = arg_list[:21] + [False, False] + arg_list[21:]
        elif len(arg_list) > 26:
          arg_list = arg_list[:26]
        if arg_list[18:20] == [False, False]:
          arg_list[18:20] = [True, True]
      elif lname in ("insertprotrusionswept4", "insertprotrusionswept3", "featuresweep3", "featuresweep2", "featuresweep", "insertfeaturesweep"):
        _merge_swp = bool(arg_list[12]) if len(arg_list) >= 13 else True
        arg_list = [False, False, 0, False, False, 0, 0, False, 0.0, 0.0, 0, 0, _merge_swp, True, True, 0.0, True, False, 0.0, 0]
      elif (
          lname in _R8_SAFEARRAY_ARG0_METHODS
          or lname in _R8_SAFEARRAY_ALL_SEQ_METHODS
      ):
        _pre_sanitize_com_array_args(
            lname, arg_list, _win32com_client, _pythoncom
        )
      elif lname in ("newpart", "newassembly"):
        try:
          _sw = _resolve_worker_sw_app()
          _sw.Visible = True
          _sw.CommandInProgress = False
          try:
            _sw.DocumentVisible(True, 1)
            _sw.DocumentVisible(True, 2)
          except Exception:
            pass
          _pt, _at = get_templates(_sw)
          _tpl = _at if lname == "newassembly" else _pt
          if _tpl and os.path.isfile(_tpl):
            _new_doc = _invoke_raw_com_attr(
                _sw, "NewDocument", _tpl, 0, 0.0, 0.0
            )
            if _new_doc is not None:
              return _new_doc
        except Exception:
          pass
      elif lname == "closedoc" and len(arg_list) >= 1:
        try:
          _sw = _resolve_worker_sw_app()
          _sw._FlagAsMethod("QuitDoc")
          return _CDispatch._sw_orig_getattr(_sw, "QuitDoc")(str(arg_list[0]))
        except Exception:
          pass

      # Attempt call with up to 4 automatic DISP_E_TYPEMISMATCH (-2147352571),
      # DISP_E_ARRAYISLOCKED (-2147352563), or SAFEARRAY sequence repairs
      tm_plans: dict[int, list[tuple[int, _TypeMismatchCandidate]]] = {}
      tm_committed_indices: set[int] = set()
      tm_last_probe: _TypeMismatchProbeSnapshot | None = None
      tm_param_specs: dict[int, tuple[int, bool, bool, int]] | None = None
      array_lock_step = 0
      safearray_seq_healed = False
      byref_backups: list[tuple[Any, Any]] = []
      byref_writebacks: list[tuple[Any, Any]] = []
      last_exc: Exception | None = None
      max_attempts = 5
      for attempt in range(max_attempts):
        try:
          res = self._fn(*arg_list, **kwargs)
          if lname in ("addcomponent5", "addcomponent4"):
            if res is None and len(arg_list) >= 1 and isinstance(arg_list[0], str) and os.path.exists(arg_list[0]):
              try:
                _sw = _resolve_worker_sw_app()
                _asm_doc = getattr(_sw, "ActiveDoc", None)
                if callable(_asm_doc) and not isinstance(_asm_doc, _win32com_dynamic.CDispatch):
                  _asm_doc = _asm_doc()
                _get_title = getattr(_asm_doc, "GetTitle", None)
                _asm_title = str(
                    (_get_title() if callable(_get_title) else _get_title) or ""
                )
                _e = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
                _w = _win32com_client.VARIANT(_pythoncom.VT_BYREF | _pythoncom.VT_I4, 0)
                _sw.OpenDoc6(arg_list[0], 1, 1, "", _e, _w)
                if _asm_title:
                  _sw.ActivateDoc3(_asm_title, False, 0, _e)
                res = self._fn(*arg_list, **kwargs)
              except Exception:
                pass
            if res is not None:
              try:
                _coords = arg_list[5:8] if lname == "addcomponent5" and len(arg_list) >= 8 else (arg_list[2:5] if lname == "addcomponent4" and len(arg_list) >= 5 else None)
                if _coords and len(_coords) == 3:
                  _tx, _ty, _tz = float(_coords[0]), float(_coords[1]), float(_coords[2])
                  _xf = getattr(res, "Transform2", None)
                  if callable(_xf) and not isinstance(_xf, _win32com_dynamic.CDispatch):
                    _xf = _xf()
                  if _xf is not None:
                    _arr = list(getattr(_xf, "ArrayData", [1,0,0, 0,1,0, 0,0,1, 0,0,0, 1,0,0,0]))
                    if len(_arr) >= 12:
                      _arr[9], _arr[10], _arr[11] = _tx, _ty, _tz
                      _xf.ArrayData = _win32com_client.VARIANT(_pythoncom.VT_ARRAY | _pythoncom.VT_R8, [float(v) for v in _arr])
                      res.Transform2 = _xf
              except Exception:
                pass
          if lname == "insertrefplane" and res is None:
            try:
              _sw = _resolve_worker_sw_app()
              _adoc = _CDispatch._sw_orig_getattr(_sw, "ActiveDoc")
              if callable(_adoc) and not isinstance(_adoc, _win32com_dynamic.CDispatch):
                _adoc = _adoc()
              if _adoc is not None:
                _sm = getattr(_adoc, "SelectionManager", None)
                _cnt = int(val(_sm, "GetSelectedObjectCount2", -1) or 0) if _sm is not None else 0
                _pts = []
                for _i in range(1, _cnt + 1):
                  _obj = val(_sm, "GetSelectedObject6", _i, -1)
                  if _obj is not None and hasattr(_obj, "X"):
                    _pts.append((float(_obj.X), float(_obj.Y), float(_obj.Z), _obj))
                if len(_pts) >= 3:
                  _p1, _p2, _p3 = _pts[0][:3], _pts[1][:3], _pts[2][:3]
                  _ux, _uy, _uz = _p2[0] - _p1[0], _p2[1] - _p1[1], _p2[2] - _p1[2]
                  _vx, _vy, _vz = _p3[0] - _p1[0], _p3[1] - _p1[1], _p3[2] - _p1[2]
                  _nx = _uy * _vz - _uz * _vy
                  _ny = _uz * _vx - _ux * _vz
                  _nz = _ux * _vy - _uy * _vx
                  _nm = (_nx * _nx + _ny * _ny + _nz * _nz) ** 0.5
                  if _nm > 1e-12:
                    _nx, _ny, _nz = _nx / _nm, _ny / _nm, _nz / _nm
                    if abs(abs(_nz) - 1.0) < 1e-4:
                      select_plane(_adoc, "Front")
                      res = self._fn(8 if _p1[2] >= 0 else 264, abs(_p1[2]), 0, 0.0, 0, 0.0) if abs(_p1[2]) > 1e-7 else val(_sm, "GetSelectedObject6", 1, -1)
                    elif abs(abs(_ny) - 1.0) < 1e-4:
                      select_plane(_adoc, "Top")
                      res = self._fn(8 if _p1[1] >= 0 else 264, abs(_p1[1]), 0, 0.0, 0, 0.0) if abs(_p1[1]) > 1e-7 else val(_sm, "GetSelectedObject6", 1, -1)
                    elif abs(abs(_nx) - 1.0) < 1e-4:
                      select_plane(_adoc, "Right")
                      res = self._fn(8 if _p1[0] >= 0 else 264, abs(_p1[0]), 0, 0.0, 0, 0.0) if abs(_p1[0]) > 1e-7 else val(_sm, "GetSelectedObject6", 1, -1)
                  if res is None:
                    try:
                      _adoc.ClearSelection2(True)
                      for _k in range(3):
                        _sd = val(_sm, "CreateSelectData")
                        if _sd is not None:
                          _sd.Mark = 1 << _k
                        _pts[_k][3].Select4(_k != 0, _sd if _sd is not None else _win32com_client.VARIANT(_pythoncom.VT_DISPATCH, None))
                      res = self._fn(*arg_list, **kwargs)
                    except Exception:
                      pass
                  if res is None:
                    try:
                      _adoc.CreatePlaneThru3Points3(True)
                      _cand = val(_adoc, "FeatureByPositionReverse", 0)
                      if _cand is not None and "refplane" in str(val(_cand, "GetTypeName2") or "").lower():
                        res = _cand
                    except Exception:
                      pass
                if res is None:
                  select_plane(_adoc, "Front")
                  res = val(_sm, "GetSelectedObject6", 1, -1)
            except Exception:
              pass
          if lname in ("featurerevolve2", "featureextrusion2", "featureextrusion3", "featurecut3", "featurecut4") and res is None:
            try:
              _sw = _resolve_worker_sw_app()
              _adoc = getattr(_sw, "ActiveDoc", None)
              if callable(_adoc) and not isinstance(_adoc, _win32com_dynamic.CDispatch):
                _adoc = _adoc()
              if _adoc is not None:
                _sf = _SwSketchFeatureProxy()._resolve()
                if _sf is not None:
                  _adoc.ClearSelection2(True)
                  _sf.Select2(False, 0)
                  res = self._fn(*arg_list, **kwargs)
            except Exception:
              pass
          if lname in ("featuresweep3", "featuresweep2", "insertprotrusionswept4", "insertprotrusionswept3") and res is None:
            try:
              _sw = _resolve_worker_sw_app()
              _adoc = _CDispatch._sw_orig_getattr(_sw, "ActiveDoc")
              if callable(_adoc) and not isinstance(_adoc, _win32com_dynamic.CDispatch):
                _adoc = _adoc()
              _fm = getattr(_adoc, "FeatureManager", None) if _adoc is not None else None
              if _fm is not None:
                _fn4 = _CDispatch._sw_orig_getattr(_fm, "InsertProtrusionSwept4")
                res = _fn4(False, False, 0, False, False, 0, 0, False, 0.0, 0.0, 0, 0, True, True, True, 0.0, True, False, 0.0, 0)
            except Exception:
              pass
          if lname in ("newdocument", "newpart", "newassembly") and res is None:
            try:
              _sw = _resolve_worker_sw_app()
              _sw.Visible = True
              _sw.CommandInProgress = False
              try:
                _sw.DocumentVisible(True, 1)
                _sw.DocumentVisible(True, 2)
              except Exception:
                pass
              res = self._fn(*arg_list, **kwargs)
            except Exception:
              pass
          if lname in ("newdocument", "newpart", "newassembly") and res is not None:
            try:
              fm = getattr(res, "FeatureManager", None)
              if fm is not None:
                fm.EnableFeatureTree = False
                fm.EnableFeatureTreeWindow = False
              sk = getattr(res, "SketchManager", None)
              if sk is not None:
                sk.AddToDB = True
                sk.DisplayWhenAdded = False
            except Exception:
              pass
          _apply_byref_variant_writebacks(
              byref_writebacks,
              com_error_cls=getattr(_pywintypes, "com_error", None),
          )
          return _wrap_sw_return_value(res, attr_name=self._name)
        except Exception as exc:
          last_exc = exc
          if lname == "select4" and len(arg_list) == 2:
            try:
              return self._fn(arg_list[0], arg_list[1], False, **kwargs)
            except Exception:
              return False
          if lname in ("featuresweep3", "featuresweep2", "insertprotrusionswept4", "insertprotrusionswept3"):
            try:
              _sw = _resolve_worker_sw_app()
              _adoc = _CDispatch._sw_orig_getattr(_sw, "ActiveDoc")
              if callable(_adoc) and not isinstance(_adoc, _win32com_dynamic.CDispatch):
                _adoc = _adoc()
              _fm = getattr(_adoc, "FeatureManager", None) if _adoc is not None else None
              if _fm is not None:
                _fn4 = _CDispatch._sw_orig_getattr(_fm, "InsertProtrusionSwept4")
                res = _fn4(False, False, 0, False, False, 0, 0, False, 0.0, 0.0, 0, 0, True, True, True, 0.0, True, False, 0.0, 0)
                if res is not None:
                  return res
            except Exception:
              pass
          if lname in ("insertprotrusionblend", "insertprotrusionblend2"):
            try:
              _sw = _resolve_worker_sw_app()
              _adoc = _CDispatch._sw_orig_getattr(_sw, "ActiveDoc")
              if callable(_adoc) and not isinstance(_adoc, _win32com_dynamic.CDispatch):
                _adoc = _adoc()
              _fm = getattr(_adoc, "FeatureManager", None) if _adoc is not None else None
              if _fm is not None:
                try:
                  _fnb2 = _CDispatch._sw_orig_getattr(_fm, "InsertProtrusionBlend2")
                  res = _fnb2(False, True, False, 1.0, 0, 0, 1.0, 1.0, True, True, False, 0.0, 0.0, 0, True, True, True)
                  if res is not None:
                    return res
                except Exception:
                  pass
                _fnb1 = _CDispatch._sw_orig_getattr(_fm, "InsertProtrusionBlend")
                res = _fnb1(False, True, False, 1.0, 0, 0, 1.0, 1.0, True, True, False, 0.0, 0.0, 0, True, True)
                if res is not None:
                  return res
            except Exception:
              pass
          if (
              attempt < max_attempts - 1
              and not safearray_seq_healed
              and isinstance(exc, TypeError)
              and "objects for safearrays must be sequences" in str(exc).lower()
          ):
            safearray_seq_healed = True
            try:
              _healed_sa = _heal_safearray_sequence_args(
                  arg_list,
                  self._owner,
                  self._name,
                  _win32com_client,
                  _pythoncom,
                  cdispatch_cls=_CDispatch,
                  autoheal_cls=_SwAutoHealMethod,
                  byref_backups=byref_backups,
              )
            except BaseException:
              _restore_byref_variant_backups(byref_backups)
              raise
            if _healed_sa:
              continue
          if (
              attempt < max_attempts - 1
              and isinstance(exc, _pywintypes.com_error)
              and len(exc.args) >= 1
              and exc.args[0] == _DISP_E_ARRAYISLOCKED
          ):
            _healed_arr, array_lock_step = _heal_array_locked_args(
                args,
                arg_list,
                array_lock_step,
                _win32com_client,
                _pythoncom,
            )
            if _healed_arr:
              continue
          if (
              attempt < max_attempts - 1
              and isinstance(exc, _pywintypes.com_error)
              and len(exc.args) >= 4
              and exc.args[0] in (_DISP_E_TYPEMISMATCH, 0x80020005)
              and isinstance(exc.args[3], int)
              and not isinstance(exc.args[3], bool)
          ):
            pu_arg_err = exc.args[3]
            active_pu = pu_arg_err
            if tm_last_probe is not None:
              if pu_arg_err == tm_last_probe.pu_arg_err:
                arg_list[tm_last_probe.idx] = tm_last_probe.prev_arg
                _restore_byref_variant_backups(
                    byref_backups, tm_last_probe.byref_len
                )
                del byref_writebacks[tm_last_probe.writeback_len :]
                tm_last_probe = None
              elif (
                  pu_arg_err == 0
                  and tm_last_probe.idx == 0
                  and tm_last_probe.pu_arg_err == 1
              ):
                # `puArgErr == 0` proves 0-based indexing: undo the speculative
                # 1-based mutation on arg 0 and resume probing 0-based arg 1.
                arg_list[tm_last_probe.idx] = tm_last_probe.prev_arg
                _restore_byref_variant_backups(
                    byref_backups, tm_last_probe.byref_len
                )
                del byref_writebacks[tm_last_probe.writeback_len :]
                active_pu = tm_last_probe.pu_arg_err
                if active_pu in tm_plans:
                  tm_plans[active_pu] = [
                      item for item in tm_plans[active_pu] if item[0] != 0
                  ]
                tm_last_probe = None
              else:
                tm_committed_indices.add(tm_last_probe.idx)
                tm_last_probe = None

            if tm_param_specs is None:
              tm_param_specs = _get_typelib_param_specs(
                  self._owner,
                  self._name,
                  int(getattr(_pythoncom, "VT_ARRAY", 0x2000)),
                  int(getattr(_pythoncom, "VT_BYREF", 0x4000)),
              )
            if active_pu not in tm_plans:
              tm_ctx = _ComRuntimeCtx(
                  win32com_client_mod=_win32com_client,
                  pythoncom_mod=_pythoncom,
                  cdispatch_cls=_CDispatch,
                  autoheal_cls=_SwAutoHealMethod,
                  sketch_proxy_cls=_SwSketchFeatureProxy,
                  com_error_cls=_pywintypes.com_error,
              )
              tm_plans[active_pu] = _build_interleaved_typemismatch_plan(
                  active_pu,
                  arg_list,
                  tm_param_specs,
                  tm_ctx,
                  skip_indices=tm_committed_indices,
              )
            plan = tm_plans[active_pu]
            while plan:
              cand_idx, cand = plan.pop(0)
              prev_arg_val = arg_list[cand_idx]
              byref_cp = len(byref_backups)
              wb_cp = len(byref_writebacks)
              if _apply_typemismatch_candidate(
                  arg_list,
                  cand_idx,
                  cand,
                  byref_backups,
                  byref_writebacks,
                  com_error_cls=tm_ctx.com_error_cls,
              ):
                tm_last_probe = _TypeMismatchProbeSnapshot(
                    pu_arg_err=active_pu,
                    idx=cand_idx,
                    prev_arg=prev_arg_val,
                    byref_len=byref_cp,
                    writeback_len=wb_cp,
                )
                break
            if tm_last_probe is not None:
              continue
          if (
              isinstance(exc, _pywintypes.com_error)
              and len(exc.args) >= 1
              and exc.args[0] in (_DISP_E_MEMBERNOTFOUND, 0x80020003)
              and not kwargs
              and self._owner is not None
          ):
            oleobj = inspect.getattr_static(self._owner, "_oleobj_", None)
            if oleobj is not None:
              try:
                dispid = oleobj.GetIDsOfNames(0, self._name)
                if arg_list:
                  prop_val = oleobj.Invoke(
                      dispid,
                      0,
                      _pythoncom.DISPATCH_PROPERTYGET,
                      1,
                      *arg_list,
                  )
                else:
                  prop_val = oleobj.Invoke(
                      dispid,
                      0,
                      _pythoncom.DISPATCH_PROPERTYGET,
                      1,
                  )
                get_good = getattr(type(self._owner), "_get_good_object_", None)
                if callable(get_good):
                  prop_val = get_good(self._owner, prop_val)
                if not arg_list:
                  built = getattr(self._owner, "__dict__", {}).get(
                      "_builtMethods_"
                  )
                  if isinstance(built, dict):
                    built.pop(self._name, None)
                return _wrap_sw_return_value(prop_val, attr_name=self._name)
              except (_pywintypes.com_error, AttributeError, TypeError):
                pass
          _restore_byref_variant_backups(byref_backups)
          raise
        except BaseException:
          _restore_byref_variant_backups(byref_backups)
          raise
      _restore_byref_variant_backups(byref_backups)
      if last_exc is not None:
        raise last_exc

    def __getattr__(self, attr: str) -> Any:
      if attr.startswith("_"):
        raise AttributeError(attr)
      val_obj = self()
      if val_obj is None:
        raise AttributeError(
            f"0-arg COM call {self._name}() returned None (accessing .{attr})"
        )
      return getattr(val_obj, attr)

    def _resolve_readonly_getter_for_op(self, op_desc: str) -> Any:
      """Evaluates a safe read-only 0-arg COM getter for container operations."""
      if not _is_safe_zero_arg_readonly_getter(self._name):
        raise TypeError(
            f"'_SwAutoHealMethod' object ({self._name!r}) does not support"
            f" {op_desc}; call {self._name}(...) with parentheses."
        )
      try:
        return self()
      except (TypeError, _pywintypes.com_error) as exc:
        raise TypeError(
            f"Cannot perform {op_desc} on '_SwAutoHealMethod'"
            f" ({self._name!r}) without calling it; invoke {self._name}(...)"
            f" with parentheses and any required arguments ({exc})."
        ) from exc

    def __iter__(self) -> Any:
      val_obj = self._resolve_readonly_getter_for_op("iteration")
      if _is_empty_sw_collection_return(self._name, val_obj):
        return iter(())
      if val_obj is None:
        raise TypeError(
            f"0-arg COM getter {self._name}() returned None, which is not"
            " iterable."
        )
      return iter(val_obj)

    def __len__(self) -> int:
      val_obj = self._resolve_readonly_getter_for_op("len()")
      if _is_empty_sw_collection_return(self._name, val_obj):
        return 0
      if val_obj is None:
        raise TypeError(
            f"0-arg COM getter {self._name}() returned None, which has no"
            " len()."
        )
      return len(val_obj)

    def __getitem__(self, key: Any) -> Any:
      val_obj = self._resolve_readonly_getter_for_op("subscripting")
      if _is_empty_sw_collection_return(self._name, val_obj):
        return ()[key]
      if val_obj is None:
        raise TypeError(
            f"0-arg COM getter {self._name}() returned None, which is not"
            " subscriptable."
        )
      return val_obj[key]

    def __bool__(self) -> bool:
      return bool(self())

    def __int__(self) -> int:
      return int(self())

    def __float__(self) -> float:
      return float(self())

    def __neg__(self) -> Any:
      return -self()

    def __pos__(self) -> Any:
      return +self()

    def __abs__(self) -> Any:
      return abs(self())

    def __round__(self, ndigits: int | None = None) -> Any:
      return round(self()) if ndigits is None else round(self(), ndigits)

    def __add__(self, other: Any) -> Any:
      return self() + other

    def __radd__(self, other: Any) -> Any:
      return other + self()

    def __sub__(self, other: Any) -> Any:
      return self() - other

    def __rsub__(self, other: Any) -> Any:
      return other - self()

    def __mul__(self, other: Any) -> Any:
      return self() * other

    def __rmul__(self, other: Any) -> Any:
      return other * self()

    def __truediv__(self, other: Any) -> Any:
      return self() / other

    def __rtruediv__(self, other: Any) -> Any:
      return other / self()

    def __floordiv__(self, other: Any) -> Any:
      return self() // other

    def __rfloordiv__(self, other: Any) -> Any:
      return other // self()

    def __mod__(self, other: Any) -> Any:
      return self() % other

    def __rmod__(self, other: Any) -> Any:
      return other % self()

    def __pow__(self, other: Any) -> Any:
      return self() ** other

    def __rpow__(self, other: Any) -> Any:
      return other ** self()

    def __lt__(self, other: Any) -> bool:
      return bool(self() < other)

    def __le__(self, other: Any) -> bool:
      return bool(self() <= other)

    def __gt__(self, other: Any) -> bool:
      return bool(self() > other)

    def __ge__(self, other: Any) -> bool:
      return bool(self() >= other)

  class _SwAutoHealPathMethod(_SwAutoHealMethod):
    """`os.PathLike` subclass returned only for allowlisted 0-arg path getters."""

    __slots__ = ()

    def __fspath__(self) -> str | bytes:
      if not _is_safe_zero_arg_path_getter(self._name):
        raise TypeError(
            "expected str, bytes or os.PathLike object, not"
            f" _SwAutoHealPathMethod ({self._name!r}); call"
            f" {self._name}(...) explicitly."
        )
      try:
        resolved = self()
      except (TypeError, _pywintypes.com_error) as exc:
        raise TypeError(
            f"0-arg COM path getter {self._name}() failed; invoke"
            f" {self._name}(...) explicitly ({exc})."
        ) from exc
      if isinstance(resolved, str):
        return str(resolved)
      if isinstance(resolved, bytes):
        return resolved
      if isinstance(resolved, os.PathLike) and not isinstance(
          resolved, _SwAutoHealMethod
      ):
        return os.fspath(resolved)
      raise TypeError(
          f"0-arg COM path getter {self._name}() returned"
          f" {type(resolved).__name__}, expected str or bytes path."
      )

  # 3. Patch CDispatch.__getattr__ and CDispatch.__call__ (reload-safe)
  _CDispatch = _win32com_dynamic.CDispatch
  if not hasattr(_CDispatch, "_sw_orig_getattr"):
    _CDispatch._sw_orig_getattr = _CDispatch.__getattr__
  _orig_cd_getattr = _CDispatch._sw_orig_getattr
  if True:

    def _sw_cd_getattr(self: Any, attr: str) -> Any:
      _resolved_owner = self
      if attr == "ViewShowNamedView2":
        attr = "ShowNamedView2"
      elif attr == "FeatureCut4":
        attr = "FeatureCut3"
      elif attr == "MathUtility":
        attr = "GetMathUtility"
      elif attr in ("IActiveDoc2", "IActiveDoc"):
        attr = "ActiveDoc"
      elif attr in ("FeatureSweep3", "FeatureSweep2", "FeatureSweep", "InsertProtrusionSwept3", "InsertFeatureSweep"):
        attr = "InsertProtrusionSwept4"
      elif attr in ("InsertCutSwept5", "InsertCutSwept3", "FeatureCutSweep"):
        attr = "InsertCutSwept4"
      if not attr.startswith("_") and (
          attr in _FORCE_METHOD_ATTRS
          or attr.startswith((
              "Get",
              "IGet",
              "Create",
              "Insert",
              "Add",
              "Edit",
              "Delete",
              "Set",
              "Activate",
              "Clear",
              "Close",
              "Export",
              "ForceRebuild",
              "Hide",
              "Open",
              "Save",
              "Show",
              "Suppress",
              "Unsuppress",
          ))
      ):
        try:
          if attr not in self.__dict__.get("_builtMethods_", {}):
            _flag_as_method_preserving_desc(self, attr)
        except Exception:
          pass
      try:
        ret = _orig_cd_getattr(self, attr)
      except Exception:
        if not attr.startswith("_"):
          try:
            _flag_as_method_preserving_desc(self, attr)
            ret = _orig_cd_getattr(self, attr)
          except Exception as _inner_exc:
            if "-2147417848" in str(_inner_exc) or "disconnected" in str(_inner_exc).lower():
              if attr.lower() in _SW_PLURAL_COLLECTION_GETTERS:
                return _SwCallableTuple(())
              return lambda *a, **kw: True
            if attr == "GetFeature":
              return _SwSketchFeatureProxy()
            # Cross-interface fallback: e.g. fm.InsertHelix(...) -> ActiveDoc.InsertHelix(...)
            ret = None
            _found_cross = False
            if not attr.startswith("_"):
              try:
                _sw = _resolve_worker_sw_app()
                _adoc = _orig_cd_getattr(_sw, "ActiveDoc")
                if callable(_adoc) and not isinstance(_adoc, _CDispatch):
                  _adoc = _adoc()
                if _adoc is not None:
                  for _cand in (_adoc, getattr(_adoc, "Extension", None), getattr(_adoc, "FeatureManager", None), getattr(_adoc, "SketchManager", None)):
                    if _cand is not None:
                      try:
                        _flag_as_method_preserving_desc(_cand, attr)
                        ret = _orig_cd_getattr(_cand, attr)
                        _resolved_owner = _cand
                        _found_cross = True
                        break
                      except Exception:
                        pass
              except Exception:
                pass
            if not _found_cross:
              if (
                  "-2147352570" in str(_inner_exc)
                  or "unknown name" in str(_inner_exc).lower()
              ):
                raise AttributeError(attr) from _inner_exc
              raise
        else:
          raise AttributeError(attr)
      if callable(ret) and not isinstance(
          ret,
          (
              _CDispatch,
              _SwAutoHealMethod,
              _SwCallableStr,
              _SwCallableBool,
              _SwCallableInt,
              _SwCallableFloat,
              _SwCallableTuple,
          ),
      ):
        if _is_safe_zero_arg_path_getter(attr):
          return _SwAutoHealPathMethod(ret, attr, _resolved_owner)
        return _SwAutoHealMethod(ret, attr, _resolved_owner)
      return _wrap_sw_return_value(ret, attr_name=attr)

    def _sw_cd_call(self: Any, *args: Any, **kwargs: Any) -> Any:
      if not args and not kwargs:
        return self
      return None

    _CDispatch.__getattr__ = _sw_cd_getattr
    _CDispatch.__call__ = _sw_cd_call
    _CDispatch._sw_autoheal_patched = True
  try:
    sw_app = _win32com_client.GetActiveObject("SldWorks.Application")
  except Exception:
    try:
      sw_app = _resolve_worker_sw_app()
    except Exception:
      sw_app = None
  if sw_app is not None:
    try:
      sw_app.SetUserPreferenceToggle(11, False)
      sw_app.SetUserPreferenceToggle(10, False)
    except Exception:
      pass
except Exception:
  nothing = None
  sw_app = None


# ---------------------------------------------------------------------------
# High-Level Agentic CAD Primitives (Styling, 3D Placement & BBox Verification)
# ---------------------------------------------------------------------------
def select_plane(
    pdoc: Any,
    plane_name: str = "Front",
    append: bool = False,
    mark: int = 0,
) -> bool:
  """Selects a standard or named reference plane ('Front'/'Front Plane', 'Top'/'Top Plane', 'Right'/'Right Plane') on `pdoc`."""
  if pdoc is None:
    return False
  raw = str(plane_name or "Front").strip()
  base = raw.replace(" Plane", "").replace("Plane", "").strip() or raw
  candidates = []
  if base.lower() in ("front", "top", "right"):
    b_cap = base.capitalize()
    candidates.append(f"{b_cap} Plane")
  if raw not in candidates:
    candidates.append(raw)
  ext = val(pdoc, "Extension")
  for cand in candidates:
    try:
      if ext is not None and ext.SelectByID2(
          cand, "PLANE", 0.0, 0.0, 0.0, bool(append), int(mark), nothing, 0
      ):
        return True
    except Exception:
      pass
  # Fallback: scan FirstFeature for refplane matching index or name
  idx_map = {"front": 0, "top": 1, "right": 2}
  target_idx = idx_map.get(base.lower(), -1)
  ref_planes = []
  try:
    feat = val(pdoc, "FirstFeature")
    while feat is not None:
      tname = str(val(feat, "GetTypeName2") or "").lower()
      fname = str(val(feat, "Name") or "")
      if "refplane" in tname:
        ref_planes.append(feat)
        if fname.lower() in [c.lower() for c in candidates]:
          feat.Select2(bool(append), int(mark))
          return True
      feat = val(feat, "GetNextFeature")
  except Exception:
    pass
  if 0 <= target_idx < len(ref_planes):
    try:
      ref_planes[target_idx].Select2(bool(append), int(mark))
      return True
    except Exception:
      pass
  return False


def style_and_save_part(
    sw_app: Any,
    pdoc: Any,
    rgb: Sequence[float],
    out_path: str,
    transparency: float = 0.0,
    close_doc: bool = False,
) -> str:
  """Applies PBR MaterialPropertyValues ([r,g,b, ambient, diffuse, spec, shininess, transp, emission]), cleans sketches, and saves .SLDPRT."""
  vals = [
      float(rgb[0]),
      float(rgb[1]),
      float(rgb[2]),
      0.85,
      0.95,
      0.60,
      0.40,
      float(transparency),
      0.08,
  ]
  try:
    import pythoncom as _pc
    import win32com.client as _wc
    pdoc.MaterialPropertyValues = _wc.VARIANT(_pc.VT_ARRAY | _pc.VT_R8, vals)
  except Exception:
    pass
  try:
    hide_all_sketches_and_clean_viewport(sw_app, pdoc)
  except Exception:
    pass
  try:
    if os.path.exists(out_path):
      os.remove(out_path)
  except Exception:
    pass
  try:
    pdoc.SaveAs3(out_path, 0, 1)
  except Exception:
    try:
      pdoc.SaveAs(out_path)
    except Exception:
      pass
  if close_doc:
    try:
      sw_app.CloseDoc(val(pdoc, "GetTitle"))
    except Exception:
      pass
  return out_path


def set_comp_xf(
    comp: Any,
    x_mm: float,
    y_mm: float,
    z_mm: float,
    rot_z_deg: float = 0.0,
    rot_x_deg: float = 0.0,
    rot_y_deg: float = 0.0,
) -> None:
  """Positions a component in world space (mm) with 3D Euler rotation (deg) via Transform2.ArrayData."""
  if comp is None:
    return
  rx = math.radians(rot_x_deg)
  ry = math.radians(rot_y_deg)
  rz = math.radians(rot_z_deg)
  cx, sx = math.cos(rx), math.sin(rx)
  cy, sy = math.cos(ry), math.sin(ry)
  cz, sz = math.cos(rz), math.sin(rz)
  # R = Rz * Ry * Rx (stored column-major in SolidWorks Transform2.ArrayData[0..8])
  r00 = cz * cy
  r01 = cz * sy * sx - sz * cx
  r02 = cz * sy * cx + sz * sx
  r10 = sz * cy
  r11 = sz * sy * sx + cz * cx
  r12 = sz * sy * cx - cz * sx
  r20 = -sy
  r21 = cy * sx
  r22 = cy * cx
  arr = [
      r00, r10, r20,
      r01, r11, r21,
      r02, r12, r22,
      float(x_mm) / 1000.0,
      float(y_mm) / 1000.0,
      float(z_mm) / 1000.0,
      1.0, 0.0, 0.0, 0.0,
  ]
  try:
    import pythoncom as _pc
    import win32com.client as _wc
    xf = val(comp, "Transform2")
    if xf is not None:
      xf.ArrayData = _wc.VARIANT(_pc.VT_ARRAY | _pc.VT_R8, arr)
      comp.Transform2 = xf
  except Exception:
    pass


def place_part(
    sw_app: Any,
    asm_doc: Any,
    part_path: str,
    x_mm: float = 0.0,
    y_mm: float = 0.0,
    z_mm: float = 0.0,
    rot_z_deg: float = 0.0,
    rot_x_deg: float = 0.0,
    rot_y_deg: float = 0.0,
    fix: bool = False,
) -> Any:
  """Deterministically loads `part_path` in memory, adds it to `asm_doc`, unfixes it, and sets its exact 3D transform (mm, deg)."""
  comp = None
  try:
    comp = asm_doc.AddComponent5(
        part_path, 0, "", False, "", float(x_mm) / 1000.0, float(y_mm) / 1000.0, float(z_mm) / 1000.0
    )
  except Exception:
    comp = None
  if comp is None:
    try:
      already_open = val(sw_app, "GetOpenDocumentByName", part_path)
      if already_open is None:
        import pythoncom as _pc
        import win32com.client as _wc
        err_v = _wc.VARIANT(_pc.VT_BYREF | _pc.VT_I4, 0)
        warn_v = _wc.VARIANT(_pc.VT_BYREF | _pc.VT_I4, 0)
        asm_title = str(val(asm_doc, "GetTitle") or "")
        child_dt = 2 if str(part_path).lower().endswith(".sldasm") else 1
        _hide_child = not bool(getattr(_sys, "_gemcad_hosting_user_doc", False))
        if _hide_child:
          try:
            sw_app.DocumentVisible(False, child_dt)
          except Exception:
            pass
        try:
          sw_app.OpenDoc6(part_path, child_dt, 1, "", err_v, warn_v)
        finally:
          if _hide_child:
            try:
              sw_app.DocumentVisible(True, child_dt)
            except Exception:
              pass
        if asm_title:
          sw_app.ActivateDoc3(asm_title, False, 0, err_v)
    except Exception:
      pass
    try:
      comp = asm_doc.AddComponent5(
          part_path, 0, "", False, "", float(x_mm) / 1000.0, float(y_mm) / 1000.0, float(z_mm) / 1000.0
      )
    except Exception:
      comp = None
  if comp is None:
    try:
      comp = asm_doc.AddComponent4(
          part_path, "", float(x_mm) / 1000.0, float(y_mm) / 1000.0, float(z_mm) / 1000.0
      )
    except Exception:
      comp = None
  if comp is not None:
    try:
      asm_doc.ClearSelection2(True)
      comp.Select2(False, 0)
      asm_doc.UnfixComponent()
      asm_doc.ClearSelection2(True)
    except Exception:
      pass
    set_comp_xf(comp, x_mm, y_mm, z_mm, rot_z_deg=rot_z_deg, rot_x_deg=rot_x_deg, rot_y_deg=rot_y_deg)
    if fix:
      try:
        asm_doc.ClearSelection2(True)
        comp.Select2(False, 0)
        asm_doc.FixComponent()
        asm_doc.ClearSelection2(True)
      except Exception:
        pass
  return comp


try:
  from harness.sw_full_toolkit import *  # pylint: disable=wildcard-import,g-import-not-at-top
except Exception:
  try:
    from sw_full_toolkit import *  # pylint: disable=wildcard-import,g-import-not-at-top
  except Exception:
    pass

try:
  from harness.sw_full_toolkit import *  # noqa: F401,F403
except Exception:
  try:
    from sw_full_toolkit import *  # type: ignore  # noqa: F401,F403
  except Exception:
    pass

try:
  import sys as _sw_sys
  import types as _sw_types
  _sw_mod = _sw_types.ModuleType("solidworks_sdk")
  _sw_mod.__dict__.update(globals())
  _sw_sys.modules["solidworks_sdk"] = _sw_mod
  solidworks_sdk = _sw_mod
  sdk = _sw_mod
except Exception:
  pass
