---
name: cad-mcad
description: >-
  Commercial desktop and cloud mechanical 3D CAD: parametric parts, assemblies,
  drawings, sheet metal, CAM, FEA, and PDM workflows. Use for native MCAD files,
  live desktop sessions, or cloud CAD documents; don't use when open-source CAD
  is explicitly requested.
metadata:
  publisher: google
---

# Mechanical CAD (`cad-mcad`)

Call `gemcad_status()` first to detect live sessions, paired hosts, and
`recommended_skill_paths`. Before calling mutating suite tools, read only the
single matching suite playbook returned in `recommended_skill_paths` (under
`references/` in this skill directory).

-   **Prefer MCP over `run_command`**: Use suite MCP tools instead of raw shell
    commands (`python`, `win32com`, `accoreconsole`) whenever MCP is available.
    Never run bare `python` on Windows inside `run_command` (it can launch the
    Windows Store stub).
-   **Honest blockers & visual sign-off**: Never substitute image-generation
    models for CAD geometry or viewport renders; if setup, COM bindings (e.g.,
    `pywin32`), or MCP reload is incomplete, report the blocker honestly. Never
    claim a geometry edit is fixed or aligned without inspecting a fresh render
    (`read_file` or inline tool image).
-   **Read-only & add-in safety**: Do not compile or inject unsigned desktop
    CAD/BIM add-ins (e.g., C# `.dll` via `csc.exe` into Revit `Addins`) via
    `run_command` without explicit user confirmation.
