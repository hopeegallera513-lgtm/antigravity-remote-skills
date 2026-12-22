"""SolidWorks `sw_execute_cad_python` execution preamble.

Rendered by `sw_stateful_tools.SolidWorksStatefulSession.sw_execute_cad_python`
via `script_loader.render_python_script(..., pass_globals=True)` immediately
before the user's `python_code`.
"""

# pylint: disable=broad-exception-caught,import-outside-toplevel

import contextlib as _ctx_sw
import math as _math_sw
import os
import shutil as _sh_arch
import time as _time_sw
from typing import Any


def main(cfg: dict[str, Any], host_globals: dict[str, Any]) -> None:
  """Initializes session paths, guards, doc trackers, and pre-exec snapshot."""
  session_dir = str(cfg.get("remote_session_dir") or "")
  close_all_before = bool(cfg.get("close_all_before", False))
  has_host_cae_cache = bool(cfg.get("has_host_cae_cache", False))

  host_globals["os"] = os
  host_globals["_time_sw"] = _time_sw
  host_globals["_math_sw"] = _math_sw
  host_globals["SESSION_DIR"] = session_dir
  host_globals["OUT_DIR"] = session_dir
  host_globals["session_part_path"] = session_dir + r"\submission.SLDPRT"
  host_globals["STRICT_REAL_SOLVE"] = True
  host_globals["STAGE3_STRICT_REAL_SOLVE"] = True
  os.makedirs(session_dir, exist_ok=True)

  def _sf(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
      return default
    try:
      _f = float(val)
      return _f if _math_sw.isfinite(_f) else default
    except (TypeError, ValueError, OverflowError):
      return default

  host_globals["_sf"] = _sf

  if "sw_batch_rebuild_guard" not in host_globals:

    @_ctx_sw.contextmanager
    def sw_batch_rebuild_guard(
        sw_app=None,
        doc=None,
        *,
        rebuild_on_exit=True,
        preserve_user_session=None,
    ):
      if (
          doc is None
          and sw_app is not None
          and (
              hasattr(sw_app, "FeatureManager") or hasattr(sw_app, "ActiveView")
          )
          and not hasattr(sw_app, "ActiveDoc")
      ):
        _td, _ap = sw_app, None
      else:
        _ap, _td = sw_app, doc
      if _td is None and _ap is not None:
        try:
          _ad_g = getattr(_ap, "ActiveDoc", None)
          _td = _ad_g() if callable(_ad_g) else _ad_g
        except Exception:
          _td = None
      _eff_pres = (
          bool(preserve_user_session)
          if preserve_user_session is not None
          else bool(host_globals.get("_GEMCAD_PROTECT_CLOSE", False))
      )
      if _eff_pres or _td is None:
        yield _td
        return
      _mv, _fm, _pg, _pft, _pftw = None, None, True, True, True
      try:
        _av_g = getattr(_td, "ActiveView", None)
        _mv = _av_g() if callable(_av_g) else _av_g
        if _mv is not None:
          _rg = getattr(_mv, "EnableGraphicsUpdate", True)
          _rg = _rg() if callable(_rg) else _rg
          _pg = True if _rg is None else bool(_rg)
          _mv.EnableGraphicsUpdate = False
      except Exception:
        pass
      try:
        _fm_g = getattr(_td, "FeatureManager", None)
        _fm = _fm_g() if callable(_fm_g) else _fm_g
        if _fm is not None:
          _rft = getattr(_fm, "EnableFeatureTree", True)
          _rft = _rft() if callable(_rft) else _rft
          _pft = True if _rft is None else bool(_rft)
          _fm.EnableFeatureTree = False
          try:
            _rftw = getattr(_fm, "EnableFeatureTreeWindow", True)
            _rftw = _rftw() if callable(_rftw) else _rftw
            _pftw = True if _rftw is None else bool(_rftw)
            _fm.EnableFeatureTreeWindow = False
          except Exception:
            pass
      except Exception:
        pass
      _ok_ex = False
      try:
        yield _td
        _ok_ex = True
      finally:
        if _fm is not None:
          try:
            _fm.EnableFeatureTree = _pft
          except Exception:
            pass
          try:
            _fm.EnableFeatureTreeWindow = _pftw
          except Exception:
            pass
        if _mv is not None:
          try:
            _mv.EnableGraphicsUpdate = _pg
          except Exception:
            pass
        if rebuild_on_exit and _ok_ex and _td is not None:
          try:
            _td.ForceRebuild3(False)
          except Exception:
            pass
          try:
            _td.GraphicsRedraw2()
          except Exception:
            pass

    host_globals["sw_batch_rebuild_guard"] = sw_batch_rebuild_guard

  host_globals["_doc_created_fresh"] = close_all_before
  if (
      close_all_before
      and "_LAST_CAE_STUDIES" in host_globals
      and isinstance(host_globals["_LAST_CAE_STUDIES"], list)
  ):
    host_globals["_LAST_CAE_STUDIES"].clear()

  _orig_new_part_doc: Any = host_globals.get("new_part_doc")
  _orig_new_asm_doc: Any = host_globals.get("new_asm_doc")
  host_globals["_orig_new_part_doc"] = _orig_new_part_doc
  host_globals["_orig_new_asm_doc"] = _orig_new_asm_doc

  def _get_doc_cam_sig(doc_obj: Any) -> Any:
    if doc_obj is None:
      return None
    try:
      _av = doc_obj.ActiveView
      _av = _av() if callable(_av) else _av
      if _av is None:
        return None
      _or_obj = getattr(_av, "Orientation3", None)
      _or_obj = _or_obj() if callable(_or_obj) else _or_obj
      _or_arr = (
          getattr(_or_obj, "ArrayData", None) if _or_obj is not None else None
      )
      _or_arr = _or_arr() if callable(_or_arr) else _or_arr
      _tr_obj = getattr(_av, "Translation3", None)
      _tr_obj = _tr_obj() if callable(_tr_obj) else _tr_obj
      _tr_arr = (
          getattr(_tr_obj, "ArrayData", None) if _tr_obj is not None else None
      )
      _tr_arr = _tr_arr() if callable(_tr_arr) else _tr_arr
      _sc = getattr(_av, "Scale2", 0.0)
      _sc = _sf(_sc() if callable(_sc) else _sc, 0.0)
      return (
          tuple(round(_sf(x, 0.0), 4) for x in _or_arr or ()),
          round(_sc, 4),
          tuple(round(_sf(x, 0.0), 5) for x in _tr_arr or ()),
      )
    except Exception:
      return None

  def _count_doc_features(doc_obj: Any) -> int:
    if doc_obj is None:
      return 0
    _n = 0
    try:
      _f = doc_obj.FirstFeature
      _f = _f() if callable(_f) else _f
      while _f is not None and _n < 600:
        _n += 1
        _nf = _f.GetNextFeature
        _f = _nf() if callable(_nf) else _nf
    except Exception:
      pass
    return _n

  host_globals["_get_doc_cam_sig"] = _get_doc_cam_sig
  host_globals["_count_doc_features"] = _count_doc_features
  host_globals["_new_doc_init_cam_sig"] = None
  host_globals["_new_doc_init_feat_cnt"] = 0

  def _tracked_new_part_doc(*a: Any, **kw: Any) -> Any:
    host_globals["_doc_created_fresh"] = True
    if "_LAST_CAE_STUDIES" in host_globals and isinstance(
        host_globals["_LAST_CAE_STUDIES"], list
    ):
      host_globals["_LAST_CAE_STUDIES"].clear()
    _nd = _orig_new_part_doc(*a, **kw)
    host_globals["_new_doc_init_cam_sig"] = _get_doc_cam_sig(_nd)
    host_globals["_new_doc_init_feat_cnt"] = _count_doc_features(_nd)
    return _nd

  def _tracked_new_asm_doc(*a: Any, **kw: Any) -> Any:
    host_globals["_doc_created_fresh"] = True
    if "_LAST_CAE_STUDIES" in host_globals and isinstance(
        host_globals["_LAST_CAE_STUDIES"], list
    ):
      host_globals["_LAST_CAE_STUDIES"].clear()
    _nd = _orig_new_asm_doc(*a, **kw)
    host_globals["_new_doc_init_cam_sig"] = _get_doc_cam_sig(_nd)
    host_globals["_new_doc_init_feat_cnt"] = _count_doc_features(_nd)
    return _nd

  if callable(_orig_new_part_doc):
    host_globals["new_part_doc"] = _tracked_new_part_doc
  if callable(_orig_new_asm_doc):
    host_globals["new_asm_doc"] = _tracked_new_asm_doc

  host_globals["create_part_mmgs"] = lambda *a, **kw: host_globals[
      "new_part_doc"
  ]()
  host_globals["create_asm_mmgs"] = lambda *a, **kw: host_globals[
      "new_asm_doc"
  ]()

  def _save_sldprt(doc_obj: Any, path_str: str) -> Any:
    return host_globals["save_doc"](doc_obj, path_str)

  host_globals["save_sldprt"] = _save_sldprt
  host_globals["export_stl"] = lambda doc_obj, path_str: host_globals[
      "sw_export_stl"
  ](path_str, doc=doc_obj, sw_app=host_globals.get("sw_app"))

  _exec_start_ts = (
      host_globals["time"].time() if "time" in host_globals else _time_sw.time()
  )
  host_globals["_exec_start_ts"] = _exec_start_ts

  def _archive_stale_cwr_and_flow_in_session_dir(
      only_older_than: float | None = None,
  ) -> None:
    try:
      _arch_d = os.path.join(session_dir, "_archive_prior_cycles")
      for _fn_a in list(os.listdir(session_dir)):
        if _fn_a.startswith("_archive"):
          continue
        _fp_a = os.path.join(session_dir, _fn_a)
        if only_older_than is not None:
          try:
            if os.path.getmtime(_fp_a) >= (only_older_than - 0.5):
              continue
          except Exception:
            pass
        if os.path.isfile(_fp_a) and _fn_a.upper().endswith(".CWR"):
          os.makedirs(_arch_d, exist_ok=True)
          _sh_arch.move(
              _fp_a, os.path.join(_arch_d, f"{int(_exec_start_ts)}_{_fn_a}")
          )
        elif (
            only_older_than is None
            and os.path.isdir(_fp_a)
            and (_fn_a.isdigit() or _fn_a.lower() == "$rpr_data")
        ):
          os.makedirs(_arch_d, exist_ok=True)
          _dst_ad = os.path.join(_arch_d, f"{int(_exec_start_ts)}_{_fn_a}")
          if not os.path.exists(_dst_ad):
            _sh_arch.move(_fp_a, _dst_ad)
    except Exception:
      pass

  host_globals["_archive_stale_cwr_and_flow_in_session_dir"] = (
      _archive_stale_cwr_and_flow_in_session_dir
  )
  if host_globals["_doc_created_fresh"]:
    _archive_stale_cwr_and_flow_in_session_dir()

  sw_app: Any = host_globals.get("sw_app")
  doc = sw_app.ActiveDoc
  host_globals["doc"] = doc
  _title_before_exec = ""
  _feat_cnt_before_exec = _count_doc_features(doc)
  _mass_before_exec = None
  if doc is not None:
    try:
      _tb_fn = doc.GetTitle
      _title_before_exec = str(_tb_fn() if callable(_tb_fn) else _tb_fn or "")
    except Exception:
      _title_before_exec = ""
    _dt_before_fn = getattr(doc, "GetType", None)
    try:
      _dt_before = int(
          _dt_before_fn() if callable(_dt_before_fn) else (_dt_before_fn or 1)
      )
    except Exception:
      _dt_before = 1
    _comp_cnt_before = 0
    if _dt_before == 2:
      try:
        _gcc_b = getattr(doc, "GetComponentCount", None)
        if callable(_gcc_b):
          _comp_cnt_before = int(_gcc_b(True) or 0)
        else:
          _comp_cnt_before = len(list(doc.GetComponents(True) or []))
      except Exception:
        _comp_cnt_before = 999
    _has_cached_cae_state = bool(has_host_cae_cache) or bool(
        host_globals.get("_LAST_CAE_STUDIES")
    )
    if not _has_cached_cae_state:
      try:
        _has_cached_cae_state = any(
            fn_c.upper().endswith(".CWR") for fn_c in os.listdir(session_dir)
        )
      except Exception:
        _has_cached_cae_state = False
    if not _has_cached_cae_state and _dt_before == 1:
      try:
        _ext_pre = getattr(doc, "Extension", None)
        _ext_pre = _ext_pre() if callable(_ext_pre) else _ext_pre
        if _ext_pre is not None and hasattr(_ext_pre, "CustomPropertyManager"):
          _cpm_pre = _ext_pre.CustomPropertyManager("")
          _cpn_pre = (
              _cpm_pre.GetNames()
              if _cpm_pre is not None and hasattr(_cpm_pre, "GetNames")
              else ()
          )
          if isinstance(_cpn_pre, (list, tuple)):
            _has_cached_cae_state = any(
                str(prop_name).startswith("SW_CONV_LOG")
                for prop_name in _cpn_pre
            )
      except Exception:
        pass
    if _has_cached_cae_state and (
        _dt_before == 1 or (_dt_before == 2 and _comp_cnt_before <= 25)
    ):
      try:
        sw_inspect_mass_and_inertia = host_globals.get(
            "sw_inspect_mass_and_inertia"
        )
        if sw_inspect_mass_and_inertia is not None:
          try:
            _mp_b = sw_inspect_mass_and_inertia(
                doc, include_bbox=False, fast_audit=(_dt_before == 2)
            )
          except TypeError:
            _mp_b = sw_inspect_mass_and_inertia(doc)
        else:
          _mp_b = {}
        if isinstance(_mp_b, dict) and _mp_b.get("mass_g") is not None:
          _mass_before_exec = _sf(_mp_b["mass_g"], 0.0)
      except Exception:
        _mass_before_exec = None

  host_globals["_title_before_exec"] = _title_before_exec
  host_globals["_feat_cnt_before_exec"] = _feat_cnt_before_exec
  host_globals["_mass_before_exec"] = _mass_before_exec
