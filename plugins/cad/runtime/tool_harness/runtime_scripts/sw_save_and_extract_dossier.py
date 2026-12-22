"""SolidWorks `sw_save_and_extract_dossier` COM export & audit script.

Rendered by
`sw_stateful_tools.SolidWorksStatefulSession.sw_save_and_extract_dossier`
via `script_loader.render_python_script(..., pass_globals=True)`.
"""

# pylint: disable=broad-exception-caught,g-long-ternary,import-outside-toplevel

import base64 as _b64_auto
import os
import shutil as _shutil
import time
from typing import Any


def main(cfg: dict[str, Any], host_globals: dict[str, Any]) -> None:
  """Saves native CAD + STL, syncs CWR files, and extracts full dossier."""
  out_dir = str(cfg.get("remote_session_dir") or "")
  _pref_asm = str(cfg.get("last_saved_remote_asm_path") or "")
  has_td = bool(cfg.get("has_target_doc", False))
  is_default_fn = bool(cfg.get("is_default_fn", False))
  req_cad = str(cfg.get("remote_cad") or "")
  remote_stl = str(cfg.get("remote_stl") or "")
  has_saved_cosmos_snapshot = bool(cfg.get("has_saved_cosmos_snapshot", False))

  host_globals["OUT_DIR"] = out_dir
  host_globals["SESSION_DIR"] = out_dir
  os.makedirs(out_dir, exist_ok=True)

  sw_app: Any = host_globals.get("sw_app")
  doc = sw_app.ActiveDoc
  if not has_td and is_default_fn:
    try:
      _dt0 = (
          int(
              doc.GetType()
              if callable(getattr(doc, "GetType", None))
              else getattr(doc, "GetType", 1)
          )
          if doc is not None
          else 1
      )
      if doc is None or _dt0 != 2:
        _best_asm = ""
        sw_inspect_project_assembly_tree = host_globals.get(
            "sw_inspect_project_assembly_tree"
        )
        if sw_inspect_project_assembly_tree is not None:
          _pt_save = sw_inspect_project_assembly_tree(out_dir, sw_app=sw_app)
          _rasms = _pt_save.get("root_assemblies") or []
          if len(_rasms) == 1 and os.path.exists(_rasms[0]):
            _best_asm = _rasms[0]
        if not _best_asm and _pref_asm and os.path.exists(_pref_asm):
          _best_asm = _pref_asm
        if _best_asm:
          doc = host_globals["sw_open_doc"](
              _best_asm, sw_app=sw_app, silent=True
          )
    except Exception:
      pass
  if doc is None:
    raise RuntimeError("No active SolidWorks document to save.")
  try:
    blank_all_sketches = host_globals.get("blank_all_sketches")
    if blank_all_sketches is not None:
      blank_all_sketches(doc)
  except Exception:
    pass

  dt_fn = doc.GetType
  dtype = int(dt_fn() if callable(dt_fn) else dt_fn)
  if dtype == 2 and req_cad.lower().endswith(".sldprt"):
    req_cad = os.path.splitext(req_cad)[0] + ".SLDASM"
  elif dtype == 1 and req_cad.lower().endswith(".sldasm"):
    req_cad = os.path.splitext(req_cad)[0] + ".SLDPRT"

  cur_p_fn = getattr(doc, "GetPathName", None)
  cur_p = str(cur_p_fn() if callable(cur_p_fn) else (cur_p_fn or "")).strip()
  _has_cwr_on_disk = any(
      fname.upper().endswith(".CWR")
      for fname in (os.listdir(out_dir) if os.path.isdir(out_dir) else [])
  )
  _active_st_cnt = 0
  get_cosmosworks = host_globals.get("get_cosmosworks")
  try:
    if get_cosmosworks is not None:
      cw_get = host_globals["cw_get"]
      _, _, _cw_chk = get_cosmosworks()
      _cw_ad_chk = getattr(_cw_chk, "ActiveDoc", None)
      _cw_sm_chk = (
          getattr(_cw_ad_chk, "StudyManager", None)
          if _cw_ad_chk is not None
          else None
      )
      if _cw_sm_chk is not None:
        _active_st_cnt = int(cw_get(_cw_sm_chk, "StudyCount") or 0)
  except Exception:
    pass

  save_doc = host_globals["save_doc"]
  if (
      not cur_p
      and os.path.isfile(req_cad)
      and _active_st_cnt == 0
      and (_has_cwr_on_disk or has_saved_cosmos_snapshot)
  ):
    try:
      sw_app.CloseAllDocuments(True)
      doc = host_globals["sw_open_doc"](req_cad, sw_app=sw_app, silent=True)
      saved_cad = req_cad
    except Exception:
      saved_cad = save_doc(doc, req_cad)
  elif cur_p and os.path.normcase(os.path.abspath(cur_p)).startswith(
      os.path.normcase(os.path.abspath(out_dir))
  ):
    saved_cad = save_doc(doc, cur_p)
    if os.path.normcase(os.path.abspath(cur_p)) != os.path.normcase(
        os.path.abspath(req_cad)
    ):
      try:
        _shutil.copy2(cur_p, req_cad)
      except Exception:
        pass
  else:
    saved_cad = save_doc(doc, req_cad)

  canon_cad = os.path.join(
      out_dir, "submission" + (".SLDASM" if dtype == 2 else ".SLDPRT")
  )
  if os.path.normcase(os.path.abspath(saved_cad)) != os.path.normcase(
      os.path.abspath(canon_cad)
  ):
    try:
      _shutil.copy2(saved_cad, canon_cad)
    except Exception:
      pass

  # Collect transitive referenced child .SLDPRT / sub-.SLDASM paths when saving
  # an assembly
  referenced_cad_files = []
  if dtype == 2:
    _seen_refs = {os.path.normcase(os.path.abspath(saved_cad))}
    _queue_refs = [saved_cad]
    while _queue_refs:
      _cur_parent = _queue_refs.pop(0)
      try:
        _rdeps = sw_app.GetDocumentDependencies2(
            _cur_parent, False, False, False
        )
        _rarr = list(_rdeps) if _rdeps else []
      except Exception:
        _rarr = []
      for _ri in range(0, len(_rarr) - 1, 2):
        _rp = str(_rarr[_ri + 1] or "").strip()
        if not _rp:
          continue
        if not os.path.isfile(_rp):
          _sib_rp = os.path.join(
              os.path.dirname(_cur_parent), os.path.basename(_rp)
          )
          if os.path.isfile(_sib_rp):
            _rp = _sib_rp
        if os.path.isfile(_rp):
          _rnk = os.path.normcase(os.path.abspath(_rp))
          if _rnk not in _seen_refs:
            _seen_refs.add(_rnk)
            referenced_cad_files.append(os.path.abspath(_rp))
            if _rp.lower().endswith(".sldasm"):
              _queue_refs.append(os.path.abspath(_rp))
    try:
      for _cp_r in doc.GetComponents(False) or []:
        _cpp = str(
            _cp_r.GetPathName()
            if callable(getattr(_cp_r, "GetPathName", None))
            else (getattr(_cp_r, "GetPathName", "") or "")
        ).strip()
        if _cpp and os.path.isfile(_cpp):
          _cnk = os.path.normcase(os.path.abspath(_cpp))
          if _cnk not in _seen_refs:
            _seen_refs.add(_cnk)
            referenced_cad_files.append(os.path.abspath(_cpp))
    except Exception:
      pass

  # Sync any <stem>-*.CWR simulation database files across saved_cad, req_cad,
  # and submission.SLDPRT/.SLDASM
  try:
    _src_stem = os.path.splitext(os.path.basename(saved_cad))[0]
    _dst_stems = {
        os.path.splitext(os.path.basename(req_cad))[0],
        os.path.splitext(os.path.basename(canon_cad))[0],
        _src_stem,
    }
    for _fn_c in list(os.listdir(out_dir)):
      if _fn_c.upper().endswith(".CWR") and "-" in _fn_c:
        _c_prefix, _c_suf = _fn_c.split("-", 1)
        _src_cwr = os.path.join(out_dir, _fn_c)
        for _ds in _dst_stems:
          if _ds.lower() != _c_prefix.lower():
            _dst_cwr = os.path.join(out_dir, f"{_ds}-{_c_suf}")
            if not os.path.exists(_dst_cwr) or os.path.getmtime(
                _src_cwr
            ) > os.path.getmtime(_dst_cwr):
              _shutil.copy2(_src_cwr, _dst_cwr)
  except Exception:
    pass

  # Export STL copy without calling ForceRebuild3 or overwriting solved
  # COSMOSWorks studies
  stl_res = host_globals["sw_export_stl"](remote_stl, doc=doc, sw_app=sw_app)
  ft_audit = host_globals["sw_rebuild_and_audit_feature_tree"](doc)
  if isinstance(ft_audit, dict) and isinstance(ft_audit.get("features"), list):
    _skip_types = (
        "Folder",
        "Cabinet",
        "RefPlane",
        "OriginProfileFeature",
        "ProfileFeature",
        "MaterialFolder",
    )
    ft_audit["features"] = [
        f
        for f in ft_audit["features"]
        if int(f.get("error_code") or 0) != 0
        or not any(st in str(f.get("type_name") or "") for st in _skip_types)
    ][:30]
  mass_info = host_globals["sw_inspect_mass_and_inertia"](doc)
  bbox_info = host_globals["sw_get_exact_bounding_box"](doc)
  cyl_info = host_globals["sw_inspect_cylindrical_bores_and_holes"](doc)
  if isinstance(cyl_info, dict):
    for _ck, _cv in list(cyl_info.items()):
      if isinstance(_cv, list) and len(_cv) > 16:
        cyl_info[_ck + "_total_count"] = len(_cv)
        cyl_info[_ck] = _cv[:16]
  bore_continuity_audit = host_globals["_audit_cylindrical_bores_detailed"](doc)
  snapshot_brep_state = host_globals.get("snapshot_brep_state")
  brep_snap = (
      snapshot_brep_state(doc) if snapshot_brep_state is not None else {}
  )
  _live_study_names = []
  _live_cosmos_study_names = []
  _auto_study_pngs_b64: dict[str, str] = {}
  _capture_doc_png_bytes = host_globals.get("_capture_doc_png_bytes")
  capture_window_png_bytes = host_globals.get("capture_window_png_bytes")
  sw_hwnd = host_globals.get("SW_HWND")
  try:
    if get_cosmosworks is not None:
      cw_get = host_globals["cw_get"]
      _u0 = host_globals["_u0"]
      _cw_study_count = host_globals.get("_cw_study_count")
      _activate_and_record_cosmos_plot = host_globals.get(
          "_activate_and_record_cosmos_plot"
      )
      _, _, _cw_s = get_cosmosworks()
      _cw_adoc = getattr(_cw_s, "ActiveDoc", None)
      _cw_sm = (
          getattr(_cw_adoc, "StudyManager", None)
          if _cw_adoc is not None
          else None
      )
      if _cw_sm is not None:
        _n_st_live = (
            _cw_study_count(_cw_sm)
            if _cw_study_count is not None
            else int(cw_get(_cw_sm, "StudyCount") or 0)
        )
        for _si in range(_n_st_live):
          _sobj = _u0(cw_get(_cw_sm, "GetStudy", _si))
          if _sobj is not None:
            _snm = str(cw_get(_sobj, "Name") or "").strip()
            if _snm:
              _live_study_names.append(_snm)
              _live_cosmos_study_names.append(_snm)
              try:
                _s_res = cw_get(_sobj, "Results")
                if _s_res is not None:
                  _s_tp = int(cw_get(_sobj, "AnalysisType") or 0)
                  _p_k = (
                      "thermal"
                      if _s_tp == 3
                      else (
                          "modal"
                          if _s_tp == 1
                          else ("buckling" if _s_tp == 2 else "stress")
                      )
                  )
                  try:
                    cw_get(_cw_sm, "ActiveStudy", _si)
                  except Exception:
                    pass
                  if _activate_and_record_cosmos_plot is not None:
                    _activate_and_record_cosmos_plot(
                        _sobj, _s_res, plot_kind=_p_k
                    )
                  doc.ShowNamedView2("*Isometric", 7)
                  doc.ViewZoomtofit2()
                  doc.GraphicsRedraw2()
                  time.sleep(0.22)
                  _raw_st_png = (
                      _capture_doc_png_bytes(doc)
                      if _capture_doc_png_bytes is not None
                      else (
                          capture_window_png_bytes(sw_hwnd)
                          if capture_window_png_bytes is not None
                          else b""
                      )
                  )
                  if _raw_st_png and len(_raw_st_png) > 8000:
                    _auto_study_pngs_b64[_snm] = _b64_auto.b64encode(
                        _raw_st_png
                    ).decode("ascii")
              except Exception:
                pass
  except Exception:
    pass
  try:
    for _fn_cwr_chk in sorted(os.listdir(out_dir)):
      if _fn_cwr_chk.startswith("_archive") or not _fn_cwr_chk.upper().endswith(
          ".CWR"
      ):
        continue
      _stem_cwr = os.path.splitext(_fn_cwr_chk)[0]
      if "-" in _stem_cwr:
        _cwr_st_nm = _stem_cwr.split("-", 1)[1].strip()
        if _cwr_st_nm and _cwr_st_nm not in _live_cosmos_study_names:
          _live_cosmos_study_names.append(_cwr_st_nm)
        if _cwr_st_nm and _cwr_st_nm not in _live_study_names:
          _live_study_names.append(_cwr_st_nm)
  except Exception:
    pass
  try:
    _fs_live = sw_app.GetAddInObject("{D08D09B9-5944-48DF-9269-936C312A2FEE}")
    if _fs_live is not None:
      _fs_d_live = _fs_live.GetAPI().GetDocument(
          getattr(doc, "_oleobj_", getattr(doc, "_raw", doc))
      )
      _fs_pcol = getattr(_fs_d_live, "Projects", None)
      if _fs_pcol is not None:
        for _fp_it in _fs_pcol:
          _fp_nm = str(getattr(_fp_it, "ProjectName", "") or "").strip()
          if _fp_nm and _fp_nm not in _live_study_names:
            _live_study_names.append(_fp_nm)
  except Exception:
    pass
  _worker_cae_list = list(host_globals.get("_LAST_CAE_STUDIES") or [])
  if _live_cosmos_study_names:
    _live_set = set(_live_cosmos_study_names)
    _worker_cae_list = [
        s
        for s in _worker_cae_list
        if isinstance(s, dict)
        and (
            str(s.get("study_name") or "").strip() in _live_set
            or int(s.get("study_type_enum") or 0) == 101
            or str(s.get("solver_backend") or "")
            == "native_flow_simulation_efdsolver"
        )
    ]
    if "_LAST_CAE_STUDIES" in host_globals and isinstance(
        host_globals["_LAST_CAE_STUDIES"], list
    ):
      host_globals["_LAST_CAE_STUDIES"][:] = _worker_cae_list
  _cwr_files_out = []
  _flowsim_files_out = []
  _out_dir_pngs = []
  _clean_cad_vp_b64 = ""
  try:
    # Switch back to clean Shaded-With-Edges Model tab so viewport.png never
    # duplicates an active FEA contour plot!
    try:
      _mvm_cl = getattr(doc, "ModelViewManager", None)
      _mvm_cl = _mvm_cl() if callable(_mvm_cl) else _mvm_cl
      if _mvm_cl is not None:
        _mvm_cl.ActiveFeatureManagerTabIndex = 0
    except Exception:
      pass
    try:
      _cfg_names = (
          doc.GetConfigurationNames()
          if hasattr(doc, "GetConfigurationNames")
          else ()
      )
      if isinstance(_cfg_names, (list, tuple)) and "Default" in _cfg_names:
        doc.ShowConfiguration2("Default")
    except Exception:
      pass
    try:
      doc.ViewDisplayShadedWithEdges()
    except Exception:
      pass
    try:
      doc.ShowNamedView2("*Isometric", 7)
      doc.ViewZoomtofit2()
      doc.GraphicsRedraw2()
      time.sleep(0.18)
      _raw_cl_png = (
          _capture_doc_png_bytes(doc)
          if _capture_doc_png_bytes is not None
          else (
              capture_window_png_bytes(sw_hwnd)
              if capture_window_png_bytes is not None
              else b""
          )
      )
      if _raw_cl_png and len(_raw_cl_png) > 8000:
        _clean_cad_vp_b64 = _b64_auto.b64encode(_raw_cl_png).decode("ascii")
    except Exception:
      pass
  except Exception:
    pass
  try:
    for _fn_cw in sorted(os.listdir(out_dir)):
      if _fn_cw.startswith("_archive"):
        continue
      _fp_cw = os.path.join(out_dir, _fn_cw)
      if _fn_cw.upper().endswith(".CWR") and os.path.isfile(_fp_cw):
        _cwr_files_out.append(_fp_cw)
      elif _fn_cw.lower().endswith("_project_folders.html") and os.path.isfile(
          _fp_cw
      ):
        _flowsim_files_out.append({"remote_path": _fp_cw, "rel_path": _fn_cw})
      elif os.path.isdir(_fp_cw) and (
          _fn_cw.isdigit() or _fn_cw.lower() == "$rpr_data"
      ):
        for _r_fs, _, _f_fs_list in os.walk(_fp_cw):
          for _f_fs in sorted(_f_fs_list):
            _full_fs = os.path.join(_r_fs, _f_fs)
            try:
              if (
                  os.path.isfile(_full_fs)
                  and os.path.getsize(_full_fs) <= 40 * 1024 * 1024
              ):
                _rel_fs = os.path.relpath(_full_fs, out_dir).replace("\\", "/")
                _flowsim_files_out.append(
                    {"remote_path": _full_fs, "rel_path": _rel_fs}
                )
            except Exception:
              pass
      elif _fn_cw.lower().endswith(".png") and os.path.isfile(_fp_cw):
        _out_dir_pngs.append(_fp_cw)
  except Exception:
    pass
  host_globals["result"] = {
      "doc_type": "assembly" if dtype == 2 else "part",
      "export": {
          "saved_cad": saved_cad,
          "canon_cad": canon_cad,
          "referenced_cad_files": referenced_cad_files,
          "cwr_files": _cwr_files_out,
          "flowsim_files": _flowsim_files_out,
          "out_dir_pngs": _out_dir_pngs,
          "stl_export": stl_res,
      },
      "feature_tree_audit": ft_audit,
      "mass_and_inertia": mass_info,
      "bounding_box": bbox_info,
      "cylindrical_bores_and_holes": cyl_info,
      "bore_continuity_audit": bore_continuity_audit,
      "brep_snapshot": brep_snap,
      "live_study_names": _live_study_names,
      "live_cosmos_study_names": _live_cosmos_study_names,
      "cae_studies": _worker_cae_list,
      "auto_study_pngs_b64": _auto_study_pngs_b64,
      "clean_cad_viewport_b64": _clean_cad_vp_b64,
  }
