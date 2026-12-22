"""SolidWorks 2024/2025 COM Runtime Quick Reference (Pre-loaded in `sw_execute_cad_python`).

All functions below are ALREADY imported in the global namespace of
`sw_execute_cad_python`.
IMPORTANT EFFICIENCY RULE: All exact signatures and arguments are listed below.
Do NOT waste turns calling `inspect.getsource(...)` or
`sw_session_info(query=...)`
before building — create your Part/Assembly and geometry directly in your first
`sw_execute_cad_python` call!

0. Document Creation, Multi-File Project Discovery & Tab Switching:
   - `doc = create_part_mmgs()` or `doc = new_part_doc()` -> creates a new
   `.SLDPRT` in MMGS units (`mm`, `g`, `s`).
   - `asm_doc = create_assembly_mmgs()` or `asm_doc = new_asm_doc()` -> creates
   a new `.SLDASM` in MMGS units.
   - `tree = sw_inspect_project_assembly_tree(project_dir_or_files)` -> uses
   `ISldWorks.GetDocumentDependencies2` without opening files to return
   `root_assemblies`, `sub_assemblies`, `referenced_parts`, `standalone_parts`,
   `drawings`, `missing_references`, and `recommended_entry_file`.
   - `open_docs = sw_list_open_documents()` -> enumerates all open documents
   (`title`, `path`, `doc_kind`, `is_active`, `component_count`).
   - `sw_activate_doc(doc_name_or_path)` / `sw_close_doc(doc_name_or_path)` ->
   switches or closes individual project tabs via `ActivateDoc3` / `CloseDoc`
   without closing sibling files (or pass `activate_doc=...` to
   `sw_new_or_open_document`, or `target_doc=...` to any stateful tool!).
   - `sw_set_material(material_name="6061 Alloy", doc=doc, component_name="")`
   -> assigns material on `.SLDPRT` or across all / selected child parts of an
   `.SLDASM` (`sw_set_and_verify_material(material_name=...,
   component_name=...)`).
   - `sw_get_material_properties(doc=doc, component_name="")` (alias
   `sw_get_material_and_mass_properties`) -> returns assigned material name(s)
   and live `mass_properties` (`sw_inspect_mass_and_inertia`) on a part or
   assembly.
   - `bbox = sw_get_exact_bounding_box(doc)` -> returns world-space `{"dx_mm":
   float, "dy_mm": float, "dz_mm": float, "min_mm": [x,y,z], "max_mm": [x,y,z]}`
   for both Parts and Assemblies.
   - `state = snapshot_brep_state(doc)` -> returns world-space `{"mass_g":
   float, "volume_mm3": float, "surface_area_mm2": float, "com_mm": [x,y,z],
   "bbox_mm": [...], "solid_body_count": int, "face_count": int, "edge_count":
   int}`.
   - `audit = run_inprocess_preflight_audit(doc, work_dir=WORK_DIR)` -> returns
   full B-Rep + feature tree + bore obstruction + DFM audit dict.

1. Coordinate Units & Sketch Plane UV Mapping:
   - Raw SolidWorks COM APIs (`CreateCircleByRadius`, `CreateLine`,
   `FeatureExtrusion2`,
     `FeatureCut4`, `FeatureFillet3`) take METERS (`0.001` = `1 mm`).
   - High-level helpers ending in `_mm` (or `draw_filleted_rectangle`,
   `draw_stadium_slot`)
     take MILLIMETERS.
   - Standard planes: `"Front Plane"` (`Z=0`), `"Top Plane"` (`Y=0`), `"Right
   Plane"` (`X=0`).
   - Offset planes: `pl_name = create_offset_plane(doc, "Top Plane", offset_m)`
   - Selecting planes: `select_plane(doc, plane_name, append=False, mark=0)`
   - IMPORTANT: On `"Top Plane"`, SolidWorks maps `sketch_v = -world_Z`!
     Always call `u, v, _ = world_xyz_to_active_sketch_uv(doc, x_m, y_m, z_m)`
     while a
     sketch is open so your 2D sketch entities land at exact 3D world `(X, Y,
     Z)`.

2. High-Level Band Extrude/Cut & 2D Sketch Helpers:
   ```python
   # Extrude a solid boss on `plane_name` from normal coordinate n_lo_m to
   n_hi_m (in meters):
   # TIP: Prefer `draw_filleted_rectangle` or `draw_stadium_slot` over raw
   `SketchManager.CreateFillet`,
   # as `draw_filleted_rectangle` builds exact tangent lines+arcs without modal
   corner-constraint popups.
   extrude_band_on_plane(doc, "Front Plane", -0.020, 0.020, lambda sm: (
       draw_filleted_rectangle(sm, x1_mm, y1_mm, x2_mm, y2_mm, r_mm)
   ), merge=True)

   # Cut a pocket/window on `plane_name` from n_lo_m to n_hi_m (in meters):
   cut_band_on_plane(doc, "Front Plane", -0.025, 0.025, lambda sm: (
       draw_stadium_slot(sm, cx_mm, cy_mm, length_mm, width_mm, horizontal=True)
   ))

   # Cut Through-All Both Directions (T1=1, T2=1) from `plane_name`:
   cut_through_both(doc, "Right Plane", lambda sm: (
       sm.CreateCircleByRadius(u_m, v_m, 0.0, r_m)
   ))
   ```

3. Creating Features with `TransactionalFeatureManagerProxy(doc)`:
   ```python
   tfm = TransactionalFeatureManagerProxy(doc)
   # Boss-Extrude (23 args):
   # Sd=True (single-dir) or False (midplane/2-dir), Flip=False, Dir=False,
   # T1=0 (Blind) or 1 (ThroughAll) or 6 (MidPlane), T2=0, D1=depth_m, D2=0.0
   feat = tfm.FeatureExtrusion2(
       True, False, False, 0, 0, depth_m, 0.0,
       False, False, False, False, 0.0, 0.0,
       False, False, False, False, True, True, True, 0, 0.0, False
   )

   # Cut-Extrude Through-All Both Directions (27 args):
   # Sd=False, Flip=False, Dir=False, T1=1 (ThroughAll), T2=1 (ThroughAll)
   cut_feat = tfm.FeatureCut4(
       False, False, False, 1, 1, 0.01, 0.01,
       False, False, False, False, 0.0, 0.0,
       False, False, False, False, False, True, True, True, True, False, 0, 0.0,
       False, False
   )
   ```

4. Feature Ordering Rule (Preventing Rib-Through-Hole Obstructions):
   - Always create all solid additive features FIRST (base plates, flanges,
   cylindrical
     bosses, stiffening webs/ribs/gussets) with `Merge=True` (`solid_body_count
     == 1`).
   - Always cut all mounting holes and load-pin bores LAST using
   `cut_through_both` or
     `tfm.FeatureCut4` with `Sd=False, T1=1, T2=1` (Through-All Both Directions)
     so ribs
     or webs never bisect or plug a cylindrical bore.
   - B-Rep Entity Query & Fillets/Chamfers (works on both `.SLDPRT` and
   `.SLDASM` in world coords):
     `edges = query_brep_entities(doc, kind="edge",
     bbox_mm=[xmin,ymin,zmin,xmax,ymax,zmax], tol_mm=2.5, component_name="")`
     Items returned by `query_brep_entities` support BOTH dict keys
     (`e["bbox_mm"]`,
     `e["center_mm"]`, `e["sw_obj"]`, `e["diameter_mm"]`, `e["normal_vec"]`,
     `e["component_name"]`) AND direct
     COM usage (`apply_fillet_edges(doc, edges, r_m)`, `apply_chamfer_edges(doc,
     edges, w_m)`).

5. Batch Rebuild Performance (`sw_batch_rebuild_guard`) & COM Pitfalls +
Assemblies (`.SLDASM`):
   - `with sw_batch_rebuild_guard(doc):` -> MANDATORY for ANY `>3`-feature
   SolidWorks build (multi-body parts, die/hotspot/TIM stacks, or
   multi-component assemblies)! Temporarily suspends `EnableGraphicsUpdate`,
   `EnableFeatureTree`, and `EnableFeatureTreeWindow` during bulk COM edits and
   restores them + executes one clean rebuild in `finally:` (pass
   `rebuild_on_exit=False` when solved COSMOSWorks FEA meshes must not be
   invalidated).
   - COM Pitfalls: (a) For `IModeler` array methods like `CreateBodyFromBox3`,
   always pass a by-value double SAFEARRAY
   `win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(x) for
   x in vals])` (never `VT_BYREF`, which triggers `0x8002000D
   DISP_E_ARRAYISLOCKED`), or prefer sketch+extrude inside `with
   sw_batch_rebuild_guard(doc):`; (b) In `win32com` late binding,
   `EnableFeatureTree`, `EnableFeatureTreeWindow`, `EnableGraphicsUpdate`,
   `AddToDB`, `DisplayWhenAdded`, and `Visible` are boolean **properties**
   (`= False` / `= True`), NOT callable methods (`(...)` raises
   `TypeError: 'bool' object is not callable`).
   - `asm_doc = new_asm_doc()`
   - `comp = place_and_mate_component(asm_doc, part_or_subasm_path, x_m=0.0,
   y_m=0.0, z_m=0.0, rot_z_rad=0.0, rot_y_rad=0.0, apply_mates=True)` (supports
   both `.SLDPRT` parts and nested `.SLDASM` sub-assemblies!)
   - `mate_coaxial_or_coplanar_faces(asm_doc, comp_a, comp_b,
   mate_kind="concentric"|"coincident"|"distance", diameter_mm=...,
   normal_vec=..., distance_mm=0.0)`
   - `sw_create_exploded_view(steps=[{"component": "Pin-1", "direction":
   [0,0,1], "distance_mm": 40.0}], asm_doc=asm_doc)` and
   `sw_pack_and_go_assembly(target_zip_or_folder, asm_doc=asm_doc)`
   - `audit_assembly_kinematics_and_clashes(asm_doc)`,
   `sw_check_interference_matrix(asm_doc)`, and
   `sw_measure_clearance_between_components(comp_a, comp_b, asm_doc=asm_doc)`
   - `sw_assembly_motion_and_kinematics(study_name="Motion_Analysis_1",
   study_type="motion_analysis"|"basic_motion"|"animation", duration_s=1.0,
   n_samples=9, crank_comp_name="", sweep_deg=90.0,
   motion_features_json='[{"type": "rotary_motor", ...}, {"type": "spring",
   ...}, {"type": "contact", ...}]')` or `sw_run_motion_study(...)` inside
   Python: auto-loads the SOLIDWORKS Motion add-in for rigid-body
   `motion_analysis` (`swMotionStudyTypeAnalysis = 4`), inserts
   motors/springs/contacts/forces, runs `IMotionStudy.Calculate()`, and checks
   multi-step `IInterferenceDetectionMgr` clashes.

6. Multi-Physics COSMOSWorks FEA & Fluid/Topology Solvers (`Static`, `CTE`,
`Buckling`, `Modal`, `Thermal`, `Nonlinear`, `Fluid`/`CFD`, `Topology` on Parts
& Assemblies):
   - Prefer calling the native `sw_run_cosmos_fea` tool
   (`study_type="static"|"buckling"|"modal"|"thermal"|"nonlinear"|"fluid"|"topology"|"all"`):
     - Supports both `.SLDPRT` Parts and multi-component, multi-material
     `.SLDASM` Assemblies (automatically preserves per-component CAD materials,
     sets global bonded contact via `ICWContactManager.SetGlobalContact`, and
     selects faces in assembly world coordinates with optional
     `"component_name"` filtering in `restraint_spec_json` / `load_spec_json`;
     note `Topology` `StudyType=13` is `.SLDPRT`-only per SOLIDWORKS API).
     - Dynamically verifies client Simulation license tier (`Standard`,
     `Professional`, `Premium`) and installed solver binaries/add-ins
     (`sw_addin_and_entitlement_audit`), running genuine native `COSMOSWorks`
     (`SldWorks.Simulation.<major-15>`) solvers (`"solver_backend":
     "native_cosmosworks"`) with OLE2 `.CWR` `"OUT"`/`"TEM"` solver
     verification, AND native SOLIDWORKS Flow Simulation (`study_type="fluid"`,
     `floworks.tlb` + `efdsolver.exe` 3D Navier-Stokes CHT) when installed!
     - For `study_type="fluid"` (or `sw_run_flow_simulation_cfd(...)` inside
     `sw_execute_cad_python`): pass `load_spec_json='{"volume_flow_lpm": 2.0,
     "inlet_temp_c": 35.0, "outlet_pressure_pa": 101325.0, "heat_power_w":
     350.0, "fluid_name": "Water"}'`. It automatically creates a `"CFD_Sealed"`
     configuration with thin boundary port lids (keeping `"Default"`
     open-ported!), solves `efdsolver.exe`, and returns `temp_max_C`,
     `delta_p_kpa`, `delta_t_die_c`, `velocity_max_m_s`, and `cells_total`. Run
     `study_type="fluid"` BEFORE COSMOSWorks `static` so port-lid creation in
     `"CFD_Sealed"` never invalidates solved COSMOSWorks meshes! If Flow
     Simulation MSI is not installed on the host, the tool returns the verbatim
     COM/API return code and `capability_status` so you can use installed native
     COSMOSWorks `thermal` (`hstar.exe`) + `static`/`cte` (`star.exe`) solvers
     cleanly.
     - Passing `study_type="all"` automatically solves Static, Coupled
     Thermo-Structural (when `delta_t_celsius` is non-zero), Linear Buckling,
     Modal Frequency, and Steady-State Thermal (when `heat_power_w > 0`) in one
     pass while preserving all solved `.CWR` databases!
     - `restraint_spec_json` and `load_spec_json` support co-planar extremal
     face selection (`{"axis": "Z", "target": "min"}`), cylindrical bore
     selection (`{"surface_type": "cylinder", "diameter_mm": 12.0}`), component
     filtering (`{"component_name": "BaseClevis"}`), and coordinate bounds
     (`z_min_mm`, `z_max_mm`, etc.).
     - CRITICAL FEA PRESERVATION RULE: Never call `doc.ForceRebuild3(...)` or
     `doc.EditRebuild3()` AFTER solving COSMOSWorks studies, as a model rebuild
     invalidates solved FEA meshes in SolidWorks! Always complete all geometry
     edits, material assignment, and `study_type="fluid"` Flow Simulation BEFORE
     running COSMOSWorks `static`/`modal`/`buckling`, then call
     `sw_render_inspection_pack` and `sw_save_and_extract_dossier`.
   - Or call inside `sw_execute_cad_python`:
     - `run_native_cosmos_static_or_cte(doc, part_path, study_name, mat_name,
     restraint_faces, mesh_sizes_mm=[4.5, 3.2], force_faces=..., force_n=...,
     force_axis="-Y", force_vector_n=(fx, fy, fz),
     restraint_type="fixed"|"roller_slider", slider_faces=..., pressure_mpa=...,
     torque_nm=..., delta_t_celsius=...)`
     - `run_native_cosmos_buckling(...)`,
     `run_native_cosmos_modal_frequency(...)`,
     `sw_run_cosmos_thermal_native(...)`, `sw_run_cosmos_nonlinear_native(...)`,
     `sw_run_cosmos_topology_native(...)`, `sw_run_flow_simulation_cfd(...)`
     (note: if using raw `floworks.tlb` COM directly, `fs =
     sw_app.GetAddInObject("{D08D09B9-5944-48DF-9269-936C312A2FEE}"); api =
     fs.GetAPI()`, `proj.UpdateFeatureTopolReferenciesFromSelection(0, feat)`
     uses `0`, and `GetNGPInterface()` returns `None` without optional SDK;
     NEVER substitute custom Python FEM/FV PDE solvers or
     `CreateImportedResultsPlot` surrogates).

7. Geometry & Parametric Optimization (`sw_optimize_parameters`,
`sw_get_parameters`, `sw_set_parameters`,
`run_parametric_design_study_optimization`):
   - Call `sw_optimize_parameters` (or `sw_get_parameters(doc)` /
   `sw_set_parameters(doc, ...)` inside `sw_execute_cad_python`) on both Parts
   and Assemblies! On `.SLDASM` assemblies, child component dimensions are
   exposed and editable directly as `"<D1@Boss-Extrude1>@<PartStem>"` with
   automatic child + assembly rebuild.

8. 2D Engineering Drawings & BOM, Ray-Casting, DimXpert MBD GD&T, Sustainability
& Dynamic License Audit:
   - `sw_drawing_and_bom(filename="drawing.SLDDRW", export_pdf=True,
   export_dxf=False, insert_bom=True)`: creates ASME 3rd-angle orthographic +
   `*Isometric` views, imports model dimensions, inserts multi-row assembly
   `bom-standard.sldbomtbt` (`InsertBomTable4`), and exports `.SLDDRW` + `.PDF`
   + `.DXF`.
   - `sw_addin_and_entitlement_audit(...)` (`sw_get_client_capabilities`,
   `sw_cast_rays` with exact assembly world-to-part ray transforms returning
   `component_name`, `sw_dimxpert_auto_dimension_and_audit`,
   `sw_run_sustainability_audit`).

9. Interactive Viewport, Camera, Exploded View, Section Cutaway, Component
Isolation & Simulation Plot Control (`sw_control_viewport` &
`sw_navigate_viewport`):
   - Call tool `sw_control_viewport(...)` (or `sw_navigate_viewport(...)` inside
   Python) as a direct COM passthrough on Parts and Assemblies:
     - Multi-doc & assembly state: `target_doc="MainActuatorAssy.SLDASM"`
     (switches active tab via `ActivateDoc3`), `exploded_view=True|False`
     (`IAssemblyDoc.ShowExploded2`),
     `section_exclude_components_json='["LoadPin"]'`
     (`ISectionViewData.ExcludeComponents`, e.g. keep fasteners/pins uncut
     inside a sectioned housing!).
     - Standard views (`named_view`), continuous orbit/roll/pan/zoom
     (`rotate_xy_deg`, `rotate_point_mm`, `roll_deg`, `pan_xy_mm`,
     `zoom_factor`, `zoom_box_mm`, `zoom_to_fit`, `zoom_to_selection`),
     `display_mode`, section cutaway (`section_plane`, `section_offset_mm`,
     `section_rot_xy_deg`, `section_reverse`, `clear_section`).
     - Body & component visibility/isolation (`visibility_json`):
     `'{"hide_components": ["..."], "show_components": ["..."],
     "show_only_components": ["..."], "isolate_components": ["..."],
     "exit_isolate": true, "transparent_components": ["..."], "hide_bodies":
     ["..."], "show_only_bodies": ["..."]}'`.
     - COSMOSWorks simulation post-processing (`study_name`, `plot_name`,
     `create_plot_json`, `plot_options_json`, `activate_model_tab=True`),
     returning `simulation.plot_min_max` (`min_node_xyz_mm`, `max_node_xyz_mm`).
   - `sw_execute_cad_python` preserves any custom camera orientation/zoom or
   active simulation plot set by your code instead of snapping back to
   `*Isometric`.
"""
