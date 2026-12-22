"""SolidWorks `sw_execute_cad_python` post-execution audit postamble.

Rendered by `sw_stateful_tools.SolidWorksStatefulSession.sw_execute_cad_python`
via `script_loader.render_python_script(..., pass_globals=True)` immediately
after the user's `python_code`.
"""

# pylint: disable=broad-exception-caught,protected-access

import time as _time_sw
from typing import Any


def main(cfg: dict[str, Any], host_globals: dict[str, Any]) -> None:
  """Audits active SolidWorks doc state and packages `result`."""
  del cfg
  _user_result = host_globals.get("result", None)
  _doc_created_fresh = bool(host_globals.get("_doc_created_fresh", False))
  _active_audit: dict[str, Any] = {
      "has_active_doc": False,
      "doc_created_fresh": _doc_created_fresh,
  }
  _sf = host_globals["_sf"]
  _count_doc_features = host_globals["_count_doc_features"]
  _get_doc_cam_sig = host_globals["_get_doc_cam_sig"]
  _archive_stale_cwr_and_flow_in_session_dir = host_globals[
      "_archive_stale_cwr_and_flow_in_session_dir"
  ]
  _title_before_exec = host_globals.get("_title_before_exec", "")
  _feat_cnt_before_exec = host_globals.get("_feat_cnt_before_exec", 0)
  _mass_before_exec = host_globals.get("_mass_before_exec", None)
  _exec_start_ts = host_globals.get("_exec_start_ts", 0.0)
  _new_doc_init_cam_sig = host_globals.get("_new_doc_init_cam_sig", None)
  _new_doc_init_feat_cnt = host_globals.get("_new_doc_init_feat_cnt", 0)
  sw_app: Any = host_globals.get("sw_app")

  try:
    _audit_t0 = _time_sw.monotonic()
    _audit_budget_s = 4.0
    _audit_truncated_reason = ""
    _cur_doc = sw_app.ActiveDoc
    if _cur_doc is not None:
      _t_fn = _cur_doc.GetTitle
      _title = _t_fn() if callable(_t_fn) else str(_t_fn)
      _p_fn = getattr(_cur_doc, "GetPathName", None)
      _doc_path = str(_p_fn() if callable(_p_fn) else (_p_fn or "")).strip()
      if _title_before_exec and _title != _title_before_exec and not _doc_path:
        _doc_created_fresh = True
      if _doc_created_fresh:
        _archive_stale_cwr_and_flow_in_session_dir(_exec_start_ts)
      _feat_cnt_after_exec = _count_doc_features(_cur_doc)
      _cam_sig_after_exec = _get_doc_cam_sig(_cur_doc)
      _has_open_sketch = False
      try:
        _sm_cur = getattr(_cur_doc, "SketchManager", None)
        _sm_cur = _sm_cur() if callable(_sm_cur) else _sm_cur
        if _sm_cur is not None:
          _as_cur = getattr(_sm_cur, "ActiveSketch", None)
          _has_open_sketch = (
              _as_cur() if callable(_as_cur) else _as_cur
          ) is not None
      except Exception:
        _has_open_sketch = False
      try:
        set_z_up_standard_views = host_globals.get("set_z_up_standard_views")
        val_fn = host_globals.get("val")
        if _doc_created_fresh and set_z_up_standard_views is not None:
          _rot_z = (
              val_fn(_cur_doc, "GetStandardViewRotation", 1)
              if val_fn is not None
              else None
          )
          _is_z_up = (
              isinstance(_rot_z, (list, tuple))
              and len(_rot_z) >= 9
              and float(_rot_z[7]) > 0.9
          )
          if not _is_z_up:
            set_z_up_standard_views(_cur_doc, show_isometric=False)
        blank_all_sketches = host_globals.get("blank_all_sketches")
        if (
            _doc_created_fresh
            or _feat_cnt_after_exec != _feat_cnt_before_exec
            or _has_open_sketch
        ) and blank_all_sketches is not None:
          blank_all_sketches(_cur_doc)
        if (
            _doc_created_fresh
            and _feat_cnt_after_exec > _new_doc_init_feat_cnt
            and _new_doc_init_cam_sig is not None
            and _cam_sig_after_exec == _new_doc_init_cam_sig
        ):
          _vzf = getattr(_cur_doc, "ViewZoomtofit2", None)
          if callable(_vzf):
            _vzf()
        _grd = getattr(_cur_doc, "GraphicsRedraw2", None)
        if callable(_grd):
          _grd()
      except Exception:
        pass
      _dt_cur_fn = getattr(_cur_doc, "GetType", None)
      _dt_cur = int(_dt_cur_fn() if callable(_dt_cur_fn) else (_dt_cur_fn or 1))
      _doc_kind_cur = (
          "assembly"
          if _dt_cur == 2
          else ("drawing" if _dt_cur == 3 else "part")
      )
      _comp_cnt_cur = 0
      if _dt_cur == 2:
        try:
          _gcc_cur = getattr(_cur_doc, "GetComponentCount", None)
          if callable(_gcc_cur):
            _comp_cnt_cur = int(_gcc_cur(False) or 0)
          else:
            _comp_cnt_cur = len(list(_cur_doc.GetComponents(False) or []))
        except Exception:
          _comp_cnt_cur = 0
      _audit_sub_warnings = []
      try:
        sw_list_open_documents = host_globals.get("sw_list_open_documents")
        _open_docs_cur = (
            sw_list_open_documents(sw_app=sw_app)
            if sw_list_open_documents is not None
            else {}
        )
      except Exception as _sub_exc:
        _open_docs_cur = {}
        _audit_sub_warnings.append(f"open_docs: {_sub_exc}")
      _ft = {}
      if (_time_sw.monotonic() - _audit_t0) >= _audit_budget_s:
        _audit_truncated_reason = "wall_budget_exceeded"
      else:
        try:
          _ft = host_globals["sw_rebuild_and_audit_feature_tree"](_cur_doc)
          if not isinstance(_ft, dict):
            _ft = {}
        except Exception as _sub_exc:
          _ft = {}
          _audit_sub_warnings.append(f"feature_tree: {_sub_exc}")
      _mp = {}
      if (_time_sw.monotonic() - _audit_t0) >= _audit_budget_s:
        _audit_truncated_reason = "wall_budget_exceeded"
      else:
        try:
          sw_inspect_mass_and_inertia = host_globals[
              "sw_inspect_mass_and_inertia"
          ]
          try:
            _mp = sw_inspect_mass_and_inertia(
                _cur_doc, fast_audit=(_dt_cur == 2)
            )
          except TypeError:
            _mp = sw_inspect_mass_and_inertia(_cur_doc)
          if not isinstance(_mp, dict):
            _mp = {}
        except Exception as _sub_exc:
          _mp = {}
          _audit_sub_warnings.append(f"mass: {_sub_exc}")
      try:
        _mass_after_exec = (
            _sf(_mp.get("mass_g"), 0.0)
            if isinstance(_mp, dict) and _mp.get("mass_g") is not None
            else None
        )
        if (
            _mass_before_exec is not None
            and _mass_after_exec is not None
            and abs(_mass_after_exec - _mass_before_exec) > 0.05
        ):
          _archive_stale_cwr_and_flow_in_session_dir(_exec_start_ts)
          _ext_cp = getattr(_cur_doc, "Extension", None)
          _ext_cp = _ext_cp() if callable(_ext_cp) else _ext_cp
          if _ext_cp is not None and hasattr(_ext_cp, "CustomPropertyManager"):
            _cpm_g = _ext_cp.CustomPropertyManager("")
            _cp_names = (
                _cpm_g.GetNames()
                if _cpm_g is not None and hasattr(_cpm_g, "GetNames")
                else ()
            )
            if isinstance(_cp_names, (list, tuple)):
              for _cpn in _cp_names:
                if str(_cpn).startswith("SW_CONV_LOG"):
                  try:
                    _cpm_g.Delete2(str(_cpn))
                  except Exception:
                    pass
      except Exception:
        pass
      if (
          isinstance(_mp, dict)
          and isinstance(_mp.get("bbox_mm"), dict)
          and _mp.get("bbox_mm")
      ):
        _bb = _mp.get("bbox_mm")
      else:
        _bb = {}
      if not _bb:
        if (_time_sw.monotonic() - _audit_t0) >= _audit_budget_s:
          _audit_truncated_reason = "wall_budget_exceeded"
        else:
          try:
            sw_get_exact_bounding_box = host_globals[
                "sw_get_exact_bounding_box"
            ]
            try:
              _bb = sw_get_exact_bounding_box(
                  _cur_doc, fast_assembly_box=(_dt_cur == 2)
              )
            except TypeError:
              _bb = sw_get_exact_bounding_box(_cur_doc)
            if not isinstance(_bb, dict):
              _bb = {}
          except Exception as _sub_exc:
            _bb = {}
            _audit_sub_warnings.append(f"bbox: {_sub_exc}")
      _doc_is_ro_cur = False
      try:
        _ro_fn = getattr(_cur_doc, "IsOpenedReadOnly", None)
        _doc_is_ro_cur = bool(_ro_fn() if callable(_ro_fn) else _ro_fn)
      except Exception:
        _doc_is_ro_cur = False
      _skip_heavy_brep_audit = (
          not _doc_created_fresh
          and _dt_cur == 2
          and _feat_cnt_after_exec == _feat_cnt_before_exec
          and (_comp_cnt_cur >= 10 or _doc_is_ro_cur)
      )
      if _skip_heavy_brep_audit:
        _bs = {}
        _bore_audit = {}
      elif (_time_sw.monotonic() - _audit_t0) >= _audit_budget_s:
        _bs = {}
        _bore_audit = {}
        _audit_truncated_reason = "wall_budget_exceeded"
      else:
        try:
          snapshot_brep_state = host_globals.get("snapshot_brep_state")
          _bs = (
              snapshot_brep_state(_cur_doc)
              if snapshot_brep_state is not None
              else {}
          )
          if not isinstance(_bs, dict):
            _bs = {}
        except Exception as _sub_exc:
          _bs = {}
          _audit_sub_warnings.append(f"brep: {_sub_exc}")
        if (_time_sw.monotonic() - _audit_t0) >= _audit_budget_s:
          _bore_audit = {}
          _audit_truncated_reason = "wall_budget_exceeded"
        else:
          try:
            _bore_audit = host_globals["_audit_cylindrical_bores_detailed"](
                _cur_doc
            )
            if not isinstance(_bore_audit, dict):
              _bore_audit = {}
          except Exception as _sub_exc:
            _bore_audit = {}
            _audit_sub_warnings.append(f"bores: {_sub_exc}")
      try:
        sw_full_toolkit = host_globals.get("sw_full_toolkit")
        if sw_full_toolkit is not None and hasattr(
            sw_full_toolkit, "_read_active_view_telemetry"
        ):
          _cam_telem = sw_full_toolkit._read_active_view_telemetry(_cur_doc)
        else:
          _cam_telem = {}
      except Exception:
        _cam_telem = {}
      _cae_plot_active = False
      _cae_active_study_name = ""
      try:
        _mvm_c = getattr(_cur_doc, "ModelViewManager", None)
        _mvm_c = _mvm_c() if callable(_mvm_c) else _mvm_c
        _atab_nm = str(
            getattr(_mvm_c, "ActiveFeatureManagerTabIndex", "") or ""
        )
        del _atab_nm
        _user_code_src = host_globals["_USER_CODE_SRC"]
        if any(
            kw in _user_code_src
            for kw in (
                "ActivatePlot",
                "RunAnalysis",
                "sw_run_cosmos_",
                "ensure_active_cae_contour_visible",
            )
        ):
          get_cosmosworks = host_globals.get("get_cosmosworks")
          if get_cosmosworks is not None:
            cw_get = host_globals["cw_get"]
            _u0 = host_globals["_u0"]
            _, _, _cw_chk = get_cosmosworks()
            _cwa_chk = getattr(_cw_chk, "ActiveDoc", None)
            _cws_chk = (
                getattr(_cwa_chk, "StudyManager", None)
                if _cwa_chk is not None
                else None
            )
            if (
                _cws_chk is not None
                and int(cw_get(_cws_chk, "StudyCount") or 0) > 0
            ):
              _as_idx = int(cw_get(_cws_chk, "ActiveStudy") or 0)
              _as_obj = _u0(cw_get(_cws_chk, "GetStudy", max(0, _as_idx)))
              if _as_obj is not None and cw_get(_as_obj, "Results") is not None:
                _cae_active_study_name = str(
                    cw_get(_as_obj, "Name") or ""
                ).strip()
                if (
                    "ActivatePlot" in _user_code_src
                    or "ensure_active_cae_contour_visible" in _user_code_src
                    or "sw_run_cosmos_" in _user_code_src
                ):
                  _cae_plot_active = True
      except Exception:
        pass
      _active_audit = {
          "has_active_doc": True,
          "doc_created_fresh": bool(_doc_created_fresh),
          "doc_type": _doc_kind_cur,
          "title": _title,
          "doc_path": _doc_path,
          "component_count": _comp_cnt_cur,
          "open_document_count": (
              _open_docs_cur.get("open_count", 1)
              if isinstance(_open_docs_cur, dict)
              else 1
          ),
          "mass_g": (
              _sf(_mp.get("mass_g"), 0.0) if isinstance(_mp, dict) else 0.0
          ),
          "volume_mm3": (
              _sf(_mp.get("volume_mm3"), 0.0) if isinstance(_mp, dict) else 0.0
          ),
          "bbox_dims_mm": [
              round(
                  _sf(_bb.get("dx_mm") if isinstance(_bb, dict) else 0.0, 0.0),
                  3,
              ),
              round(
                  _sf(_bb.get("dy_mm") if isinstance(_bb, dict) else 0.0, 0.0),
                  3,
              ),
              round(
                  _sf(_bb.get("dz_mm") if isinstance(_bb, dict) else 0.0, 0.0),
                  3,
              ),
          ],
          "solid_body_count": _bs.get(
              "solid_body_count", _bs.get("body_count", 0)
          ),
          "face_count": _bs.get("face_count", 0),
          "edge_count": _bs.get("edge_count", 0),
          "cyl_diameters_mm": _bs.get("cyl_diameters_mm", []),
          "unobstructed_360_bores": _bore_audit.get(
              "unobstructed_360_bores", []
          ),
          "obstructed_or_bisected_bores": _bore_audit.get(
              "obstructed_or_bisected_bores", []
          ),
          "torus_radii_mm": _bs.get("torus_radii_mm", []),
          "total_features": _ft.get(
              "feature_count", _ft.get("total_features", 0)
          ),
          "error_count": _ft.get(
              "rebuild_error_count", _ft.get("error_count", 0)
          ),
          "error_features": _ft.get(
              "errored_features", _ft.get("error_features", [])
          ),
          "cae_studies": list(host_globals.get("_LAST_CAE_STUDIES") or []),
          "cae_plot_active": bool(_cae_plot_active),
          "cae_active_study_name": _cae_active_study_name,
          "camera": _cam_telem,
      }
      if isinstance(_bb, dict) and _bb:
        _active_audit["bbox_mm"] = _bb
      if _skip_heavy_brep_audit:
        _active_audit["brep_audit_skipped_reason"] = (
            "unchanged_large_or_readonly_assembly"
        )
      if _audit_truncated_reason:
        _active_audit["audit_truncated_reason"] = _audit_truncated_reason
      if _audit_sub_warnings:
        _active_audit["audit_warning"] = "; ".join(_audit_sub_warnings)
  except Exception as _audit_exc:
    _active_audit["audit_warning"] = str(_audit_exc)

  host_globals["result"] = {
      "user_result": _user_result,
      "active_doc_audit": _active_audit,
  }
