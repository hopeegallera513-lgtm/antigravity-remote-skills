"""SolidWorks `sw_render_inspection_pack` multi-view & 3-plane cutaway script.

Rendered by
`sw_stateful_tools.SolidWorksStatefulSession.sw_render_inspection_pack`
via `script_loader.render_python_script(..., pass_globals=True)`.
"""

# pylint: disable=broad-exception-caught,g-import-not-at-top,import-outside-toplevel

import json as _json
import math as _math_bb
import os
import time
from typing import Any


def _bb_f(val: Any) -> float:
  if val is None or isinstance(val, bool):
    return 0.0
  try:
    fval = float(val)
    return fval if _math_bb.isfinite(fval) else 0.0
  except (TypeError, ValueError, OverflowError):
    return 0.0


def _compute_section_midpoints(
    bb: dict[str, Any], section_axis: str, safe_offset_mm: Any
) -> tuple[float, float, float, float]:
  """Computes finite (xmid_mm, ymid_mm, zmid_mm, req_offset) for 3-plane cuts."""
  xmid_mm = 0.5 * (_bb_f(bb.get("xmin_mm")) + _bb_f(bb.get("xmax_mm")))
  ymid_mm = 0.5 * (_bb_f(bb.get("ymin_mm")) + _bb_f(bb.get("ymax_mm")))
  zmid_mm = 0.5 * (_bb_f(bb.get("zmin_mm")) + _bb_f(bb.get("zmax_mm")))
  req_axis = section_axis.strip().upper()
  req_offset = _bb_f(safe_offset_mm)
  if abs(req_offset) > 1e-6:
    if req_axis == "X":
      xmid_mm = req_offset
    elif req_axis == "Y":
      ymid_mm = req_offset
    elif req_axis == "Z":
      zmid_mm = req_offset
  return xmid_mm, ymid_mm, zmid_mm, req_offset


