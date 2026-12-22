"""SolidWorks `sw_inspect_brep_and_dfm` COM execution script.

Rendered by
`sw_stateful_tools.SolidWorksStatefulSession.sw_inspect_brep_and_dfm`
via `script_loader.render_python_script(..., pass_globals=True)`.
"""

# pylint: disable=broad-exception-caught

import math as _math_sw
import os
from typing import Any


def main(cfg: dict[str, Any], host_globals: dict[str, Any]) -> None:
  """Runs live B-Rep metrology, bore continuity, interference, and DFM audit."""
  out_dir = str(cfg.get("remote_session_dir") or "")
  host_globals["OUT_DIR"] = out_dir
  host_globals["SESSION_DIR"] = out_dir
  os.makedirs(out_dir, exist_ok=True)

  def _sf(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
      return default
    try:
      _f = float(val)
      return _f if _math_sw.isfinite(_f) else default
    except (TypeError, ValueError, OverflowError):
      return default

  sw_app: Any = host_globals.get("sw_app")
  doc = sw_app.ActiveDoc
  if doc is None:
    raise RuntimeError("No active SolidWorks document to inspect.")

  comp_flt = str(cfg.get("component_name") or "").strip()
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
  mass_info = host_globals["sw_inspect_mass_and_inertia"](doc) or {}
  bbox_info = host_globals["sw_get_exact_bounding_box"](doc) or {}
  cyl_info = host_globals["sw_inspect_cylindrical_bores_and_holes"](
      doc, component_name=comp_flt
  )
  if isinstance(cyl_info, dict):
    for _ck, _cv in list(cyl_info.items()):
      if isinstance(_cv, list) and len(_cv) > 16:
        cyl_info[_ck + "_total_count"] = len(_cv)
        cyl_info[_ck] = _cv[:16]
  bore_continuity_audit = host_globals["_audit_cylindrical_bores_detailed"](
      doc, component_name=comp_flt
  )

  env_str = str(cfg.get("envelope_max_mm") or "").strip()
  env_tuple = None
  envelope_check: dict[str, Any] = {"checked": False, "within_envelope": True}
  if env_str:
    try:
      lim_raw = [_sf(x.strip(), 0.0) for x in env_str.split(",") if x.strip()]
      if len(lim_raw) == 3:
        env_tuple = tuple(lim_raw)
      lim = sorted(lim_raw)
      actual = sorted([
          _sf(bbox_info.get("dx_mm"), 0.0),
          _sf(bbox_info.get("dy_mm"), 0.0),
          _sf(bbox_info.get("dz_mm"), 0.0),
      ])
      if len(lim) == 3 and len(actual) == 3:
        diffs = [round(actual[i] - lim[i], 3) for i in range(3)]
        envelope_check = {
            "checked": True,
            "sorted_limit_mm": lim,
            "sorted_actual_mm": actual,
            "excess_mm": diffs,
            "within_envelope": all(d <= 0.25 for d in diffs),
        }
    except Exception as e:
      envelope_check["error"] = str(e)

  min_fillet_radius_mm = cfg.get("min_fillet_radius_mm", 0.0)
  min_r_arg = (
      _sf(min_fillet_radius_mm, 0.0)
      if _sf(min_fillet_radius_mm, 0.0) > 0.0
      else None
  )
  dfm_info = host_globals["run_inprocess_preflight_audit"](
      doc,
      min_fillet_radius_mm=min_r_arg,
      envelope_max_mm=env_tuple,
  )
  if isinstance(dfm_info, dict) and bore_continuity_audit.get(
      "obstructed_or_bisected_bores"
  ):
    dfm_info["passed"] = False
    issues_list = list(dfm_info.get("issues", []))
    for ob in bore_continuity_audit["obstructed_or_bisected_bores"]:
      issues_list.append(
          ob.get(
              "remediation",
              "Obstructed or bisected cylindrical bore detected.",
          )
      )
    dfm_info["issues"] = issues_list

  asm_interference = None
  asm_kinematics = None
  section_props = None
  dtype = 1
  try:
    dt_fn = doc.GetType
    dtype = int(dt_fn() if callable(dt_fn) else dt_fn)
    if dtype == 2:
      asm_interference = host_globals["sw_check_interference_matrix"](
          asm_doc=doc, sw_app=sw_app
      )
      audit_asm_kin = host_globals.get("audit_assembly_kinematics_and_clashes")
      if audit_asm_kin is not None:
        asm_kinematics = audit_asm_kin(doc)
  except Exception as _asm_err:
    asm_interference = {"error": str(_asm_err)}
  try:
    p_faces = host_globals["query_brep_entities"](
        doc, kind="face", surface_type="plane", component_name=comp_flt
    )
    if p_faces:
      largest_pf = max(
          p_faces,
          key=lambda f: _sf(
              f.get("area_mm2") if hasattr(f, "get") else 0.0, 0.0
          ),
      )
      section_props = host_globals["sw_get_section_properties"](
          doc, face_objects=[largest_pf]
      )
  except Exception:
    pass

  bs_info = dfm_info.get("brep_state", {}) if isinstance(dfm_info, dict) else {}
  sw_list_open_documents = host_globals.get("sw_list_open_documents")
  host_globals["result"] = {
      "doc_type": "assembly" if dtype == 2 else "part",
      "component_filter": comp_flt,
      "open_documents": (
          sw_list_open_documents(sw_app=sw_app)
          if sw_list_open_documents is not None
          else None
      ),
      "solid_body_count": bs_info.get(
          "solid_body_count", bs_info.get("body_count", 0)
      ),
      "feature_tree_audit": ft_audit,
      "mass_and_inertia": mass_info,
      "bounding_box": bbox_info,
      "envelope_check": envelope_check,
      "cylindrical_bores_and_holes": cyl_info,
      "bore_continuity_audit": bore_continuity_audit,
      "dfm_preflight_audit": dfm_info,
      "section_properties": section_props,
      "assembly_interference": asm_interference,
      "assembly_kinematics": asm_kinematics,
  }
