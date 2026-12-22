"""SolidWorks `sw_run_cosmos_fea` multi-physics COSMOSWorks / Flow COM script.

Rendered by `sw_stateful_tools.SolidWorksStatefulSession.sw_run_cosmos_fea` via
`script_loader.render_python_script(..., pass_globals=True)`.
"""

# pylint: disable=broad-exception-caught,g-long-ternary,import-outside-toplevel,protected-access

import base64 as _b64_sub
import json as _json
import math as _math_sw
import os
import time
from typing import Any


def main(cfg: dict[str, Any], host_globals: dict[str, Any]) -> None:
  """Executes requested COSMOSWorks / Flow Simulation study(s) on active doc."""

  def _sf(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
      return default
    try:
      _f = float(val)
      return _f if _math_sw.isfinite(_f) else default
    except (TypeError, ValueError, OverflowError):
      return default

  out_dir = str(cfg.get("remote_session_dir") or "")
  host_globals["OUT_DIR"] = out_dir
  host_globals["SESSION_DIR"] = out_dir
  host_globals["STRICT_REAL_SOLVE"] = True
  host_globals["STAGE3_STRICT_REAL_SOLVE"] = True
  os.makedirs(out_dir, exist_ok=True)

  sw_app: Any = host_globals.get("sw_app")
  doc = sw_app.ActiveDoc
  if doc is None:
    raise RuntimeError("No active SolidWorks document for COSMOSWorks FEA.")

  restraint_spec_json = str(cfg.get("restraint_spec_json") or "")
  load_spec_json_str = str(cfg.get("load_spec_json_str") or "")
  el_sizes_str = str(cfg.get("el_sizes_str") or "")
  mat_default = str(cfg.get("mat_default") or "")
  study_name = str(cfg.get("study_name") or "")
  study_type = str(cfg.get("study_type") or "")
  delta_t_celsius = cfg.get("delta_t_celsius", 0.0)
  num_modes = int(cfg.get("num_modes", 5))
  cat_sy_default = float(cfg.get("cat_sy_default", 0.0))

  rest_cfg = (
      _json.loads(restraint_spec_json) if restraint_spec_json.strip() else {}
  )
  load_cfg = (
      _json.loads(load_spec_json_str) if load_spec_json_str.strip() else {}
  )
  el_sizes = host_globals["_parse_mesh_sizes_mm"](el_sizes_str)
  if not el_sizes:
    el_sizes = list(
        host_globals["compute_characteristic_mesh_ladder"](doc, n_levels=2)
    )

  dt_fn = doc.GetType
  dtype = int(dt_fn() if callable(dt_fn) else dt_fn)
  ext_sfx = ".SLDASM" if dtype == 2 else ".SLDPRT"
  cur_p_fn = getattr(doc, "GetPathName", None)
  cur_p = str(cur_p_fn() if callable(cur_p_fn) else (cur_p_fn or "")).strip()
  part_path = (
      cur_p
      if (cur_p and os.path.exists(cur_p) and os.access(cur_p, os.W_OK))
      else os.path.join(
          out_dir,
          os.path.basename(cur_p) if cur_p else ("submission" + ext_sfx),
      )
  )
  mat_name = str(load_cfg.get("material_name") or mat_default)
  try:
    if (
        cur_p
        and os.path.exists(part_path)
        and os.path.normcase(os.path.abspath(cur_p))
        == os.path.normcase(os.path.abspath(part_path))
    ):
      doc.Save3(5 if dtype == 2 else 1, 0, 0)
    else:
      host_globals["sw_save_doc"](part_path, doc=doc, sw_app=sw_app)
  except Exception:
    pass

  def _unwrap_face_item(f_it: Any) -> Any:
    if isinstance(f_it, dict):
      return (
          f_it.get("entity")
          if f_it.get("entity") is not None
          else f_it.get("sw_obj")
      )
    return f_it

  def _face_world_box_m(fo: Any) -> list[Any]:
    d = getattr(fo, "__dict__", None)
    if isinstance(d, dict):
      cb = d.get("_cached_face_box_m") or d.get("_gemcad_world_box_m")
      if cb is not None and len(cb) >= 6:
        return list(cb)
    return list(fo.GetBox())

  def _filter_by_coord_bounds(f_list: Any, s_dict: dict[str, Any]) -> list[Any]:
    unwrapped = [
        u for u in (_unwrap_face_item(f_it) for f_it in f_list) if u is not None
    ]
    if not any(
        k in s_dict
        for k in (
            "x_min_mm",
            "x_max_mm",
            "y_min_mm",
            "y_max_mm",
            "z_min_mm",
            "z_max_mm",
        )
    ):
      return unwrapped
    out_f = []
    for fo in unwrapped:
      try:
        bx = _face_world_box_m(fo)
        cx = 0.5 * (float(bx[0]) + float(bx[3])) * 1000.0
        cy = 0.5 * (float(bx[1]) + float(bx[4])) * 1000.0
        cz = 0.5 * (float(bx[2]) + float(bx[5])) * 1000.0
        if (
            s_dict.get("x_min_mm") is not None
            and cx < float(s_dict["x_min_mm"]) - 0.5
        ):
          continue
        if (
            s_dict.get("x_max_mm") is not None
            and cx > float(s_dict["x_max_mm"]) + 0.5
        ):
          continue
        if (
            s_dict.get("y_min_mm") is not None
            and cy < float(s_dict["y_min_mm"]) - 0.5
        ):
          continue
        if (
            s_dict.get("y_max_mm") is not None
            and cy > float(s_dict["y_max_mm"]) + 0.5
        ):
          continue
        if (
            s_dict.get("z_min_mm") is not None
            and cz < float(s_dict["z_min_mm"]) - 0.5
        ):
          continue
        if (
            s_dict.get("z_max_mm") is not None
            and cz > float(s_dict["z_max_mm"]) + 0.5
        ):
          continue
        out_f.append(fo)
      except Exception:
        pass
    return out_f

  query_brep_entities = host_globals["query_brep_entities"]

  def _select_faces_from_spec(
      spec_dict: Any, default_axis: str = "X", default_target: str = "min"
  ) -> list[Any]:
    if not isinstance(spec_dict, dict):
      return []
    comp_flt = str(spec_dict.get("component_name") or "").strip()
    q_kwargs: dict[str, Any] = {}
    for k in (
        "surface_type",
        "diameter_mm",
        "normal_vec",
        "center_mm",
        "bbox_mm",
    ):
      if k in spec_dict and spec_dict[k] is not None:
        q_kwargs[k] = spec_dict[k]
    if "surface_type" not in q_kwargs and spec_dict.get("type"):
      q_kwargs["surface_type"] = spec_dict["type"]
    if "diameter_mm" not in q_kwargs and spec_dict.get("radius_mm") is not None:
      q_kwargs["diameter_mm"] = 2.0 * float(spec_dict["radius_mm"])
    if q_kwargs:
      if "tol_mm" in spec_dict and spec_dict["tol_mm"] is not None:
        q_kwargs["tol_mm"] = spec_dict["tol_mm"]
      if comp_flt:
        q_kwargs["component_name"] = comp_flt
      matched = query_brep_entities(doc, kind="face", **q_kwargs)
      if matched:
        ents = [
            u for u in (_unwrap_face_item(m) for m in matched) if u is not None
        ]
        filtered = _filter_by_coord_bounds(ents, spec_dict)
        return filtered if filtered else ents

    ax_name = str(spec_dict.get("axis", default_axis)).strip().upper()
    tgt_mode = str(spec_dict.get("target", default_target)).strip().lower()
    ax_idx = 0 if ax_name == "X" else (1 if ax_name == "Y" else 2)
    all_f_raw = query_brep_entities(
        doc, kind="face", surface_type="plane", component_name=comp_flt
    )
    if not all_f_raw:
      all_f_raw = query_brep_entities(doc, kind="face", component_name=comp_flt)
    if not all_f_raw:
      return []
    cand_objs = _filter_by_coord_bounds(all_f_raw, spec_dict)
    if not cand_objs:
      cand_objs = [
          u for u in (_unwrap_face_item(m) for m in all_f_raw) if u is not None
      ]
    scored_faces = []
    for f_obj in cand_objs:
      try:
        bx = _face_world_box_m(f_obj)
        cx_mm = 0.5 * (float(bx[0]) + float(bx[3])) * 1000.0
        cy_mm = 0.5 * (float(bx[1]) + float(bx[4])) * 1000.0
        cz_mm = 0.5 * (float(bx[2]) + float(bx[5])) * 1000.0
        c_mm = [cx_mm, cy_mm, cz_mm]
        area_mm2 = float(f_obj.GetArea()) * 1e6
        scored_faces.append((c_mm[ax_idx], area_mm2, f_obj))
      except Exception:
        pass
    if not scored_faces:
      return [cand_objs[0]] if cand_objs else []
    if tgt_mode == "min":
      best = min(scored_faces, key=lambda t: (round(t[0], 1), -t[1]))
    else:
      best = max(scored_faces, key=lambda t: (round(t[0], 1), t[1]))
    coplanar = [t[2] for t in scored_faces if abs(t[0] - best[0]) <= 0.5]
    return coplanar if coplanar else [best[2]]

  def _all_doc_solid_bodies() -> list[Any]:
    iter_bodies_w = host_globals.get("_iter_doc_solid_bodies_and_world")
    if iter_bodies_w is not None:
      return [
          o_b for o_b, _, _, _ in iter_bodies_w(doc, include_world_copy=False)
      ]
    sw_full_toolkit = host_globals.get("sw_full_toolkit")
    if sw_full_toolkit is not None and hasattr(
        sw_full_toolkit, "_iter_doc_solid_bodies"
    ):
      return [
          o_b
          for o_b, _, _, _ in sw_full_toolkit._iter_doc_solid_bodies(
              doc, include_world_copy=False
          )
      ]
    return list(getattr(doc, "GetBodies2", lambda *_: [])(0, False) or [])

  r_faces = _select_faces_from_spec(
      rest_cfg, default_axis="X", default_target="min"
  )
  f_faces = _select_faces_from_spec(
      load_cfg, default_axis="X", default_target="max"
  )
  slider_faces = []
  if isinstance(rest_cfg.get("slider_spec"), dict):
    slider_faces = _select_faces_from_spec(
        rest_cfg["slider_spec"], default_axis="X", default_target="max"
    )
  elif rest_cfg.get("slider_axis"):
    slider_faces = _select_faces_from_spec(
        {
            "axis": rest_cfg.get("slider_axis"),
            "target": rest_cfg.get("slider_target", "min"),
        },
        default_axis="Z",
        default_target="min",
    )

  fx = _sf(load_cfg.get("fx_n"), 0.0)
  fy = _sf(load_cfg.get("fy_n"), 0.0)
  fz = _sf(load_cfg.get("fz_n"), 0.0)
  f_vec = load_cfg.get("force_vector_n")
  if not f_vec and (fx != 0.0 or fy != 0.0 or fz != 0.0):
    f_vec = [fx, fy, fz]
  f_mag = _sf(load_cfg.get("force_n"), 0.0)
  if f_mag <= 0.0 and f_vec:
    f_mag = (
        _sf(f_vec[0]) ** 2 + _sf(f_vec[1]) ** 2 + _sf(f_vec[2]) ** 2
    ) ** 0.5

  f_axis_str = str(load_cfg.get("force_axis") or "").strip()
  if not f_axis_str:
    if abs(fx) >= abs(fy) and abs(fx) >= abs(fz) and abs(fx) > 0:
      f_axis_str = "+X" if fx > 0 else "-X"
    elif abs(fy) >= abs(fx) and abs(fy) >= abs(fz) and abs(fy) > 0:
      f_axis_str = "+Y" if fy > 0 else "-Y"
    elif abs(fz) > 0:
      f_axis_str = "+Z" if fz > 0 else "-Z"
    else:
      f_axis_str = "-Z"
  dt_val = (
      _sf(delta_t_celsius, 0.0)
      if abs(_sf(delta_t_celsius, 0.0)) > 1e-6
      else (
          _sf(load_cfg.get("delta_t_celsius"), 0.0)
          if load_cfg.get("delta_t_celsius") is not None
          else None
      )
  )
  req_stype = study_type.strip().lower()
  n_modes_req = int(num_modes)
  cat_sy = float(cat_sy_default)

  result: dict[str, Any] = {
      "study_name": study_name,
      "study_type": req_stype,
      "doc_type": "assembly" if dtype == 2 else "part",
      "catalog_yield_strength_mpa": cat_sy,
      "saved_part_path": part_path,
  }

  if req_stype in ("static", "cte", "structural", "all"):
    _run_pure_and_cte = (
        req_stype == "all" and dt_val is not None and abs(float(dt_val)) > 1e-6
    )
    run_native_cosmos_static_or_cte = host_globals[
        "run_native_cosmos_static_or_cte"
    ]
    st_rec = run_native_cosmos_static_or_cte(
        doc=doc,
        part_path=part_path,
        study_name=study_name,
        mat_name=mat_name,
        restraint_faces=r_faces,
        mesh_sizes_mm=el_sizes,
        force_faces=f_faces,
        force_n=f_mag,
        temp_faces=(
            None
            if _run_pure_and_cte
            else (
                (_all_doc_solid_bodies() or (r_faces + f_faces))
                if dt_val is not None
                else None
            )
        ),
        delta_t_celsius=None if _run_pure_and_cte else dt_val,
        uniform_body_temperature=True,
        force_axis=f_axis_str,
        force_vector_n=f_vec,
        restraint_type=rest_cfg.get("restraint_type", "fixed"),
        slider_faces=slider_faces,
        pressure_mpa=float(load_cfg.get("pressure_mpa", 0.0)),
        torque_nm=float(load_cfg.get("torque_nm", 0.0)),
        moment_arm_mm=float(load_cfg.get("moment_arm_mm", 45.0)),
        preserve_existing_studies=True,
    )
    conv_log = st_rec.get("convergence_log") or []
    vm_mpa = float(
        st_rec.get("von_mises_max_MPa")
        or st_rec.get("results_min_max", {}).get("von_mises_max_MPa", 0.0)
    )
    disp_mm = float(
        st_rec.get("ures_max_mm")
        or st_rec.get("results_min_max", {}).get("ures_max_mm", 0.0)
    )
    drift_pct = float(st_rec.get("mesh_drift_pct", 0.0))
    if len(conv_log) >= 2 and vm_mpa > 1e-6 and drift_pct == 0.0:
      s0 = float(conv_log[-2].get("von_mises_max_MPa", vm_mpa))
      s1 = float(conv_log[-1].get("von_mises_max_MPa", vm_mpa))
      drift_pct = round(abs(s1 - s0) / max(s1, 1e-6) * 100.0, 2)
    fos_val = (
        round(cat_sy / vm_mpa, 3) if (cat_sy > 0 and vm_mpa > 1e-6) else 0.0
    )
    result.update({
        "solver_status": st_rec.get("solver_status", "SOLVED"),
        "von_mises_max_mpa": vm_mpa,
        "disp_max_mm": disp_mm,
        "fos_min": fos_val,
        "mesh_convergence_drift_pct": drift_pct,
        "node_count": st_rec.get("node_count", 0),
        "element_count": st_rec.get("element_count", 0),
        "h_refinement_passes": conv_log,
        "force_n": f_mag,
        "force_axis": f_axis_str,
    })
    if st_rec.get("cwr_out_report") is not None:
      result["cwr_out_report"] = st_rec.get("cwr_out_report")
    if st_rec.get("reaction_force_n") is not None:
      result["reaction_force_n"] = st_rec.get("reaction_force_n")
    if _run_pure_and_cte:
      _cte_sname = (
          "Coupled_ThermoStructural_Study"
          if "3Axis" in study_name
          else f"{study_name}_CTE"
      )
      cte_rec = run_native_cosmos_static_or_cte(
          doc=doc,
          part_path=part_path,
          study_name=_cte_sname,
          mat_name=mat_name,
          restraint_faces=r_faces,
          mesh_sizes_mm=el_sizes,
          force_faces=f_faces,
          force_n=f_mag,
          temp_faces=_all_doc_solid_bodies() or (r_faces + f_faces),
          delta_t_celsius=dt_val,
          uniform_body_temperature=True,
          force_axis=f_axis_str,
          force_vector_n=f_vec,
          restraint_type=rest_cfg.get("restraint_type", "fixed"),
          slider_faces=slider_faces,
          pressure_mpa=float(load_cfg.get("pressure_mpa", 0.0)),
          torque_nm=float(load_cfg.get("torque_nm", 0.0)),
          moment_arm_mm=float(load_cfg.get("moment_arm_mm", 45.0)),
          preserve_existing_studies=True,
      )
      result["cte_study"] = cte_rec
      result["cte_von_mises_max_mpa"] = float(
          cte_rec.get("von_mises_max_MPa") or 0.0
      )
      result["cte_disp_max_mm"] = float(cte_rec.get("ures_max_mm") or 0.0)

  if req_stype in ("buckling", "all"):
    _bk_sname = (
        (
            "Linear_Buckling_Study"
            if "3Axis" in study_name
            else f"{study_name}_Buckling"
        )
        if req_stype == "all"
        else study_name
    )
    bk_rec = host_globals["run_native_cosmos_buckling"](
        doc=doc,
        part_path=part_path,
        study_name=_bk_sname,
        mat_name=mat_name,
        restraint_faces=r_faces,
        force_faces=f_faces,
        force_n=f_mag,
        force_axis=f_axis_str,
        force_vector_n=f_vec,
        mesh_size_mm=el_sizes[-1],
        num_modes=max(1, n_modes_req),
        preserve_existing_studies=True,
    )
    result["buckling_blf"] = float(bk_rec.get("buckling_blf", 0.0))
    result["buckling_study"] = bk_rec
    if "solver_status" not in result:
      result["solver_status"] = bk_rec.get("solver_status", "SOLVED")
      result["node_count"] = bk_rec.get("node_count", 0)
      result["element_count"] = bk_rec.get("element_count", 0)

  if req_stype in ("modal", "frequency", "all"):
    _md_sname = (
        (
            "Modal_Frequency_Study"
            if "3Axis" in study_name
            else f"{study_name}_Modal"
        )
        if req_stype == "all"
        else study_name
    )
    md_rec = host_globals["run_native_cosmos_modal_frequency"](
        doc=doc,
        part_path=part_path,
        study_name=_md_sname,
        mat_name=mat_name,
        restraint_faces=r_faces,
        mesh_size_mm=el_sizes[-1],
        num_modes=max(1, n_modes_req),
        preserve_existing_studies=True,
    )
    result["f1_hz"] = float(md_rec.get("f1_hz", 0.0))
    result["resonant_frequencies_hz"] = md_rec.get("results_min_max", {}).get(
        "resonant_frequencies_hz", []
    )
    result["modal_study"] = md_rec
    if "solver_status" not in result:
      result["solver_status"] = md_rec.get("solver_status", "SOLVED")
      result["node_count"] = md_rec.get("node_count", 0)
      result["element_count"] = md_rec.get("element_count", 0)

  if req_stype == "thermal" or (
      req_stype == "all"
      and float(
          load_cfg.get("heat_power_w")
          or load_cfg.get("power_w")
          or load_cfg.get("q_watts")
          or 0.0
      )
      > 0.0
  ):
    heat_w = float(
        load_cfg.get("heat_power_w")
        or load_cfg.get("power_w")
        or load_cfg.get("q_watts")
        or 0.0
    )
    h_conv = float(
        load_cfg.get("h_conv_w_m2k") or load_cfg.get("h_conv") or 0.0
    )
    t_amb = float(
        load_cfg.get("t_amb_c")
        or load_cfg.get("ambient_temp_c")
        or load_cfg.get("t_ambient_c")
        or 25.0
    )
    fixed_t_c = load_cfg.get("fixed_temp_c")
    fixed_t_fcs = []
    if isinstance(load_cfg.get("fixed_temp_spec"), dict):
      fixed_t_fcs = _select_faces_from_spec(
          load_cfg["fixed_temp_spec"], default_axis="Z", default_target="min"
      )
    elif fixed_t_c is not None and rest_cfg and r_faces:
      fixed_t_fcs = list(r_faces)
    conv_fcs = []
    _rest_is_conv = str(
        rest_cfg.get("bc_type") or rest_cfg.get("thermal_role") or ""
    ).strip().lower() in ("convection", "conv") or bool(
        load_cfg.get("conv_from_restraint")
    )
    if isinstance(load_cfg.get("conv_spec"), dict):
      conv_fcs = _select_faces_from_spec(
          load_cfg["conv_spec"], default_axis="Y", default_target="max"
      )
    elif _rest_is_conv and r_faces and not fixed_t_fcs:
      conv_fcs = list(r_faces)
    elif float(h_conv) > 0.0:
      _all_fc_objs = [
          u
          for u in (
              _unwrap_face_item(m)
              for m in query_brep_entities(doc, kind="face")
          )
          if u is not None
      ]

      def _fbox_key(fc_item: Any) -> Any:
        try:
          return tuple(
              round(float(v), 6) for v in _face_world_box_m(fc_item)[:6]
          )
        except Exception:
          return id(fc_item)

      _excl_keys = {
          _fbox_key(x)
          for x in (f_faces or []) + (fixed_t_fcs or [])
          if x is not None
      }
      conv_fcs = [
          fc
          for fc in _all_fc_objs
          if fc is not None and _fbox_key(fc) not in _excl_keys
      ]
      if not conv_fcs and r_faces and not fixed_t_fcs:
        conv_fcs = list(r_faces)
    _th_sname = f"{study_name}_Thermal" if req_stype == "all" else study_name
    th_passes = []
    th_rec: dict[str, Any] = {}
    sw_run_cosmos_thermal_native = host_globals["sw_run_cosmos_thermal_native"]
    for _h_el in el_sizes:
      th_rec = sw_run_cosmos_thermal_native(
          heat_faces_mm=f_faces,
          heat_power_w=heat_w,
          conv_faces_mm=conv_fcs,
          h_conv_w_m2k=h_conv,
          t_amb_c=t_amb,
          fixed_temp_faces_mm=fixed_t_fcs,
          fixed_temp_c=float(fixed_t_c) if fixed_t_c is not None else None,
          elem_size_mm=float(_h_el),
          material_name=mat_name,
          study_name=_th_sname,
          part_path=part_path,
          doc=doc,
          sw_app=sw_app,
      )
      th_passes.append({
          "h_mm": float(_h_el),
          "nodes": int(th_rec.get("node_count") or 0),
          "elements": int(th_rec.get("element_count") or 0),
          "run_rc": th_rec.get("run_rc"),
          "t_min_c": th_rec.get("min_temp_c"),
          "t_max_c": th_rec.get("max_temp_c"),
      })
      if not th_rec.get("fea_solved"):
        break
    th_rec["convergence_log"] = th_passes
    if th_rec.get("fea_solved"):
      t_max_v = float(
          th_rec.get("t_max_c")
          if th_rec.get("t_max_c") is not None
          else th_rec.get("max_temp_c", 0.0)
      )
      t_min_v = float(
          th_rec.get("t_min_c")
          if th_rec.get("t_min_c") is not None
          else th_rec.get("min_temp_c", 0.0)
      )
    else:
      t_max_v = None
      t_min_v = None
    result["t_max_c"] = t_max_v
    result["t_min_c"] = t_min_v
    result["delta_t_rise_c"] = (
        round(t_max_v - t_amb, 3)
        if (th_rec.get("fea_solved") and t_max_v is not None)
        else None
    )
    result["thermal_resistance_k_per_w"] = (
        round((t_max_v - t_amb) / max(heat_w, 1e-6), 5)
        if (th_rec.get("fea_solved") and t_max_v is not None and heat_w > 0)
        else None
    )
    result["solver_backend"] = th_rec.get(
        "solver_backend", "native_cosmosworks"
    )
    result["h_refinement_passes"] = th_passes
    if th_rec.get("active_plot_name"):
      result["active_plot_name"] = th_rec["active_plot_name"]
    if th_rec.get("t_max_node_xyz_mm") is not None:
      result["t_max_node_xyz_mm"] = th_rec["t_max_node_xyz_mm"]
    if th_rec.get("t_min_node_xyz_mm") is not None:
      result["t_min_node_xyz_mm"] = th_rec["t_min_node_xyz_mm"]
    if th_rec.get("study_created") is not None:
      result["study_created"] = bool(th_rec.get("study_created"))
    if th_rec.get("missing_solver_binaries"):
      result["missing_solver_binaries"] = list(
          th_rec.get("missing_solver_binaries")
      )
    if th_rec.get("msi_remediation"):
      result["msi_remediation"] = th_rec["msi_remediation"]
    if th_rec.get("msi_feature_audit"):
      result["msi_feature_audit"] = th_rec["msi_feature_audit"]
    if th_rec.get("cwr_out_report") is not None:
      result["cwr_out_report"] = th_rec.get("cwr_out_report")
    if th_rec.get("bc_applied"):
      result["bc_applied"] = th_rec.get("bc_applied")
    if th_rec.get("error"):
      result["error"] = th_rec["error"]
    result["thermal_study"] = th_rec
    if th_rec.get("fea_solved"):
      _cs_lst = host_globals.setdefault("_LAST_CAE_STUDIES", [])
      _cs_lst[:] = [
          s
          for s in _cs_lst
          if str((s or {}).get("study_name") or "") != str(_th_sname)
      ]
      _cs_lst.append(th_rec)
    if "solver_status" not in result:
      _th_backend = str(th_rec.get("solver_backend") or "")
      if th_rec.get("fea_solved"):
        result["solver_status"] = "SOLVED"
      elif _th_backend.startswith("missing_client_solver_msi"):
        result["solver_status"] = "UNAVAILABLE_SOLVER_MSI"
      elif _th_backend.startswith("unlicensed_"):
        result["solver_status"] = "UNLICENSED"
      else:
        result["solver_status"] = "FAILED"
      result["node_count"] = th_rec.get("node_count", 0)
      result["element_count"] = th_rec.get("element_count", 0)

  if req_stype in ("nonlinear", "nonlinear_static"):
    _ax_map_nl = {
        "+X": [f_mag, 0.0, 0.0],
        "-X": [-f_mag, 0.0, 0.0],
        "+Y": [0.0, f_mag, 0.0],
        "-Y": [0.0, -f_mag, 0.0],
        "+Z": [0.0, 0.0, f_mag],
        "-Z": [0.0, 0.0, -f_mag],
    }
    nl_fvec = (
        list(f_vec)
        if (f_vec and len(f_vec) >= 3)
        else _ax_map_nl.get(f_axis_str.upper(), [0.0, 0.0, -f_mag])
    )
    nl_end_t = float(load_cfg.get("end_time_s", 1.0))
    nl_dt_step = float(load_cfg.get("fixed_time_increment_s", 0.25))
    nl_large_disp = bool(load_cfg.get("large_displacement", True))
    nl_rec = host_globals["sw_run_cosmos_nonlinear_native"](
        fix_faces_mm=r_faces,
        load_faces_mm=f_faces,
        force_vector_n=nl_fvec,
        elem_size_mm=float(el_sizes[-1]),
        end_time_s=nl_end_t,
        fixed_time_increment_s=nl_dt_step,
        large_displacement=nl_large_disp,
        material_name=mat_name,
        study_name=study_name,
        part_path=part_path,
        doc=doc,
        sw_app=sw_app,
    )
    nl_vm = float(
        nl_rec.get("von_mises_max_MPa")
        or nl_rec.get("von_mises_max_mpa")
        or nl_rec.get("von_mises_mpa")
        or 0.0
    )
    nl_disp = float(
        nl_rec.get("ures_max_mm")
        or nl_rec.get("disp_max_mm")
        or nl_rec.get("disp_mm")
        or 0.0
    )
    nl_fos = round(cat_sy / nl_vm, 3) if (cat_sy > 0 and nl_vm > 1e-6) else 0.0
    result.update({
        "solver_status": "SOLVED" if nl_rec.get("fea_solved") else "FAILED",
        "solver_backend": nl_rec.get("solver_backend", "native_cosmosworks"),
        "von_mises_max_mpa": nl_vm,
        "disp_max_mm": nl_disp,
        "fos_min": nl_fos,
        "node_count": nl_rec.get("node_count", 0),
        "element_count": nl_rec.get("element_count", 0),
        "large_displacement": nl_large_disp,
        "end_time_s": nl_end_t,
        "fixed_time_increment_s": nl_dt_step,
        "cwr_out_report": nl_rec.get("cwr_out_report"),
        "nonlinear_study": nl_rec,
    })
    if nl_rec.get("error"):
      result["error"] = nl_rec["error"]

  if req_stype in ("fluid", "cfd", "hydraulic"):
    _in_fcs = (
        _select_faces_from_spec(
            load_cfg["inlet_spec"], default_axis="X", default_target="min"
        )
        if isinstance(load_cfg.get("inlet_spec"), dict)
        else (
            list(r_faces)
            if rest_cfg and not load_cfg.get("auto_seal_open_ports", True)
            else []
        )
    )
    _out_fcs = (
        _select_faces_from_spec(
            load_cfg["outlet_spec"], default_axis="X", default_target="max"
        )
        if isinstance(load_cfg.get("outlet_spec"), dict)
        else []
    )
    _ht_fcs = (
        _select_faces_from_spec(
            load_cfg["heat_spec"], default_axis="Z", default_target="min"
        )
        if isinstance(load_cfg.get("heat_spec"), dict)
        else (
            list(f_faces)
            if isinstance(load_cfg, dict)
            and any(
                k in load_cfg
                for k in ("surface_type", "axis", "bbox_mm", "center_mm")
            )
            else []
        )
    )
    _fl_heat_w = float(
        load_cfg.get("heat_power_w")
        or load_cfg.get("power_w")
        or load_cfg.get("q_watts")
        or 0.0
    )
    _fl_lpm = load_cfg.get("volume_flow_lpm")
    _fl_mdot = load_cfg.get("mass_flow_kg_s")
    _fl_vel = load_cfg.get("inlet_velocity_m_s")
    _fl_tin = float(
        load_cfg.get("inlet_temp_c")
        or load_cfg.get("t_in_c")
        or load_cfg.get("t_amb_c")
        or 35.0
    )
    _fl_pout = float(load_cfg.get("outlet_pressure_pa", 101325.0))
    _fl_run = bool(load_cfg.get("run_solver", True))
    fl_rec = host_globals["sw_run_flow_simulation_cfd"](
        study_name=study_name,
        fluid_name=str(load_cfg.get("fluid_name", "Water")),
        solid_material_name=mat_name,
        inlet_faces_mm=_in_fcs,
        outlet_faces_mm=_out_fcs,
        heat_faces_mm=_ht_fcs,
        volume_flow_lpm=float(_fl_lpm) if _fl_lpm is not None else 2.0,
        mass_flow_kg_s=float(_fl_mdot) if _fl_mdot is not None else None,
        inlet_velocity_m_s=float(_fl_vel) if _fl_vel is not None else None,
        inlet_temp_c=_fl_tin,
        outlet_pressure_pa=_fl_pout,
        heat_power_w=_fl_heat_w,
        auto_seal_open_ports=bool(load_cfg.get("auto_seal_open_ports", True)),
        cfd_config_name=str(load_cfg.get("cfd_config_name", "CFD_Sealed")),
        restore_default_config=bool(
            load_cfg.get("restore_default_config", True)
        ),
        run_solver=_fl_run,
        part_path=part_path,
        doc=doc,
        sw_app=sw_app,
    )
    result.update(fl_rec)
    if fl_rec.get("fea_solved"):
      result["solver_status"] = "SOLVED"
    elif fl_rec.get("available_on_client") or fl_rec.get("available"):
      result["solver_status"] = str(
          fl_rec.get("solver_status") or ("FAILED" if _fl_run else "AVAILABLE")
      )
    else:
      result["solver_status"] = "UNAVAILABLE_ADDIN"
    result["fluid_study"] = fl_rec

  if req_stype in ("topology", "strain_energy", "optimization"):
    _ax_map_tp = {
        "+X": [f_mag, 0.0, 0.0],
        "-X": [-f_mag, 0.0, 0.0],
        "+Y": [0.0, f_mag, 0.0],
        "-Y": [0.0, -f_mag, 0.0],
        "+Z": [0.0, 0.0, f_mag],
        "-Z": [0.0, 0.0, -f_mag],
    }
    tp_fvec = (
        list(f_vec)
        if (f_vec and len(f_vec) >= 3)
        else _ax_map_tp.get(f_axis_str.upper(), [0.0, 0.0, -f_mag])
    )
    tp_rec = host_globals["sw_run_cosmos_topology_native"](
        fix_faces_mm=r_faces,
        load_faces_mm=f_faces,
        force_vector_n=tp_fvec,
        mass_reduction_pct=float(load_cfg.get("mass_reduction_pct", 30.0)),
        elem_size_mm=float(el_sizes[-1]),
        max_iterations=int(load_cfg.get("max_iterations", 12)),
        run_solver=bool(load_cfg.get("run_solver", True)),
        material_name=mat_name,
        study_name=study_name,
        part_path=part_path,
        doc=doc,
        sw_app=sw_app,
    )
    result.update(tp_rec)
    result["topology_study"] = tp_rec

  _sub_study_pngs_b64: dict[str, str] = {}
  try:
    get_cosmosworks = host_globals.get("get_cosmosworks")
    capture_window_png_bytes = host_globals.get("capture_window_png_bytes")
    if (
        req_stype == "all"
        and get_cosmosworks is not None
        and capture_window_png_bytes is not None
    ):
      cw_get = host_globals["cw_get"]
      _u0 = host_globals["_u0"]
      _cw_study_count = host_globals.get("_cw_study_count")
      _activate_and_record_cosmos_plot = host_globals.get(
          "_activate_and_record_cosmos_plot"
      )
      sw_hwnd = host_globals.get("SW_HWND")
      _, _, _cw_all = get_cosmosworks()
      _cwa_all = getattr(_cw_all, "ActiveDoc", None)
      _cws_all = (
          getattr(_cwa_all, "StudyManager", None)
          if _cwa_all is not None
          else None
      )
      if _cws_all is not None:
        _cnt_all = (
            _cw_study_count(_cws_all)
            if _cw_study_count is not None
            else int(cw_get(_cws_all, "StudyCount") or 0)
        )
        for _idx_s in range(_cnt_all):
          _st_o = _u0(cw_get(_cws_all, "GetStudy", _idx_s))
          if _st_o is None:
            continue
          _st_nm = str(cw_get(_st_o, "Name") or f"study_{_idx_s}").strip()
          _st_res = cw_get(_st_o, "Results")
          if _st_res is None:
            continue
          _st_tp = int(cw_get(_st_o, "AnalysisType") or 0)
          _p_kind = (
              "thermal"
              if _st_tp == 3
              else (
                  "modal"
                  if _st_tp == 1
                  else ("buckling" if _st_tp == 2 else "stress")
              )
          )
          try:
            cw_get(_cws_all, "ActiveStudy", _idx_s)
          except Exception:
            pass
          if _activate_and_record_cosmos_plot is not None:
            _activate_and_record_cosmos_plot(_st_o, _st_res, plot_kind=_p_kind)
          try:
            doc.ShowNamedView2("*Isometric", 7)
            doc.ViewZoomtofit2()
            doc.GraphicsRedraw2()
            time.sleep(0.18)
            _raw_sub = capture_window_png_bytes(sw_hwnd)
            if _raw_sub and len(_raw_sub) > 8000:
              _sub_study_pngs_b64[_st_nm] = _b64_sub.b64encode(_raw_sub).decode(
                  "ascii"
              )
          except Exception:
            pass
  except Exception:
    pass
  try:
    ensure_active_cae_contour_visible = host_globals.get(
        "ensure_active_cae_contour_visible"
    )
    if ensure_active_cae_contour_visible is not None:
      if ensure_active_cae_contour_visible(doc):
        time.sleep(0.25)
  except Exception:
    pass
  result["sub_study_pngs_b64"] = _sub_study_pngs_b64
  result["cae_studies"] = list(host_globals.get("_LAST_CAE_STUDIES") or [])
  host_globals["result"] = result