def main(cfg: dict[str, Any], host_globals: dict[str, Any]) -> None:
  """Captures multi-angle sheet, isometric viewport, and 3-plane cutaways."""
  from PIL import Image  # type: ignore[import-not-found]
  from PIL import ImageDraw  # type: ignore[import-not-found]

  out_dir = str(cfg.get("remote_session_dir") or "")
  remote_6angle = str(cfg.get("remote_6angle") or "")
  remote_section = str(cfg.get("remote_section") or "")
  remote_iso = str(cfg.get("remote_iso") or "")
  remote_cae = str(cfg.get("remote_cae") or "")
  _keep_sim = bool(cfg.get("keep_simulation_plot", False))
  views_json = str(cfg.get("views_json") or "")
  section_axis = str(cfg.get("section_axis") or "")
  safe_offset_mm = cfg.get("safe_offset_mm", 0.0)

  host_globals["OUT_DIR"] = out_dir
  host_globals["SESSION_DIR"] = out_dir
  os.makedirs(out_dir, exist_ok=True)

  sw_app: Any = host_globals.get("sw_app")
  val = host_globals["val"]
  doc = sw_app.ActiveDoc
  if doc is None:
    raise RuntimeError("No active SolidWorks document to render.")
  _rendered_doc_title = str(val(doc, "GetTitle") or "").strip()
  _rendered_doc_path = str(val(doc, "GetPathName") or "").strip()

  stage_path = ""
  _had_cae = bool(host_globals.get("_LAST_CAE_STUDIES"))
  del _had_cae
  try:
    dt_fn = doc.GetType
    dtype = int(dt_fn() if callable(dt_fn) else dt_fn)
    ext = ".SLDASM" if dtype == 2 else ".SLDPRT"
    cur_p = str(val(doc, "GetPathName") or "").strip()
    stage_path = (
        cur_p
        if (cur_p and os.path.exists(cur_p))
        else os.path.join(out_dir, "submission" + ext)
    )
    if not _keep_sim:
      host_globals["save_doc"](doc, stage_path)
  except Exception:
    pass

  try:
    v_mgr = doc.ModelViewManager
    v_mgr = v_mgr() if callable(v_mgr) else v_mgr
    if v_mgr is not None:
      _rsv = getattr(v_mgr, "RemoveSectionView", None)
      if callable(_rsv):
        _rsv()
      if not _keep_sim:
        _amt = getattr(v_mgr, "ActivateModelTab", None)
        if callable(_amt):
          _amt()
  except Exception:
    pass

  if not _keep_sim:
    try:
      host_globals["blank_all_sketches"](doc)
    except Exception:
      pass

  _default_views: list[dict[str, Any]] = [
      {"named_view": "*Front", "view_id": 1, "label": "Front"},
      {"named_view": "*Top", "view_id": 5, "label": "Top"},
      {"named_view": "*Right", "view_id": 4, "label": "Right"},
      {"named_view": "*Left", "view_id": 3, "label": "Left"},
      {"named_view": "*Back", "view_id": 2, "label": "Back"},
      {"named_view": "*Isometric", "view_id": 7, "label": "Isometric"},
  ]
  _std_lookup = {
      "front": ("*Front", 1, "Front"),
      "*front": ("*Front", 1, "Front"),
      "back": ("*Back", 2, "Back"),
      "*back": ("*Back", 2, "Back"),
      "left": ("*Left", 3, "Left"),
      "*left": ("*Left", 3, "Left"),
      "right": ("*Right", 4, "Right"),
      "*right": ("*Right", 4, "Right"),
      "top": ("*Top", 5, "Top"),
      "*top": ("*Top", 5, "Top"),
      "bottom": ("*Bottom", 6, "Bottom"),
      "*bottom": ("*Bottom", 6, "Bottom"),
      "isometric": ("*Isometric", 7, "Isometric"),
      "*isometric": ("*Isometric", 7, "Isometric"),
      "iso": ("*Isometric", 7, "Isometric"),
      "trimetric": ("*Trimetric", 8, "Trimetric"),
      "*trimetric": ("*Trimetric", 8, "Trimetric"),
      "dimetric": ("*Dimetric", 9, "Dimetric"),
      "*dimetric": ("*Dimetric", 9, "Dimetric"),
  }
  _view_specs = _default_views
  _vj_raw = views_json.strip()
  if _vj_raw:
    try:
      _parsed_vj = _json.loads(_vj_raw)
      if isinstance(_parsed_vj, list) and _parsed_vj:
        _custom_specs = []
        for _it in _parsed_vj:
          if isinstance(_it, str):
            _vn, _vid, _vlbl = _std_lookup.get(
                _it.strip().lower(), (_it.strip(), -1, _it.strip())
            )
            _custom_specs.append(
                {"named_view": _vn, "view_id": _vid, "label": _vlbl}
            )
          elif isinstance(_it, dict):
            _nv_s = str(_it.get("named_view") or "").strip()
            _vn, _vid, _vlbl = _std_lookup.get(
                _nv_s.lower(),
                (_nv_s, int(_it.get("view_id", -1)), _nv_s or "Custom"),
            )
            _custom_specs.append({
                "named_view": _vn,
                "view_id": _vid,
                "rotate_xy_deg": _it.get("rotate_xy_deg"),
                "zoom_box_mm": _it.get("zoom_box_mm"),
                "label": str(_it.get("label") or _vlbl or "Custom"),
            })
        if _custom_specs:
          _view_specs = _custom_specs
    except Exception:
      pass

  sw_navigate_viewport = host_globals.get("sw_navigate_viewport")
  capture_sw_window_pil = host_globals["capture_sw_window_pil"]
  apply_safe_iso_zoom = host_globals["apply_safe_iso_zoom"]

  captured_tiles = []
  for _vs in _view_specs:
    try:
      if _vs.get("named_view"):
        doc.ShowNamedView2(_vs["named_view"], int(_vs.get("view_id", -1)))
      doc.ViewZoomtofit2()
      if _vs.get("rotate_xy_deg") and sw_navigate_viewport is not None:
        sw_navigate_viewport(
            rotate_xy_deg=_vs.get("rotate_xy_deg"),
            zoom_box_mm=_vs.get("zoom_box_mm"),
            doc=doc,
            sw_app=sw_app,
        )
      elif _vs.get("zoom_box_mm") and sw_navigate_viewport is not None:
        sw_navigate_viewport(
            zoom_box_mm=_vs.get("zoom_box_mm"), doc=doc, sw_app=sw_app
        )
      doc.GraphicsRedraw2()
      time.sleep(0.08)
    except Exception:
      pass
    im_v = capture_sw_window_pil()
    captured_tiles.append((str(_vs.get("label") or "View"), im_v))

  # Save Isometric / last view directly
  iso_im = captured_tiles[-1][1]
  iso_im.save(remote_iso, "PNG")

  # Stitch multi-angle sheet (3 columns x ceil(N/3) rows; default 3x2)
  tile_w, tile_h = 640, 420
  n_cols = min(3, max(1, len(captured_tiles)))
  n_rows = max(1, (len(captured_tiles) + n_cols - 1) // n_cols)
  sheet = Image.new("RGB", (tile_w * n_cols, tile_h * n_rows), (245, 247, 250))
  draw = ImageDraw.Draw(sheet)
  for idx, (label, im_v) in enumerate(captured_tiles):
    col = idx % n_cols
    row = idx // n_cols
    x0 = col * tile_w
    y0 = row * tile_h
    resized = im_v.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
    sheet.paste(resized, (x0, y0))
    draw.rectangle([x0 + 8, y0 + 8, x0 + 220, y0 + 34], fill=(20, 28, 40))
    draw.text((x0 + 16, y0 + 14), label[:28], fill=(255, 255, 255))
  sheet.save(remote_6angle, "PNG")

  _cae_saved = False
  if _keep_sim:
    try:
      apply_safe_iso_zoom(doc)
      time.sleep(0.08)
      capture_sw_window_pil().save(remote_cae, "PNG")
      _cae_saved = True
    except Exception:
      pass

  # Capture true 3-plane (X-Mid, Y-Mid, Z-Mid) CreateSectionView cutaway sheet.
  # Note: SOLIDWORKS `IModelViewManager.CreateSectionView` cuts the 3D solid on
  # the `Model` tab (COSMOSWorks study tabs ignore CAD section planes), so we
  # activate the Model tab for the 3-plane cutaway and re-activate the study tab
  # afterward when `keep_simulation_plot=True`.
  bb = host_globals["sw_get_exact_bounding_box"](doc) or {}
  xmid_mm, ymid_mm, zmid_mm, _ = _compute_section_midpoints(
      bb, section_axis, safe_offset_mm
  )

  section_specs = [
      (
          "Right Plane",
          xmid_mm / 1000.0,
          0.0,
          0.0,
          "*Right",
          4,
          f"X-Mid ({xmid_mm:.1f}mm)",
      ),
      (
          "Top Plane",
          ymid_mm / 1000.0,
          0.0,
          0.0,
          "*Front",
          1,
          f"Y-Mid ({ymid_mm:.1f}mm)",
      ),
      (
          "Front Plane",
          zmid_mm / 1000.0,
          0.0,
          0.0,
          "*Top",
          5,
          f"Z-Mid ({zmid_mm:.1f}mm)",
      ),
  ]
  sec_iso_tiles = []
  sec_norm_tiles = []
  v_mgr = doc.ModelViewManager
  v_mgr = v_mgr() if callable(v_mgr) else v_mgr
  if _keep_sim and v_mgr is not None:
    try:
      _amt = getattr(v_mgr, "ActivateModelTab", None)
      if callable(_amt):
        _amt()
    except Exception:
      pass
  for plane_name, off_m, ang_x, ang_y, norm_name, norm_id, lbl in section_specs:
    try:
      _rsv = getattr(v_mgr, "RemoveSectionView", None)
      if callable(_rsv):
        _rsv()
    except Exception:
      pass
    try:
      doc.ClearSelection2(True)
      doc.Extension.SelectByID2(plane_name, "PLANE", 0, 0, 0, False, 0, None, 0)
      sv_data = v_mgr.CreateSectionViewData()
      sv_data.FirstOffset = float(off_m)
      sv_data.FirstRotationX = float(ang_x)
      sv_data.FirstRotationY = float(ang_y)
      sv_data.FirstReverseDirection = False
      sv_data.ShowSectionCap = True
      sv_data.KeepCapColor = True
      v_mgr.CreateSectionView(sv_data)
      doc.ClearSelection2(True)
    except Exception:
      pass
    try:
      doc.ShowNamedView2("*Isometric", 7)
      doc.ViewZoomtofit2()
      doc.GraphicsRedraw2()
      time.sleep(0.08)
    except Exception:
      pass
    sec_iso_tiles.append((lbl + " Iso Cutaway", capture_sw_window_pil()))
    try:
      doc.ShowNamedView2(norm_name, norm_id)
      doc.ViewZoomtofit2()
      doc.GraphicsRedraw2()
      time.sleep(0.08)
    except Exception:
      pass
    sec_norm_tiles.append((lbl + " Normal View", capture_sw_window_pil()))
    try:
      _rsv = getattr(v_mgr, "RemoveSectionView", None)
      if callable(_rsv):
        _rsv()
    except Exception:
      pass

  sec_sheet = Image.new("RGB", (tile_w * 3, tile_h * 2), (245, 247, 250))
  sec_draw = ImageDraw.Draw(sec_sheet)
  for idx, (label, im_v) in enumerate(sec_iso_tiles + sec_norm_tiles):
    col = idx % 3
    row = idx // 3
    x0 = col * tile_w
    y0 = row * tile_h
    resized = im_v.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
    sec_sheet.paste(resized, (x0, y0))
    sec_draw.rectangle([x0 + 8, y0 + 8, x0 + 310, y0 + 34], fill=(20, 28, 40))
    sec_draw.text((x0 + 16, y0 + 14), label, fill=(255, 255, 255))
  sec_sheet.save(remote_section, "PNG")

  # Restore isometric framing and active FEA contour if present
  try:
    apply_safe_iso_zoom(doc)
    ensure_active_cae_contour_visible = host_globals.get(
        "ensure_active_cae_contour_visible"
    )
    if _keep_sim and sw_navigate_viewport is not None:
      sw_navigate_viewport(
          inspect_existing_studies=True,
          plot_options={"re_activate": True},
          doc=doc,
          sw_app=sw_app,
      )
    elif not _keep_sim and ensure_active_cae_contour_visible is not None:
      if ensure_active_cae_contour_visible(doc):
        time.sleep(0.20)
        capture_sw_window_pil().save(remote_cae, "PNG")
        _cae_saved = True
  except Exception:
    pass

  host_globals["result"] = {
      "remote_6angle": remote_6angle,
      "remote_section": remote_section,
      "remote_iso": remote_iso,
      "remote_cae": remote_cae if _cae_saved else "",
      "stage_path": stage_path,
      "rendered_doc_title": _rendered_doc_title,
      "rendered_doc_path": _rendered_doc_path or stage_path,
      "cae_studies": list(host_globals.get("_LAST_CAE_STUDIES") or []),
  }
