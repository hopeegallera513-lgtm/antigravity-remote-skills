"""Geometry, transform, material, sketch, and native feature builders for Onshape."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import heapq
import json
import math
import re
from typing import Any

_VAR_REF_RE = re.compile(r"#([A-Za-z_][A-Za-z0-9_]*)")
_QUOTED_STR_RE = re.compile(r'"(?:\\.|[^"\\])*"')


DEFAULT_PLANES: dict[str, str] = {
    "Top": "JDC",
    "Front": "JCC",
    "Right": "JEC",
}


_NEGATIVE_VAR_RE = re.compile(r"^\s*-\s*#[a-zA-Z_]")
_BARE_NUMBER_RE = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$")
_HEX_RGB_RE = re.compile(r"^#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})$")


_NON_BLIND_EXTRUDE_BOUNDS: frozenset[str] = frozenset({
    "THROUGH_ALL",
    "UP_TO_NEXT",
    "UP_TO_FACE",
    "UP_TO_BODY",
    "UP_TO_VERTEX",
    "PART_THROUGH_ALL",
})


def _parse_rgb_color(raw_rgb: Any) -> tuple[int, int, int]:
  """Parses RGB color from JSON (including nested double-encoded strings).

  Accepts:
    - `[r, g, b]` or `(r, g, b)` (directly or JSON-encoded up to 3 levels)
    - `"r,g,b"` (or `"(r, g, b)"` / `"[r, g, b]"`)
    - `"#RRGGBB"` or `"#RGB"`
    - `{"red": r, "green": g, "blue": b}` or `{"r": r, "g": g, "b": b}`

  Args:
    raw_rgb: Raw RGB specification.

  Returns:
    Tuple `(red, green, blue)` with integer channels in `0..255`.

  Raises:
    ValueError: If `raw_rgb` cannot be parsed into 3 channels in `0..255`.
  """
  val: Any = raw_rgb
  for _ in range(3):
    if not isinstance(val, str):
      break
    stripped = val.strip()
    if not stripped:
      raise ValueError(
          "RGB color cannot be empty. Provide [r, g, b], (r, g, b), 'r,g,b', "
          "'#RRGGBB', or {'red': r, 'green': g, 'blue': b}."
      )
    try:
      decoded = json.loads(stripped)
    except ValueError:
      break
    if isinstance(decoded, (str, list, tuple, dict)):
      val = decoded
    else:
      break

  channels_raw: Sequence[Any] | None = None
  if isinstance(val, Mapping):
    lower_map = {str(k).strip().lower(): v for k, v in val.items()}
    r_val = lower_map.get("red", lower_map.get("r"))
    g_val = lower_map.get("green", lower_map.get("g"))
    b_val = lower_map.get("blue", lower_map.get("b"))
    if r_val is not None and g_val is not None and b_val is not None:
      channels_raw = (r_val, g_val, b_val)
  elif isinstance(val, (list, tuple)):
    channels_raw = val
  elif isinstance(val, str):
    txt = val.strip()
    if _HEX_RGB_RE.match(txt):
      hex_digits = txt[1:]
      if len(hex_digits) == 3:
        hex_digits = "".join(ch * 2 for ch in hex_digits)
      return (
          int(hex_digits[0:2], 16),
          int(hex_digits[2:4], 16),
          int(hex_digits[4:6], 16),
      )
    inner = txt
    if (inner.startswith("[") and inner.endswith("]")) or (
        inner.startswith("(") and inner.endswith(")")
    ):
      inner = inner[1:-1].strip()
    if "," in inner:
      parts = [p.strip() for p in inner.split(",")]
      channels_raw = parts

  if channels_raw is None or len(channels_raw) != 3:
    raise ValueError(
        f"Invalid RGB color {raw_rgb!r}. Expected [r, g, b], (r, g, b), "
        "'r,g,b', '#RRGGBB', or {'red': r, 'green': g, 'blue': b} with "
        "integers in 0..255."
    )

  parsed: list[int] = []
  for idx, ch in enumerate(channels_raw):
    if isinstance(ch, bool):
      raise ValueError(
          f"Invalid RGB channel {idx} ({ch!r}) in {raw_rgb!r}: boolean not "
          "allowed; expected integer 0..255."
      )
    try:
      if isinstance(ch, int):
        iv = ch
      elif isinstance(ch, float):
        if not math.isfinite(ch):
          raise ValueError("non-finite float")
        iv = int(round(ch))
      else:
        s_ch = str(ch).strip()
        f_ch = float(s_ch)
        if not math.isfinite(f_ch):
          raise ValueError("non-finite value")
        iv = int(round(f_ch))
    except (TypeError, ValueError) as err:
      raise ValueError(
          f"Invalid RGB channel {idx} ({ch!r}) in {raw_rgb!r}: expected "
          "integer 0..255."
      ) from err
    if iv < 0 or iv > 255:
      raise ValueError(
          f"RGB channel {idx} ({iv}) out of range 0..255 in {raw_rgb!r}."
      )
    parsed.append(iv)
  return (parsed[0], parsed[1], parsed[2])


def _first_present(spec: Mapping[str, Any], keys: Sequence[str]) -> Any:
  """Returns the first non-None, non-blank value among `keys` in `spec`."""
  for key in keys:
    val = spec.get(key)
    if val is None:
      continue
    if isinstance(val, str) and not val.strip():
      continue
    return val
  return None


def _normalize_length_expr(raw_val: Any, default: str = "10 mm") -> str:
  """Normalizes an Onshape length expression, auto-appending ` mm` to bare numbers."""
  if raw_val is None:
    return default
  if isinstance(raw_val, bool):
    raise ValueError(
        f"Invalid length expression {raw_val!r}: expected number or expression "
        "string (e.g. '12.5 mm', 12.5, or '#wall_t')."
    )
  if isinstance(raw_val, (int, float)):
    if not math.isfinite(float(raw_val)):
      raise ValueError(f"Non-finite length value: {raw_val!r}")
    return f"{float(raw_val):g} mm"
  txt = str(raw_val).strip()
  if not txt:
    return default
  if _BARE_NUMBER_RE.match(txt):
    return f"{txt} mm"
  return txt


def _parse_strict_bool(
    value: Any, label: str, *, default: bool = False
) -> bool:
  """Parses a JSON boolean or strict boolean string without bool('false') bugs."""
  if value is None:
    return default
  if isinstance(value, bool):
    return value
  if isinstance(value, str):
    norm = value.strip().lower()
    if norm in ("true", "1", "yes", "on"):
      return True
    if norm in ("false", "0", "no", "off", ""):
      return False
  raise ValueError(
      f"Invalid boolean for `{label}`: {value!r}; expected true/false."
  )


def _parse_strict_int(value: Any, label: str, *, default: int) -> int:
  """Parses an integer parameter, defaulting None and rejecting bools/garbage."""
  if value is None:
    return default
  if isinstance(value, bool):
    raise ValueError(
        f"Invalid integer for `{label}`: {value!r}; booleans are not allowed."
    )
  if isinstance(value, int):
    return value
  if isinstance(value, str):
    try:
      return int(value.strip())
    except ValueError as exc:
      raise ValueError(f"Invalid integer for `{label}`: {value!r}.") from exc
  raise ValueError(f"Invalid integer for `{label}`: {value!r}.")


def _build_insert_instance_body(
    item: Mapping[str, Any], default_did: str
) -> dict[str, Any]:
  """Builds and validates an Onshape `/instances` POST payload.

  Conforms strictly to Onshape `BTAssemblyInstanceDefinitionParams` (accepting
  both snake_case and camelCase keys). Standard Content fasteners/hardware are
  inserted by specifying `document_id`, `version_id`, `element_id`, `part_id`,
  and `configuration` (with `isWholePartStudio=False`).

  Args:
    item: Instance insertion dict.
    default_did: Fallback document ID when `document_id`/`documentId` omitted.

  Returns:
    Valid Onshape REST `/instances` request body dict.

  Raises:
    ValueError: If required identifiers are missing, unsupported fields are
      supplied, or flags are contradictory.
  """
  unsupported_sc_keys = [
      key
      for key in (
          "is_standard_content",
          "isStandardContent",
          "standard_content_parameters",
          "standardContentParameters",
          "standard_content_parameters_id",
          "standardContentParametersId",
      )
      if key in item and item[key] is not None
  ]
  if unsupported_sc_keys:
    raise ValueError(
        "Onshape `BTAssemblyInstanceDefinitionParams` does not accept"
        f" {unsupported_sc_keys!r}. Insert Standard Content parts by passing"
        " `document_id`, `version_id`, `element_id`, `part_id`, and"
        " `configuration`."
    )

  element_id = str(
      item.get("element_id") or item.get("elementId") or ""
  ).strip()
  if not element_id:
    raise ValueError("insert_instance requires `element_id` (or `elementId`).")
  document_id = str(
      item.get("document_id") or item.get("documentId") or default_did
  ).strip()
  part_id = str(item.get("part_id") or item.get("partId") or "").strip()
  version_id = str(
      item.get("version_id") or item.get("versionId") or ""
  ).strip()
  microversion_id = str(
      item.get("microversion_id") or item.get("microversionId") or ""
  ).strip()
  feature_id = str(
      item.get("feature_id") or item.get("featureId") or ""
  ).strip()
  part_number = str(
      item.get("part_number") or item.get("partNumber") or ""
  ).strip()
  revision = str(item.get("revision") or "").strip()
  has_is_asm = ("is_assembly" in item) or ("isAssembly" in item)
  is_asm = _parse_strict_bool(
      item["is_assembly"]
      if "is_assembly" in item
      else item.get("isAssembly", False),
      "is_assembly",
      default=False,
  )
  has_whole_ps = ("is_whole_part_studio" in item) or (
      "isWholePartStudio" in item
  )
  is_whole_ps = _parse_strict_bool(
      item["is_whole_part_studio"]
      if "is_whole_part_studio" in item
      else item.get("isWholePartStudio", False),
      "is_whole_part_studio",
      default=False,
  )

  if is_asm and is_whole_ps:
    raise ValueError(
        "insert_instance cannot set both `is_assembly=True` and "
        "`is_whole_part_studio=True`."
    )
  if part_id and (is_asm or is_whole_ps):
    raise ValueError(
        "insert_instance with `part_id` cannot also set `is_assembly=True` "
        "or `is_whole_part_studio=True`."
    )
  if not part_id and not is_asm and not is_whole_ps:
    if has_whole_ps and has_is_asm:
      raise ValueError(
          "insert_instance requires one of: `part_id` (single part or"
          " Standard Content part), `is_whole_part_studio=True` (all parts in"
          " Part Studio), or `is_assembly=True` (subassembly). Omit boolean"
          " flags to default to `is_whole_part_studio=True`."
      )
    is_whole_ps = True

  body: dict[str, Any] = {
      "documentId": document_id,
      "elementId": element_id,
      "isAssembly": is_asm,
      "isWholePartStudio": is_whole_ps,
  }
  if part_id:
    body["partId"] = part_id
  if version_id:
    body["versionId"] = version_id
  if microversion_id:
    body["microversionId"] = microversion_id
  if feature_id:
    body["featureId"] = feature_id
  if part_number:
    body["partNumber"] = part_number
  if revision:
    body["revision"] = revision
  if item.get("configuration"):
    body["configuration"] = str(item["configuration"])
  if "is_hidden" in item or "isHidden" in item:
    raw_hidden = item["is_hidden"] if "is_hidden" in item else item["isHidden"]
    if raw_hidden is not None:
      body["isHidden"] = _parse_strict_bool(raw_hidden, "is_hidden")
  if "is_suppressed" in item or "isSuppressed" in item:
    raw_supp = (
        item["is_suppressed"]
        if "is_suppressed" in item
        else item["isSuppressed"]
    )
    if raw_supp is not None:
      body["isSuppressed"] = _parse_strict_bool(raw_supp, "is_suppressed")
  return body


def _standard_view_matrices() -> dict[str, str]:
  s2 = math.sqrt(2.0) / 2.0
  s3 = math.sqrt(3.0) / 3.0
  s6 = math.sqrt(6.0) / 6.0
  return {
      "iso": f"{-s2},{s2},0,0,{-s6},{-s6},{2 * s6},0,{s3},{s3},{s3},0",
      "front": "1,0,0,0,0,0,1,0,0,-1,0,0",
      "back": "-1,0,0,0,0,0,1,0,0,1,0,0",
      "right": "0,1,0,0,0,0,1,0,1,0,0,0",
      "left": "0,-1,0,0,0,0,1,0,-1,0,0,0",
      "top": "1,0,0,0,0,1,0,0,0,0,1,0",
      "bottom": "1,0,0,0,0,-1,0,0,0,0,-1,0",
  }


def create_transform_matrix(
    tx_mm: float = 0.0,
    ty_mm: float = 0.0,
    tz_mm: float = 0.0,
    rx_deg: float = 0.0,
    ry_deg: float = 0.0,
    rz_deg: float = 0.0,
) -> list[float]:
  """Builds a 16-element row-major 4x4 homogeneous transform matrix (meters)."""
  rx, ry, rz = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
  cx, sx = math.cos(rx), math.sin(rx)
  cy, sy = math.cos(ry), math.sin(ry)
  cz, sz = math.cos(rz), math.sin(rz)
  return [
      cz * cy,
      cz * sy * sx - sz * cx,
      cz * sy * cx + sz * sx,
      tx_mm * 0.001,
      sz * cy,
      sz * sy * sx + cz * cx,
      sz * sy * cx - cz * sx,
      ty_mm * 0.001,
      -sy,
      cy * sx,
      cy * cx,
      tz_mm * 0.001,
      0.0,
      0.0,
      0.0,
      1.0,
  ]


def _orthogonalize_rot3x3(rot: list[list[float]]) -> list[list[float]]:
  """Gram-Schmidt orthogonalizes a 3x3 rotation matrix to stay on SO(3)."""
  c0 = [rot[0][0], rot[1][0], rot[2][0]]
  n0 = math.sqrt(sum(v * v for v in c0)) or 1.0
  u0 = [v / n0 for v in c0]

  c1 = [rot[0][1], rot[1][1], rot[2][1]]
  dot01 = sum(a * b for a, b in zip(u0, c1))
  p1 = [c1[i] - dot01 * u0[i] for i in range(3)]
  n1 = math.sqrt(sum(v * v for v in p1)) or 1.0
  u1 = [v / n1 for v in p1]

  u2 = [
      u0[1] * u1[2] - u0[2] * u1[1],
      u0[2] * u1[0] - u0[0] * u1[2],
      u0[0] * u1[1] - u0[1] * u1[0],
  ]
  return [
      [u0[0], u1[0], u2[0]],
      [u0[1], u1[1], u2[1]],
      [u0[2], u1[2], u2[2]],
  ]


def invert_rigid_transform(mat16: Sequence[float]) -> list[float]:
  """Computes the exact rigid inverse of a 16-element row-major SE(3) matrix."""
  rot = _orthogonalize_rot3x3([
      [mat16[0], mat16[1], mat16[2]],
      [mat16[4], mat16[5], mat16[6]],
      [mat16[8], mat16[9], mat16[10]],
  ])
  t = [mat16[3], mat16[7], mat16[11]]
  rt = [[rot[j][i] for j in range(3)] for i in range(3)]
  it = [-sum(rt[i][j] * t[j] for j in range(3)) for i in range(3)]
  return [
      rt[0][0],
      rt[0][1],
      rt[0][2],
      it[0],
      rt[1][0],
      rt[1][1],
      rt[1][2],
      it[1],
      rt[2][0],
      rt[2][1],
      rt[2][2],
      it[2],
      0.0,
      0.0,
      0.0,
      1.0,
  ]


def matmul_4x4(a: Sequence[float], b: Sequence[float]) -> list[float]:
  """Multiplies two 16-element row-major 4x4 matrices."""
  out = [0.0] * 16
  for r in range(4):
    for c in range(4):
      out[r * 4 + c] = sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4))
  return out


def decompose_transform_m_to_mm(mat16: Sequence[float]) -> dict[str, Any]:
  """Converts a 16-element Onshape transform (meters) to mm + XYZ Euler deg."""
  if not mat16 or len(mat16) != 16:
    return {
        "translation_mm": [0.0, 0.0, 0.0],
        "euler_xyz_deg": [0.0, 0.0, 0.0],
        "rotation_3x3": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
    }
  rot = [
      [float(mat16[0]), float(mat16[1]), float(mat16[2])],
      [float(mat16[4]), float(mat16[5]), float(mat16[6])],
      [float(mat16[8]), float(mat16[9]), float(mat16[10])],
  ]
  sy = math.sqrt(rot[0][0] * rot[0][0] + rot[1][0] * rot[1][0])
  if sy >= 1e-6:
    rx = math.atan2(rot[2][1], rot[2][2])
    ry = math.atan2(-rot[2][0], sy)
    rz = math.atan2(rot[1][0], rot[0][0])
  else:
    rx = math.atan2(-rot[1][2], rot[1][1])
    ry = math.atan2(-rot[2][0], sy)
    rz = 0.0
  return {
      "translation_mm": [
          round(float(mat16[3]) * 1000.0, 4) + 0.0,
          round(float(mat16[7]) * 1000.0, 4) + 0.0,
          round(float(mat16[11]) * 1000.0, 4) + 0.0,
      ],
      "euler_xyz_deg": [
          round(math.degrees(rx), 4) + 0.0,
          round(math.degrees(ry), 4) + 0.0,
          round(math.degrees(rz), 4) + 0.0,
      ],
      "rotation_3x3": [[round(v, 6) + 0.0 for v in row] for row in rot],
  }


def classify_part_role(
    name: str, is_standard_content: bool, material_name: str
) -> str:
  """Classifies an Onshape part as CUSTOM_PART, STANDARD_FASTENER, or COTS."""
  if is_standard_content:
    return "STANDARD_FASTENER"
  lower = (name or "").strip().lower()
  if any(
      tok in lower
      for tok in ("screw", "bolt", "nut", "washer", "dowel pin", "parallel pin")
  ):
    return "STANDARD_FASTENER"
  if re.search(r"^prt-\d+", lower):
    return "CUSTOM_PART"
  if any(
      tok in lower
      for tok in ("bearing", "linear rail", "guide rail", "carriage", "xt30")
  ):
    return "COTS_HARDWARE"
  if material_name and material_name != "NONE":
    return "CUSTOM_PART"
  return "COTS_HARDWARE"


def parse_material_dict(mat: Mapping[str, Any] | None) -> dict[str, Any]:
  """Extracts engineering properties from an Onshape part material block."""
  if not mat or not isinstance(mat, Mapping):
    return {
        "assigned": False,
        "display_name": "NONE",
        "density_kg_m3": None,
        "youngs_modulus_gpa": None,
        "tensile_yield_mpa": None,
        "poissons_ratio": None,
    }
  raw_props: dict[str, float] = {}
  for prop in mat.get("properties") or ():
    if not isinstance(prop, Mapping):
      continue
    pname = str(prop.get("name") or "")
    pval = prop.get("value")
    if pname and pval is not None:
      try:
        raw_props[pname] = float(pval)
      except (TypeError, ValueError):
        pass
  return {
      "assigned": True,
      "display_name": str(mat.get("displayName") or "Custom"),
      "library_name": str(mat.get("libraryName") or ""),
      "density_kg_m3": raw_props.get("DENS"),
      "youngs_modulus_gpa": (
          round(raw_props["YM"] * 1e-9, 4) if "YM" in raw_props else None
      ),
      "tensile_yield_mpa": (
          round(raw_props["YLD"] * 1e-6, 4) if "YLD" in raw_props else None
      ),
      "poissons_ratio": raw_props.get("PR"),
  }


def _q_default_plane(plane_name: str) -> dict[str, Any]:
  return {
      "btType": "BTMIndividualQuery-138",
      "deterministicIds": [DEFAULT_PLANES[plane_name]],
  }


def _q_created_by(feature_id: str, entity_type: str = "FACE") -> dict[str, Any]:
  return {
      "btType": "BTMIndividualQuery-138",
      "queryString": (
          f'query = qCreatedBy(makeId("{feature_id}"),'
          f" EntityType.{entity_type});"
      ),
  }


def _build_sketch_entity(spec: Mapping[str, Any]) -> list[dict[str, Any]]:
  """Builds BTMSketch entity dict(s) from a declarative JSON spec."""
  kind = str(spec.get("type") or "").strip().lower()
  eid = str(spec.get("id") or spec.get("entity_id") or f"ent_{kind}")
  is_const = bool(spec.get("is_construction", False))

  if kind == "origin":
    return [{
        "btType": "BTMSketchPoint-158",
        "entityId": eid or "Origin",
        "x": 0.0,
        "y": 0.0,
        "isConstruction": True,
        "isFromEndpoint": False,
    }]
  if kind == "point":
    return [{
        "btType": "BTMSketchPoint-158",
        "entityId": eid,
        "x": float(spec.get("x_mm", 0.0)) * 0.001,
        "y": float(spec.get("y_mm", 0.0)) * 0.001,
        "isConstruction": is_const,
        "isFromEndpoint": False,
    }]
  if kind == "line":
    x1 = float(spec.get("x1_mm", 0.0))
    y1 = float(spec.get("y1_mm", 0.0))
    x2 = float(spec.get("x2_mm", 10.0))
    y2 = float(spec.get("y2_mm", 0.0))
    dx, dy = (x2 - x1) * 0.001, (y2 - y1) * 0.001
    length = math.hypot(dx, dy)
    ux, uy = (dx / length, dy / length) if length >= 1e-9 else (1.0, 0.0)
    return [{
        "btType": "BTMSketchCurveSegment-155",
        "entityId": eid,
        "startPointId": f"{eid}.start",
        "endPointId": f"{eid}.end",
        "startParam": 0.0,
        "endParam": max(length, 1e-6),
        "isConstruction": is_const,
        "geometry": {
            "btType": "BTCurveGeometryLine-117",
            "pntX": x1 * 0.001,
            "pntY": y1 * 0.001,
            "dirX": ux,
            "dirY": uy,
        },
    }]
  if kind == "circle":
    cx = float(spec.get("cx_mm", 0.0))
    cy = float(spec.get("cy_mm", 0.0))
    radius = float(spec.get("radius_mm", spec.get("diameter_mm", 20.0) / 2.0))
    return [{
        "btType": "BTMSketchCurve-4",
        "entityId": eid,
        "centerId": f"{eid}.center",
        "isConstruction": is_const,
        "geometry": {
            "btType": "BTCurveGeometryCircle-115",
            "xCenter": cx * 0.001,
            "yCenter": cy * 0.001,
            "xDir": 1.0,
            "yDir": 0.0,
            "radius": radius * 0.001,
            "clockwise": False,
        },
    }]
  if kind == "arc":
    cx = float(spec.get("cx_mm", 0.0))
    cy = float(spec.get("cy_mm", 0.0))
    radius = float(spec.get("radius_mm", 10.0))
    start_rad = math.radians(float(spec.get("start_deg", 0.0)))
    end_rad = math.radians(float(spec.get("end_deg", 180.0)))
    return [{
        "btType": "BTMSketchCurveSegment-155",
        "entityId": eid,
        "startPointId": f"{eid}.start",
        "endPointId": f"{eid}.end",
        "centerId": f"{eid}.center",
        "startParam": start_rad,
        "endParam": end_rad,
        "isConstruction": is_const,
        "geometry": {
            "btType": "BTCurveGeometryCircle-115",
            "xCenter": cx * 0.001,
            "yCenter": cy * 0.001,
            "xDir": 1.0,
            "yDir": 0.0,
            "radius": radius * 0.001,
            "clockwise": bool(spec.get("clockwise", False)),
        },
    }]
  if kind == "rectangle":
    x1 = float(spec.get("x1_mm", -10.0))
    y1 = float(spec.get("y1_mm", -10.0))
    x2 = float(spec.get("x2_mm", 10.0))
    y2 = float(spec.get("y2_mm", 10.0))
    if "width_mm" in spec and "height_mm" in spec:
      cx = float(spec.get("cx_mm", 0.0))
      cy = float(spec.get("cy_mm", 0.0))
      hw = float(spec["width_mm"]) / 2.0
      hh = float(spec["height_mm"]) / 2.0
      x1, y1, x2, y2 = cx - hw, cy - hh, cx + hw, cy + hh
    return (
        _build_sketch_entity({
            "type": "line",
            "id": f"{eid}_b",
            "x1_mm": x1,
            "y1_mm": y1,
            "x2_mm": x2,
            "y2_mm": y1,
            "is_construction": is_const,
        })
        + _build_sketch_entity({
            "type": "line",
            "id": f"{eid}_r",
            "x1_mm": x2,
            "y1_mm": y1,
            "x2_mm": x2,
            "y2_mm": y2,
            "is_construction": is_const,
        })
        + _build_sketch_entity({
            "type": "line",
            "id": f"{eid}_t",
            "x1_mm": x2,
            "y1_mm": y2,
            "x2_mm": x1,
            "y2_mm": y2,
            "is_construction": is_const,
        })
        + _build_sketch_entity({
            "type": "line",
            "id": f"{eid}_l",
            "x1_mm": x1,
            "y1_mm": y2,
            "x2_mm": x1,
            "y2_mm": y1,
            "is_construction": is_const,
        })
    )
  raise ValueError(
      f"Unsupported sketch entity type {kind!r}. Supported: origin, point,"
      " line, circle, arc, rectangle."
  )


def _auto_rect_constraints(spec: Mapping[str, Any]) -> list[dict[str, Any]]:
  """Generates standard COINCIDENT + H/V constraints for a rectangle spec."""
  eid = str(spec.get("id") or spec.get("entity_id") or "ent_rectangle")
  b, r, t, l = f"{eid}_b", f"{eid}_r", f"{eid}_t", f"{eid}_l"
  cons: list[dict[str, Any]] = [
      _build_sketch_constraint({
          "type": "COINCIDENT",
          "id": f"{eid}_c1",
          "first": f"{b}.end",
          "second": f"{r}.start",
      }),
      _build_sketch_constraint({
          "type": "COINCIDENT",
          "id": f"{eid}_c2",
          "first": f"{r}.end",
          "second": f"{t}.start",
      }),
      _build_sketch_constraint({
          "type": "COINCIDENT",
          "id": f"{eid}_c3",
          "first": f"{t}.end",
          "second": f"{l}.start",
      }),
      _build_sketch_constraint({
          "type": "COINCIDENT",
          "id": f"{eid}_c4",
          "first": f"{l}.end",
          "second": f"{b}.start",
      }),
      _build_sketch_constraint(
          {"type": "HORIZONTAL", "id": f"{eid}_hb", "first": b}
      ),
      _build_sketch_constraint(
          {"type": "HORIZONTAL", "id": f"{eid}_ht", "first": t}
      ),
      _build_sketch_constraint(
          {"type": "VERTICAL", "id": f"{eid}_vr", "first": r}
      ),
      _build_sketch_constraint(
          {"type": "VERTICAL", "id": f"{eid}_vl", "first": l}
      ),
  ]
  if spec.get("width_expr"):
    cons.append(
        _build_sketch_constraint({
            "type": "LENGTH",
            "id": f"{eid}_len_w",
            "first": b,
            "expression": str(spec["width_expr"]),
        })
    )
  if spec.get("height_expr"):
    cons.append(
        _build_sketch_constraint({
            "type": "LENGTH",
            "id": f"{eid}_len_h",
            "first": r,
            "expression": str(spec["height_expr"]),
        })
    )
  if bool(spec.get("fix_corners", False)):
    cons.append(
        _build_sketch_constraint(
            {"type": "FIX", "id": f"{eid}_fix1", "first": f"{b}.start"}
        )
    )
    cons.append(
        _build_sketch_constraint(
            {"type": "FIX", "id": f"{eid}_fix2", "first": f"{r}.end"}
        )
    )
  return cons


def _build_sketch_constraint(spec: Mapping[str, Any]) -> dict[str, Any]:
  """Builds a BTMSketchConstraint-2 dict with Onshape sign-rule enforcement."""
  ctype = str(spec.get("type") or "").strip().upper()
  cid = str(spec.get("id") or f"con_{ctype.lower()}")
  first = str(spec.get("first") or spec.get("localFirst") or "")
  second = str(spec.get("second") or spec.get("localSecond") or "")
  expr = str(spec.get("expression") or spec.get("expr") or "")

  if ctype == "SYMMETRIC":
    raise ValueError(
        "Onshape BTMSketchConstraint-2 does not support 'SYMMETRIC'; use "
        "'MIDPOINT' or half-width 'DISTANCE' expressions instead."
    )
  if ctype in ("LENGTH", "DISTANCE", "RADIUS", "DIAMETER") and (
      _NEGATIVE_VAR_RE.match(expr) or expr.strip().startswith("-")
  ):
    raise ValueError(
        f"Onshape sketch {ctype} expression {expr!r} must be a positive "
        "magnitude (never '-#var'); set signed initial coordinates on entities."
    )

  if ctype == "COINCIDENT_ORIGIN":
    return {
        "btType": "BTMSketchConstraint-2",
        "constraintType": "COINCIDENT",
        "entityId": cid,
        "parameters": [
            {
                "btType": "BTMParameterString-149",
                "parameterId": "localFirst",
                "value": first,
            },
            {
                "btType": "BTMParameterQueryList-148",
                "parameterId": "externalSecond",
                "queries": [{
                    "btType": "BTMIndividualQuery-138",
                    "deterministicIds": ["IB"],
                }],
            },
        ],
    }

  params: list[dict[str, Any]] = []
  if first:
    params.append({
        "btType": "BTMParameterString-149",
        "parameterId": "localFirst",
        "value": first,
    })
  if second:
    params.append({
        "btType": "BTMParameterString-149",
        "parameterId": "localSecond",
        "value": second,
    })
  if ctype in ("LENGTH", "DISTANCE"):
    params.append({
        "btType": "BTMParameterEnum-145",
        "enumName": "DimensionDirection",
        "parameterId": "direction",
        "value": str(spec.get("direction") or "MINIMUM").upper(),
    })
    params.append({
        "btType": "BTMParameterQuantity-147",
        "expression": expr,
        "parameterId": "length",
    })
  elif ctype in ("RADIUS", "DIAMETER"):
    params.append({
        "btType": "BTMParameterQuantity-147",
        "expression": expr,
        "parameterId": "length",
    })
  elif ctype == "ANGLE":
    params.append({
        "btType": "BTMParameterQuantity-147",
        "expression": expr,
        "parameterId": "angle",
    })

  return {
      "btType": "BTMSketchConstraint-2",
      "constraintType": ctype,
      "entityId": cid,
      "parameters": params,
  }


def _extract_variable_references(expression: str) -> list[str]:
  """Extracts unique `#variable` names referenced in an Onshape expression."""
  if not expression:
    return []
  stripped = _QUOTED_STR_RE.sub("", expression)
  refs: list[str] = []
  seen: set[str] = set()
  for ref in _VAR_REF_RE.findall(stripped):
    if ref not in seen:
      seen.add(ref)
      refs.append(ref)
  return refs


def _find_dependency_cycle(
    nodes: Sequence[str],
    deps_by_node: Mapping[str, Sequence[str]],
) -> list[str]:
  """Finds one concrete dependency cycle path among `nodes`."""
  remaining = set(nodes)
  visit_state: dict[str, int] = {}  # 1 = visiting, 2 = done
  path: list[str] = []
  path_index: dict[str, int] = {}

  def _dfs(node: str) -> list[str]:
    visit_state[node] = 1
    path_index[node] = len(path)
    path.append(node)
    for dep in deps_by_node.get(node, ()):
      if dep not in remaining:
        continue
      state = visit_state.get(dep, 0)
      if state == 1:
        return path[path_index[dep] :] + [dep]
      if state == 0:
        found = _dfs(dep)
        if found:
          return found
    path.pop()
    path_index.pop(node, None)
    visit_state[node] = 2
    return []

  for node in nodes:
    if visit_state.get(node, 0) == 0:
      found = _dfs(node)
      if found:
        return found
  return []


def _order_and_validate_variable_studio_payload(
    payload_vars: Sequence[Mapping[str, Any]],
    *,
    external_var_names: frozenset[str] = frozenset(),
) -> tuple[list[dict[str, Any]], bool, dict[str, list[str]], list[str]]:
  """Topologically orders Variable Studio rows and validates `#variable` refs.

  Uses Kahn's algorithm with a min-heap keyed by original index so variables
  referenced via `#name` always precede variables that reference them while
  preserving the caller's relative ordering on ties.

  Args:
    payload_vars: Candidate Variable Studio variable entries to POST.
    external_var_names: Variable names available from referenced/linked Variable
      Studios that are valid `#ref` targets even though they are not part of
      this studio's own POST body.

  Returns:
    Tuple of `(ordered_vars, was_reordered, missing_refs_by_var, cycle_path)`.
  """
  dedup_by_name: dict[str, dict[str, Any]] = {}
  ordered_names: list[str] = []
  unnamed_entries: list[dict[str, Any]] = []
  for raw_item in payload_vars:
    item = dict(raw_item)
    vname = str(item.get("name") or "").strip()
    if not vname:
      unnamed_entries.append(item)
      continue
    if vname not in dedup_by_name:
      ordered_names.append(vname)
    dedup_by_name[vname] = item

  name_to_idx = {name: idx for idx, name in enumerate(ordered_names)}
  defined_names = set(ordered_names) | set(external_var_names)

  missing_refs_by_var: dict[str, list[str]] = {}
  deps_by_node: dict[str, list[str]] = {name: [] for name in ordered_names}
  dependents: dict[str, list[str]] = {name: [] for name in ordered_names}
  indegree: dict[str, int] = {name: 0 for name in ordered_names}

  for vname in ordered_names:
    expr = str(dedup_by_name[vname].get("expression") or "")
    refs = _extract_variable_references(expr)
    missing = [ref for ref in refs if ref not in defined_names]
    if missing:
      missing_refs_by_var[vname] = missing
    for ref in refs:
      if ref in name_to_idx:
        deps_by_node[vname].append(ref)
        dependents[ref].append(vname)
        indegree[vname] += 1

  ready_heap: list[tuple[int, str]] = [
      (name_to_idx[name], name) for name in ordered_names if indegree[name] == 0
  ]
  heapq.heapify(ready_heap)
  sorted_names: list[str] = []

  while ready_heap:
    _, curr = heapq.heappop(ready_heap)
    sorted_names.append(curr)
    for dependent in dependents[curr]:
      indegree[dependent] -= 1
      if indegree[dependent] == 0:
        heapq.heappush(ready_heap, (name_to_idx[dependent], dependent))

  if len(sorted_names) < len(ordered_names):
    remaining_nodes = [name for name in ordered_names if indegree[name] > 0]
    cycle_path = _find_dependency_cycle(remaining_nodes, deps_by_node)
    if not cycle_path:
      cycle_path = remaining_nodes + [remaining_nodes[0]]
    original_list = [dedup_by_name[n] for n in ordered_names] + unnamed_entries
    return original_list, False, missing_refs_by_var, cycle_path

  was_reordered = sorted_names != ordered_names
  sorted_payload = [dedup_by_name[n] for n in sorted_names] + unnamed_entries
  return sorted_payload, was_reordered, missing_refs_by_var, []
