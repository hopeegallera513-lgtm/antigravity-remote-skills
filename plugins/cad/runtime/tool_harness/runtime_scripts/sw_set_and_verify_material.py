"""SolidWorks `sw_set_and_verify_material` COM execution script.

Rendered by
`sw_stateful_tools.SolidWorksStatefulSession.sw_set_and_verify_material`
via `script_loader.render_python_script(..., pass_globals=True)`.
"""

# pylint: disable=broad-exception-caught,import-outside-toplevel

import glob as _glob
import os
import re as _re_mat
from typing import Any
import xml.etree.ElementTree as ET


def main(cfg: dict[str, Any], host_globals: dict[str, Any]) -> None:
  """Applies material on active Part/Assembly and verifies density & catalog."""
  sw_app: Any = host_globals.get("sw_app")
  doc = sw_app.ActiveDoc
  if doc is None:
    raise RuntimeError(
        "No active SolidWorks document. Create or open a part or assembly"
        " first."
    )

  req_mat = str(cfg.get("material_name") or "").strip()
  cfg_name = str(cfg.get("config_name") or "").strip()
  comp_flt = str(cfg.get("component_name") or "").strip()
  mat_db = ""
  if "_resolve_default_mat_db" in host_globals:
    try:
      mat_db = str(host_globals["_resolve_default_mat_db"](sw_app) or "")
    except Exception:
      mat_db = ""
  if not mat_db and "_discover_sw_mat_db" in host_globals:
    try:
      mat_db = str(host_globals["_discover_sw_mat_db"](sw_app) or "")
    except Exception:
      mat_db = ""
  if not mat_db and "MAT_DB" in host_globals:
    mat_db = str(host_globals.get("MAT_DB") or "")
  if not mat_db or not os.path.exists(mat_db):
    for _mp in (
        (
            r"C:\Program"
            r" Files\SOLIDWORKS*\SOLIDWORKS\lang\english\sldmaterials\solidworks"
            r" materials.sldmat"
        ),
        (
            r"C:\Program Files\SOLIDWORKS"
            r" Corp\SOLIDWORKS*\lang\english\sldmaterials\solidworks"
            r" materials.sldmat"
        ),
    ):
      _hits = sorted(_glob.glob(_mp), reverse=True)
      if _hits:
        mat_db = _hits[0]
        break
  if not mat_db:
    mat_db = "solidworks materials.sldmat"

  alias_candidates = {
      "6061-t6": ["6061-T6 (SS)", "6061 Alloy"],
      "6061": ["6061-T6 (SS)", "6061 Alloy"],
      "7075-t6": ["7075-T6 (SN)", "7075-O (SS)"],
      "7075": ["7075-T6 (SN)", "7075-O (SS)"],
      "ti-6al-4v": [
          "Ti-6Al-4VSolution treated and aged (SS)",
          "Ti-6Al-4V Annealed",
          "Titanium Ti-6Al-4V",
      ],
      "ti64": [
          "Ti-6Al-4VSolution treated and aged (SS)",
          "Ti-6Al-4V Annealed",
          "Titanium Ti-6Al-4V",
      ],
      "ti6al4v": [
          "Ti-6Al-4VSolution treated and aged (SS)",
          "Ti-6Al-4V Annealed",
      ],
      "titanium": [
          "Ti-6Al-4VSolution treated and aged (SS)",
          "Ti-6Al-4V Annealed",
      ],
      "17-4ph": ["17-4PH", "AISI Type 304", "AISI 304"],
      "17-4 ph": ["17-4PH", "AISI Type 304", "AISI 304"],
      "4340": [
          "AISI 4340 Steel, normalized",
          "AISI 4340 Steel, annealed",
          "Alloy Steel",
      ],
      "aisi 4340": [
          "AISI 4340 Steel, normalized",
          "AISI 4340 Steel, annealed",
      ],
      "304": ["AISI 304", "AISI Type 304"],
      "c93200": ["SAE 660 Bearing Bronze", "Commercial Bronze", "Brass"],
      "bronze": ["SAE 660 Bearing Bronze", "Commercial Bronze", "Brass"],
      "bearing bronze": [
          "SAE 660 Bearing Bronze",
          "Commercial Bronze",
          "Brass",
      ],
      "copper": ["Copper", "Pure Copper"],
      "ofhc copper": ["Copper", "Pure Copper"],
      "c11000": ["Copper", "Pure Copper"],
      "fr-4": ["ABS PC", "ABS", "Epoxy, unfilled"],
      "fr4": ["ABS PC", "ABS", "Epoxy, unfilled"],
      "abs": ["ABS", "ABS PC"],
      "pc-abs": ["ABS PC", "ABS"],
  }

  key_lower = req_mat.lower()
  candidates = [req_mat]
  for k, cands in alias_candidates.items():
    if k in key_lower:
      candidates = cands + candidates
      break

  dt_fn = getattr(doc, "GetType", None)
  dtype_num = int(dt_fn() if callable(dt_fn) else (dt_fn or 1))
  applied_name = ""
  set_info = {}
  sw_set_material = host_globals.get("sw_set_material")
  for cand in candidates:
    if sw_set_material is not None:
      try:
        set_info = sw_set_material(
            cand,
            database_path=mat_db,
            config_name=cfg_name,
            component_name=comp_flt,
            doc=doc,
            sw_app=sw_app,
        )
        if isinstance(set_info, dict) and set_info.get("applied"):
          applied_name = str(set_info.get("material_name") or cand)
          break
      except Exception:
        pass
    if dtype_num == 1:
      for db_arg in (mat_db, "solidworks materials.sldmat", ""):
        try:
          doc.SetMaterialPropertyName2(cfg_name, db_arg, cand)
        except Exception:
          pass
        try:
          rb = doc.MaterialIdName
          rb_str = str(rb() if callable(rb) else rb or "")
          if cand.lower()[:5] in rb_str.lower():
            applied_name = cand
            break
        except Exception:
          pass
    if applied_name:
      break

  # Also parse catalog properties from solidworks materials.sldmat XML
  catalog_props = {
      "yield_mpa": 0.0,
      "elastic_modulus_gpa": 0.0,
      "density_kg_m3": 0.0,
  }
  try:
    if os.path.exists(mat_db):
      tree = ET.parse(mat_db)
      target_search = (applied_name or req_mat).lower()
      for m_node in tree.iter():
        if (
            m_node.tag.endswith("material")
            and m_node.attrib.get("name", "").lower() == target_search
        ):
          phys = m_node.find("physicalproperties")
          if phys is not None:
            for child in phys:
              val_f = float(child.attrib.get("value", "0") or 0.0)
              if child.tag.endswith("EX"):
                catalog_props["elastic_modulus_gpa"] = round(val_f / 1e9, 2)
              elif child.tag.endswith("SIGXT"):
                catalog_props["yield_mpa"] = round(val_f / 1e6, 2)
              elif child.tag.endswith("DENS"):
                catalog_props["density_kg_m3"] = round(val_f, 2)
          break
  except Exception:
    pass

  try:
    doc.ForceRebuild3(False)
  except Exception:
    pass
  mp_after = host_globals["sw_inspect_mass_and_inertia"](doc) or {}
  vol_mm3_after = float(mp_after.get("volume_mm3") or 0.0)
  vol_m3_after = vol_mm3_after * 1e-9
  mass_kg_after = float(mp_after.get("mass_kg") or 0.0)
  verified_density = (
      round((mass_kg_after / vol_m3_after), 2)
      if vol_m3_after > 1e-12
      else catalog_props["density_kg_m3"]
  )
  sw_get_material_properties = host_globals.get("sw_get_material_properties")
  mat_props_info = (
      sw_get_material_properties(doc=doc, sw_app=sw_app)
      if sw_get_material_properties is not None
      else {}
  )

  _applied_matched = bool(applied_name)
  _low_dens_ok = bool(
      _re_mat.search(
          r"(?:(?:^|[^a-z0-9])(?:air|gas|gases|nitrogen|oxygen|helium|argon|"
          r"hydrogen|co2|steam|vapor|vapour|vacuum)(?:$|[^a-z0-9])|foam|aerogel)",
          (req_mat + " " + (applied_name if _applied_matched else "")).strip(),
          _re_mat.IGNORECASE,
      )
  )
  _density_implausible = (
      (vol_mm3_after > 0.0)
      and (verified_density <= 10.0)
      and (not _low_dens_ok)
  )
  _material_verified = bool(_applied_matched and not _density_implausible)

  result: dict[str, Any] = {
      "doc_type": "assembly" if dtype_num == 2 else "part",
      "component_filter": comp_flt,
      "requested_material": req_mat,
      "applied_material_name": applied_name or req_mat,
      "applied_material_matched": _applied_matched,
      "verified_density_kg_m3": verified_density,
      "verified_mass_g": mp_after.get("mass_g", 0.0),
      "verified_volume_mm3": mp_after.get("volume_mm3", 0.0),
      "catalog_yield_strength_mpa": catalog_props["yield_mpa"],
      "catalog_elastic_modulus_gpa": catalog_props["elastic_modulus_gpa"],
      "material_verified": _material_verified,
  }
  if _density_implausible or (
      not _applied_matched and verified_density <= 10.0 and not _low_dens_ok
  ):
    result["density_warning"] = (
        "Suspiciously low verified density ("
        + str(verified_density)
        + " kg/m^3) for solid material "
        + repr(req_mat)
        + ". Verify the exact .sldmat database and material name (e.g."
        ' "6061-T6 (SS)" in "solidworks materials.sldmat") and inspect'
        " mass/density via sw_inspect_mass_and_inertia(doc) rather than raw"
        " mp.Density."
    )
  if isinstance(mat_props_info, dict) and mat_props_info.get(
      "component_materials"
  ):
    result["component_materials"] = mat_props_info["component_materials"]
  host_globals["result"] = result
