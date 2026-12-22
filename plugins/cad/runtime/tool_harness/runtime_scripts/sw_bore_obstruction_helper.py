"""SolidWorks cylindrical bore obstruction & continuity COM audit helper.

Loaded verbatim into `sw_stateful_tools._SW_BORE_OBSTRUCTION_HELPER_CODE` via
`script_loader.load_script_source(...)`.
"""

# pylint: disable=broad-exception-caught,g-complex-comprehension,g-import-not-at-top,import-outside-toplevel,invalid-name,protected-access,unused-variable


def _audit_cylindrical_bores_detailed(doc, component_name=""):
  """Audits cylindrical bores for unobstructed 360-deg continuity vs obstruction."""
  import math

  ns = globals()
  if "_iter_doc_solid_bodies_and_world" in ns:
    body_pairs = ns["_iter_doc_solid_bodies_and_world"](
        doc, include_world_copy=True, component_filter=component_name
    )
  elif "sw_full_toolkit" in ns and hasattr(
      ns["sw_full_toolkit"], "_iter_doc_solid_bodies"
  ):
    body_pairs = ns["sw_full_toolkit"]._iter_doc_solid_bodies(
        doc, include_world_copy=True, component_filter=component_name
    )
  else:
    raw_bs = (
        ns["_get_solid_bodies"](doc)
        if "_get_solid_bodies" in ns
        else (doc.GetBodies2(0, False) or [])
    )
    if not isinstance(raw_bs, (list, tuple)):
      raw_bs = []
    body_pairs = [(b, b, None, "") for b in raw_bs]
  cyl_groups = {}

  def _bore_sf(_v, _d=0.0):
    if _v is None or isinstance(_v, bool):
      return _d
    try:
      return float(_v)
    except (TypeError, ValueError):
      return _d

  for _orig_b, b, _comp_obj, comp_nm in body_pairs:
    comp_tag = str(comp_nm or "")
    try:
      faces_raw = b.GetFaces()
    except Exception:
      faces_raw = None
    faces = list(faces_raw) if isinstance(faces_raw, (list, tuple)) else []
    for f in faces:
      try:
        s = f.GetSurface()
        if s is None or not s.IsCylinder():
          continue
        cp_raw = s.CylinderParams
        if not isinstance(cp_raw, (list, tuple)):
          continue
        cp = list(cp_raw)
        if len(cp) < 7:
          continue
        ox_mm, oy_mm, oz_mm = (
            _bore_sf(cp[0]) * 1000.0,
            _bore_sf(cp[1]) * 1000.0,
            _bore_sf(cp[2]) * 1000.0,
        )
        ax, ay, az = _bore_sf(cp[3]), _bore_sf(cp[4]), _bore_sf(cp[5])
        r_mm = _bore_sf(cp[6]) * 1000.0
        d_mm = 2.0 * r_mm
        norm = math.sqrt(ax * ax + ay * ay + az * az) or 1.0
        ax, ay, az = ax / norm, ay / norm, az / norm
        for c in (ax, ay, az):
          if abs(c) > 1e-4:
            if c < 0:
              ax, ay, az = -ax, -ay, -az
            break
        sense_raw = f.FaceInSurfaceSense
        is_concave = bool(sense_raw() if callable(sense_raw) else sense_raw)
        area_m2 = _bore_sf(f.GetArea(), 0.0)
        area_mm2 = area_m2 * 1e6
        fbox_raw = f.GetBox()
        if not isinstance(fbox_raw, (list, tuple)):
          continue
        fbox = list(fbox_raw)
        if len(fbox) < 6:
          continue
        dx = (_bore_sf(fbox[3]) - _bore_sf(fbox[0])) * 1000.0
        dy = (_bore_sf(fbox[4]) - _bore_sf(fbox[1])) * 1000.0
        dz = (_bore_sf(fbox[5]) - _bore_sf(fbox[2])) * 1000.0
        axial_len_mm = max(1e-3, abs(ax) * dx + abs(ay) * dy + abs(az) * dz)
        rad_spans = []
        if abs(ax) < 0.5:
          rad_spans.append(dx)
        if abs(ay) < 0.5:
          rad_spans.append(dy)
        if abs(az) < 0.5:
          rad_spans.append(dz)
        min_rad_span_mm = min(rad_spans) if rad_spans else d_mm
        full_cyl_area_mm2 = 2.0 * math.pi * r_mm * axial_len_mm
        arc_fraction = area_mm2 / max(1e-6, full_cyl_area_mm2)
        arc_angle_deg = min(360.0, round(arc_fraction * 360.0, 1))
        lc_raw = f.GetLoopCount
        lc_val = lc_raw() if callable(lc_raw) else lc_raw
        loop_count = int(lc_val or 0)
        if is_concave and loop_count == 2 and min_rad_span_mm >= 0.95 * d_mm:
          arc_angle_deg = 360.0
        dot = ox_mm * ax + oy_mm * ay + oz_mm * az
        px_mm = ox_mm - dot * ax
        py_mm = oy_mm - dot * ay
        pz_mm = oz_mm - dot * az
        corners_s = [
            (cx_b * ax + cy_b * ay + cz_b * az) * 1000.0
            for cx_b in (_bore_sf(fbox[0]), _bore_sf(fbox[3]))
            for cy_b in (_bore_sf(fbox[1]), _bore_sf(fbox[4]))
            for cz_b in (_bore_sf(fbox[2]), _bore_sf(fbox[5]))
        ]
        s_lo_mm, s_hi_mm = round(min(corners_s), 2), round(max(corners_s), 2)
        key = (
            comp_tag,
            is_concave,
            round(r_mm, 2),
            (round(ax, 2), round(ay, 2), round(az, 2)),
            (round(px_mm, 1), round(py_mm, 1), round(pz_mm, 1)),
        )
        cyl_groups.setdefault(key, []).append({
            "component_name": comp_tag,
            "diameter_mm": round(d_mm, 3),
            "radius_mm": round(r_mm, 3),
            "is_concave_inner_surface": is_concave,
            "axis": [round(ax, 4), round(ay, 4), round(az, 4)],
            "origin_mm": [round(ox_mm, 2), round(oy_mm, 2), round(oz_mm, 2)],
            "axial_length_mm": round(axial_len_mm, 2),
            "s_lo_mm": s_lo_mm,
            "s_hi_mm": s_hi_mm,
            "area_mm2": round(area_mm2, 2),
            "arc_angle_deg": arc_angle_deg,
            "loop_count": loop_count,
        })
      except Exception:
        pass

  def _cluster_by_axial_station(f_items):
    sorted_f = sorted(f_items, key=lambda x: (x["s_lo_mm"], x["s_hi_mm"]))
    stations = []
    for it in sorted_f:
      if not stations or it["s_lo_mm"] > stations[-1][1] + 0.5:
        stations.append([it["s_lo_mm"], it["s_hi_mm"], [it]])
      else:
        stations[-1][1] = max(stations[-1][1], it["s_hi_mm"])
        stations[-1][2].append(it)
    return [st[2] for st in stations]

  unobstructed_bores = []
  obstructed_or_partial_bores = []
  fillet_Only_cylinders = []
  convex_bosses = []
  for key, faces_list in cyl_groups.items():
    comp_tag, is_concave, r_mm, axis_t, perp_t = key
    total_arc_deg = round(
        min(360.0, sum(x["arc_angle_deg"] for x in faces_list)), 1
    )
    max_axial_mm = max(x["axial_length_mm"] for x in faces_list)
    total_loops = sum(x["loop_count"] for x in faces_list)
    entry = {
        "diameter_mm": round(2.0 * r_mm, 3),
        "radius_mm": r_mm,
        "axis": list(axis_t),
        "axis_anchor_mm": list(perp_t),
        "face_count": len(faces_list),
        "total_arc_deg": total_arc_deg,
        "axial_length_mm": max_axial_mm,
        "total_loops": total_loops,
    }
    if comp_tag:
      entry["component_name"] = comp_tag
    if not is_concave:
      convex_bosses.append(entry)
    else:
      stations = _cluster_by_axial_station(faces_list)
      coaxial_closed_boss = False
      for k2, fl2 in cyl_groups.items():
        if (
            k2[0] == comp_tag
            and (not k2[1])
            and k2[3] == axis_t
            and sum((k2[4][i] - perp_t[i]) ** 2 for i in range(3)) <= 4.0
        ):
          for st2 in _cluster_by_axial_station(fl2):
            if sum(x["arc_angle_deg"] for x in st2) >= 350.0:
              coaxial_closed_boss = True
              break
      all_stations_full_360 = bool(stations) and all(
          sum(x["arc_angle_deg"] for x in st) >= 350.0
          and len(st) == 1
          and sum(x["loop_count"] for x in st) >= 2
          for st in stations
      )
      bisected_station = None
      for st in stations:
        st_arc = round(min(360.0, sum(x["arc_angle_deg"] for x in st)), 1)
        st_loops = sum(x["loop_count"] for x in st)
        if (len(st) >= 2 and 180.0 <= st_arc < 350.0) or (
            coaxial_closed_boss and (st_arc < 350.0 or st_loops < 2)
        ):
          bisected_station = (st, st_arc, st_loops)
          break
      if all_stations_full_360:
        entry["status"] = "UNOBSTRUCTED_360_BORE"
        entry["coaxial_ear_count"] = len(stations)
        unobstructed_bores.append(entry)
      elif bisected_station is not None:
        st_f, st_arc, st_loops = bisected_station
        entry["status"] = "OBSTRUCTED_OR_BISECTED_BORE"
        comp_lbl = f" on component {comp_tag}" if comp_tag else ""
        entry["remediation"] = (
            f"Bore Dia {entry['diameter_mm']} mm{comp_lbl} at"
            f" {entry['axis_anchor_mm']} is split into {len(st_f)} partial"
            f" cylindrical face(s) spanning {st_arc} deg (loops={st_loops}) at"
            " a single axial station because a rib, web, or boss intersects the"
            " hole interior. Reorder or re-execute Cut-Extrude (tfm.FeatureCut4"
            " Through-All Both Directions, T1=1, T2=1) AFTER all"
            " ribs/webs/bosses so the bore is an unobstructed 360-deg cylinder."
        )
        obstructed_or_partial_bores.append(entry)
      else:
        entry["status"] = "PARTIAL_CONCAVE_FILLET_OR_RELIEF"
        fillet_Only_cylinders.append(entry)
  return {
      "unobstructed_360_bores": unobstructed_bores,
      "obstructed_or_bisected_bores": obstructed_or_partial_bores,
      "concave_fillets_or_reliefs_count": len(fillet_Only_cylinders),
      "concave_fillets_or_reliefs": fillet_Only_cylinders[:8],
      "convex_cylindrical_bosses": convex_bosses[:12],
  }
