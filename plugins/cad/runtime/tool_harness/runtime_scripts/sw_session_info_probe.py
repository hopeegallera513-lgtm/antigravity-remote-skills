"""SolidWorks session info COM probe script.

Rendered by `sw_stateful_tools.SolidWorksStatefulSession.sw_session_info` via
`script_loader.render_python_script(..., pass_globals=True)`.
"""

# pylint: disable=broad-exception-caught

import inspect as _insp
import os
import time as _si_time
from typing import Any


def main(cfg: dict[str, Any], host_globals: dict[str, Any]) -> None:
  """Probes active SolidWorks session, open docs, helpers, and capabilities."""
  _si_t0 = _si_time.monotonic()
  sw_app = host_globals.get("sw_app")
  doc = sw_app.ActiveDoc if sw_app is not None else None
  doc_info = None
  if doc is not None:
    try:
      t_val = doc.GetTitle
      title = t_val() if callable(t_val) else str(t_val)
    except Exception:
      title = "unknown"
    try:
      p_val = doc.GetPathName
      path_str = p_val() if callable(p_val) else str(p_val or "")
    except Exception:
      path_str = ""
    try:
      dt_val = doc.GetType
      dtype = int(dt_val() if callable(dt_val) else dt_val)
    except Exception:
      dtype = 0
    comp_cnt = 0
    if dtype == 2:
      try:
        _gcc = getattr(doc, "GetComponentCount", None)
        if callable(_gcc):
          comp_cnt = int(_gcc(False) or 0)
        else:
          _cs = doc.GetComponents(False)
          comp_cnt = len(list(_cs or []))
      except Exception:
        comp_cnt = 0
    bbox_info = None
    sw_get_exact_bounding_box = host_globals.get("sw_get_exact_bounding_box")
    if (
        dtype in (1, 2)
        and sw_get_exact_bounding_box is not None
        and (_si_time.monotonic() - _si_t0) < 8.0
    ):
      try:
        if dtype == 2:
          try:
            bbox_info = sw_get_exact_bounding_box(doc, fast_assembly_box=True)
          except TypeError:
            _gb = getattr(doc, "GetBox", None)
            _gb_v = _gb(0) if callable(_gb) else None
            if isinstance(_gb_v, (list, tuple)) and len(_gb_v) >= 6:
              _bv = [round(float(x or 0.0) * 1000.0, 3) for x in _gb_v[:6]]
              bbox_info = {
                  "xmin_mm": _bv[0],
                  "ymin_mm": _bv[1],
                  "zmin_mm": _bv[2],
                  "xmax_mm": _bv[3],
                  "ymax_mm": _bv[4],
                  "zmax_mm": _bv[5],
                  "dx_mm": round(_bv[3] - _bv[0], 3),
                  "dy_mm": round(_bv[4] - _bv[1], 3),
                  "dz_mm": round(_bv[5] - _bv[2], 3),
              }
            else:
              bbox_info = sw_get_exact_bounding_box(doc)
        else:
          bbox_info = sw_get_exact_bounding_box(doc)
      except Exception:
        bbox_info = None
    feat_tree = []
    if (_si_time.monotonic() - _si_t0) < 10.0:
      try:
        _skip_ft = {
            "ProfileFeature",
            "OriginProfileFeature",
            "RefPlane",
            "RefAxis",
            "CoordSys",
            "MaterialFolder",
            "SensorFolder",
            "CommentsFolder",
            "FavoriteFolder",
            "HistoryFolder",
            "SelectionSetFolder",
            "DesignBinder",
            "DetailCabinet",
            "LiveSectionFolder",
            "SolidBodyFolder",
            "SurfaceBodyFolder",
            "AmbientLight",
            "DirectionLight",
            "MateGroup",
        }
        _ft = doc.FirstFeature
        _ft = _ft() if callable(_ft) else _ft
        _guard_ft = 0
        while (
            _ft is not None
            and _guard_ft < 400
            and len(feat_tree) < 80
            and (_si_time.monotonic() - _si_t0) < 10.0
        ):
          _guard_ft += 1
          try:
            _ft_type = _ft.GetTypeName2
            _ft_type = str(
                _ft_type() if callable(_ft_type) else (_ft_type or "")
            )
            _ft_name = str(getattr(_ft, "Name", "") or "")
            if _ft_type and _ft_type not in _skip_ft:
              _sup_fn = getattr(_ft, "IsSuppressed", None)
              _sup = bool(_sup_fn() if callable(_sup_fn) else False)
              feat_tree.append(
                  {"name": _ft_name, "type": _ft_type, "suppressed": _sup}
              )
          except Exception:
            pass
          _nft = _ft.GetNextFeature
          _ft = _nft() if callable(_nft) else _nft
      except Exception:
        pass
    params_info = None
    sw_get_parameters = host_globals.get("sw_get_parameters")
    if (
        dtype in (1, 2)
        and sw_get_parameters is not None
        and (_si_time.monotonic() - _si_t0) < 12.0
    ):
      try:
        params_info = sw_get_parameters(doc)
      except Exception:
        params_info = None
    doc_info = {
        "title": title,
        "path": path_str,
        "doc_type_enum": dtype,
        "component_count": comp_cnt,
        "bounding_box_mm": bbox_info,
        "feature_tree": feat_tree,
        "parameters": params_info,
    }
  sw_list_open_documents = host_globals.get("sw_list_open_documents")
  if (
      sw_app is not None
      and sw_list_open_documents is not None
      and (_si_time.monotonic() - _si_t0) < 12.0
  ):
    open_docs_info = sw_list_open_documents(sw_app=sw_app)
  else:
    open_docs_info = None
  proj_tree = None
  sw_inspect_project_assembly_tree = host_globals.get(
      "sw_inspect_project_assembly_tree"
  )
  if (
      sw_app is not None
      and sw_inspect_project_assembly_tree is not None
      and (_si_time.monotonic() - _si_t0) < 8.0
  ):
    try:
      _sess_dir = str(cfg.get("remote_session_dir") or "")
      _doc_dir = (
          os.path.dirname(str(doc_info["path"]))
          if (doc_info and doc_info.get("path"))
          else ""
      )
      _scan_dir = (
          _doc_dir if (_doc_dir and os.path.isdir(_doc_dir)) else _sess_dir
      )
      if os.path.isdir(_scan_dir):
        _dir_entries = os.listdir(_scan_dir)
        if len(_dir_entries) <= 80:
          _is_sess_dir = bool(_sess_dir) and os.path.normcase(
              os.path.abspath(_scan_dir)
          ) == os.path.normcase(os.path.abspath(_sess_dir))
          _pt = sw_inspect_project_assembly_tree(
              _scan_dir, recursive=_is_sess_dir, sw_app=sw_app
          )
          if isinstance(_pt, dict) and int(_pt.get("total_cad_files") or 0) > 0:
            proj_tree = _pt
    except Exception:
      proj_tree = None
  toolkit_fns = sorted([
      k
      for k in host_globals
      if k.startswith("sw_") and callable(host_globals[k])
  ])
  helper_names = (
      "new_part_doc",
      "new_asm_doc",
      "new_drw_doc",
      "save_doc",
      "select_plane",
      "create_offset_plane",
      "extrude_band_on_plane",
      "cut_band_on_plane",
      "cut_through_both",
      "draw_filleted_rectangle",
      "draw_stadium_slot",
      "inspect_and_calibrate_world_frame",
      "world_xyz_to_active_sketch_uv",
      "world_xyz_to_active_sketch_uvw",
      "TransactionalFeatureManagerProxy",
      "CADCheckpointGuard",
      "query_brep_entities",
      "iter_body_faces_mm",
      "iter_body_edges_mm",
      "apply_fillet_edges",
      "apply_chamfer_edges",
      "snapshot_brep_state",
      "assign_part_material",
      "read_assigned_material",
      "read_mass_properties",
      "sw_get_section_properties",
      "sw_get_parameters",
      "sw_set_parameters",
      "run_parametric_design_study_optimization",
      "compute_characteristic_mesh_ladder",
      "audit_mesh_convergence_and_singularities",
      "run_native_cosmos_static_or_cte",
      "run_native_cosmos_buckling",
      "run_native_cosmos_modal_frequency",
      "run_native_cosmos_nonlinear",
      "run_fluid_cfd_and_hydraulic_network",
      "run_topology_and_strain_energy_map",
      "place_and_mate_component",
      "mate_coaxial_or_coplanar_faces",
      "audit_assembly_kinematics_and_clashes",
      "run_brep_dfm_and_tolanalyst_com_audit",
      "run_inprocess_preflight_audit",
      "export_and_package_live_outputs",
      "sw_get_client_capabilities",
      "sw_create_drawing_views_and_bom",
      "sw_cast_rays",
      "sw_run_motion_study",
      "sw_dimxpert_auto_dimension_and_audit",
      "sw_run_sustainability_audit",
      "sw_run_cosmos_thermal_native",
      "sw_run_cosmos_nonlinear_native",
      "sw_run_cosmos_topology_native",
      "sw_run_flow_simulation_cfd",
      "sw_list_open_documents",
      "sw_activate_doc",
      "sw_close_doc",
      "sw_inspect_project_assembly_tree",
      "sw_create_exploded_view",
      "sw_pack_and_go_assembly",
  )
  helper_fns = (
      [k for k in helper_names if k in host_globals]
      if sw_app is not None
      else list(helper_names)
  )
  q_str = str(cfg.get("query") or "").strip().lower()
  matched_docs = {}
  if q_str:
    for fn_name in sorted(set(toolkit_fns + helper_fns)):
      obj = host_globals.get(fn_name)
      if obj is None:
        continue
      doc_txt = str(getattr(obj, "__doc__", "") or "").strip()
      if q_str in fn_name.lower() or q_str in doc_txt.lower():
        try:
          sig_str = f"{fn_name}{_insp.signature(obj)}"
        except Exception:
          sig_str = f"{fn_name}(...)"
        first_line = doc_txt.splitlines()[0] if doc_txt else ""
        matched_docs[fn_name] = {
            "signature": sig_str,
            "summary": first_line[:180],
        }
        if len(matched_docs) >= 18:
          break
  client_caps = None
  if "sw_get_client_capabilities" in host_globals:
    try:
      _caps_sw_app = sw_app if (_si_time.monotonic() - _si_t0) < 12.0 else None
      _call_client_caps_bounded = host_globals["_call_client_caps_bounded"]
      client_caps = _call_client_caps_bounded(
          sw_app=_caps_sw_app,
          probe_flexnet=bool(
              q_str in ("license", "flexnet", "capabilities", "entitlement")
          ),
          auto_load_simulation=False,
          include_api_docs_catalog=bool(
              q_str in ("api", "docs", "books", "catalog", "capabilities")
          ),
      )
    except Exception as _cap_e:
      client_caps = {"warning": str(_cap_e)}
  host_globals["result"] = {
      "sw_process_running": bool(sw_app is not None),
      "active_doc": doc_info,
      "open_documents": open_docs_info,
      "project_assembly_tree": proj_tree,
      "preloaded_sw_toolkit_count": len(toolkit_fns),
      "preloaded_runtime_helpers": helper_fns,
      "query_matches": matched_docs,
      "client_capabilities": client_caps,
  }
