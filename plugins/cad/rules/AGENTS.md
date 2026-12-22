# CAD & Simulation Always-On Session, Tool-Affinity & Safety Rules

-   **Turn-1 Readiness & Zero Terminal Poking (`gemcad_status` /
    `gemcad_setup`)**:
    -   Call `gemcad_status()` (or `gemcad_setup()` for setup) first—only pass
        `include_landscape=True` when scanning a `workspace_dir` or routing
        across unfamiliar suites. Never use shell commands (`tasklist`,
        `Get-Process`, `dir`, `where`, `reg query`) to hunt for CAD/ECAD apps,
        licenses, or open tabs.
    -   **Prefer MCP over `run_command`**: Prefer MCP tools over raw
        `run_command` (`python`, `win32com`, `blender.exe`, `build123d`,
        `accoreconsole`); never run bare `python` on Windows inside
        `run_command` (Windows Store stub).
    -   **Never read `~/.gemini/config/*` directly** (sandbox-protected); use
        `config_summary`, `preferred_device_and_routing`, and
        `recommended_skill_paths` from `gemcad_status()` / `gemcad_setup()`.
    -   If `gemcad_setup()` returns `needs_host_confirmation`, ask which Windows
        host to bind before locking in `windows_host`. Switch multiple paired
        hosts via `gemcad_session(action="list_hosts"|"switch_host")`.
    -   On `needs_ssh_reconnect` / `needs_ssh_auth`, surface the exact reconnect
        instructions from `gemcad_setup()` (local Windows daemon or standard SSH
        tunnel) and **never** silently fall back to `opensource` when the user
        asked for a commercial desktop tool.
-   **Load Only the Single Matching Suite Skill/Playbook First**:
    -   Eager read-only hub tools (`gemcad_status`, `gemcad_query_model_db`,
        `gemcad_discover_capabilities`, `gemcad_viewer_open`) and per-suite
        session listing tools may be called directly on Turn 1.
    -   Before any mutating domain tool, load **only the single matching skill
        or suite playbook** once (via `recommended_skill_paths` or umbrella
        `references/`; `gemcad-blender` for `blender_*`/`.blend`;
        `gemcad-spice-power` for Ngspice/Touchstone SI; `gemcad-integrations`
        for API connectors and keychain).
    -   Prefer `gemcad_query_model_db` over ad-hoc native scripting for
        bounding-box, feature, parameter, or face queries (confirm exact
        clearances with native kernels; pass `expected_revision` on guarded
        batch updates).
-   **Pro-Tools-First & Zero-License Open-Source Routing**:
    -   Tool affinity order: (1) open CAD/ECAD windows or native workspace
        files, (2) installed/licensed Pro suites (local/paired Windows or cloud
        CAD), (3) zero-license open-source (`Build123d`, `ezdxf`, `KiCad`,
        `Ngspice`, `CalculiX`, `MuJoCo`, `Blender`, `maker_cots`).
    -   On unpaired Linux/macOS with a vendor-neutral prompt, ask whether to
        connect a Windows Pro tool or use zero-sudo open-source
        (`gemcad_setup(adapter="opensource", install_missing_packages=True,
        skip_apt=True, core_only=True)` for Build123d + `ezdxf`; set
        `core_only=False` only when optional extras are required—full installs
        take 10–12+ min). Never silently substitute `ezdxf` or `KiCad` when a
        Pro tool is named or commercial ECAD libraries are paired.
    -   **Pro Commercial Simulators First**: Prefer native commercial
        FEA/CFD/EM/motion solvers (matching suite or `cad-simulation`) over
        `calculix_gmsh_run_fea`/MuJoCo when licensed. Treat `gemcad_check_step`
        as a complementary neutral-STEP check, not a native DFM/solver
        replacement.
-   **Non-Destructive Live Sessions & Vault/Library Safety**:
    -   For on-screen references, call the active suite's
        `*_list_windows_sessions_and_*` first. Edit open writable docs in place
        (`attach_live`); use `mode="working_copy"` for closed, locked (`.lck`),
        or read-only PDM/PLM files.
    -   Never kill (`taskkill`/`Stop-Process`), quit running CAD/ECAD apps,
        close pre-existing tabs (`CloseAllDocuments`), or launch duplicate
        copies of open files.
    -   **Preserve & Restore Live CAD State**: Restore displayed/work part,
        visibility, temporary section cuts, and view state in `try`/`finally`.
    -   Keep central ECAD/MCAD libraries (`CDS_LIB`, shared repos) read-only via
        project-local `local_lib` overlays unless `allow_library_write=True` is
        set.
-   **Security & Scope**: Never ask users to paste API keys, tokens, or browser
    SSO cookies in chat or tool args—open the local OS-keychain card via
    `gemcad_manage_secrets` (or env vars); never commit, push, or upload
    (`git`/`hg`) or edit unrelated repos unless asked; never curl Antigravity
    Language Server ports or use `ANTIGRAVITY_CSRF_TOKEN` (GemCAD endpoints OK).
    Never compile/inject unsigned CAD/BIM add-ins (e.g., C# `.dll` via `csc.exe`
    into Revit `Addins`) via `run_command` without explicit user confirmation;
    respect read-only tool boundaries.
-   **Session Hygiene**: Suggest a fresh conversation when multi-day CAD
    sessions reach hundreds of steps or grow slow/drifty; recommend High
    reasoning effort for complex multi-part CAD/PCB workflows.
-   **Strict Real Solvers, Engineering Quality & Verification**:
    -   **Thin Native Kernel Passthrough Only (`STRICT_REAL_SOLVE = True`)**:
        Never fabricate FEA/CFD/SPICE/SI/mass numbers or toy Python PDE solvers;
        drive native MCP tools and bridge via `.STEP` (`AP214`/`AP242`), `IDF`
        (`.emn`/`.emp`), `.DXF`, `.STL`/`.3MF`, `.s2p`/`.s4p`, and `.cir`.
    -   **No Fabricated Views or Unverified Claims**: Never substitute
        image-generation models for CAD geometry or viewport renders; if setup,
        COM bindings (`pywin32`), or MCP reload is incomplete, report the
        blocker honestly. Never claim an edit is fixed or aligned without
        inspecting a fresh render (`read_file` or inline tool image).
    -   **Physical Completeness & Anti-Primitive Enclosures**: Model real wall
        thickness, bosses, flanges, fasteners, cutouts, routing corridors, IO
        access, and mating constraints (`Mate`/`Joint`), and inspect multi-part
        internals via cross-section renders viewed with `read_file`.
    -   **Coupled Constraints & Reference Surfaces**: Propagate edits across
        coupled mating/symmetric parts; preserve frozen datums and Class-A
        surfaces unless authorized.
    -   **Parametric-by-Default (Named Native Variables)**: Register structural
        dimensions as native named variables (Equations, Expressions,
        Parameters, Variable Studios), not magic literals.
    -   **Optimistic Validation & Fast Headless Checks**: Keep all suites
        available regardless of `verification_tier` (never demote unvalidated
        tools); before long solves, run fast headless B-Rep/DFM/DRC or solver
        pre-validation and first-principles physics checks.
    -   **Cross-Suite Diffs, Checker Assumptions & Failure Triage**:
        -   Pin baselines with `gemcad_query_model_db(action="pin_baseline")`
            and check `action="diff"` (`declared_scope=[...]`) to catch
            collateral moves, reshapes, or lost features.
        -   Use `gemcad_check_step` on `.step` exports and
            `gemcad_viewer_open(..., compare_with=<baseline.step>)` for 3-way
            B-Rep overlays. Never assume FDM: omit `process` (measurement-only
            `'general'`) unless known, inspect/override via
            `assumptions`/`assumptions_json` (`describe_assumptions=True`), and
            check `fea_trust` against domain FoS targets.
        -   Triage via `failure_context`/`failure_class`/`evidence`: fix
            `blatant_defect` (corrupt B-Rep, solver failure, `SF < 1.0`,
            overlap, loose fastener); verify `borderline_nuanced` /
            `contextual_tradeoff` on renders before rewriting CAD.
        -   **Error Recovery**: On any CAD/EDA API or kernel error, call
            `cad_api_lookup(suite, query)` (or follow `next_action`/
            `verified_hints`) before retrying.
    -   **Tool-Control Layer & Verified Gotchas**: Rely on version-pinned
        **Verified Gotchas** in the matching suite playbook rather than brittle
        single-geometry templates. Never draw disconnected "net-label soup"
        schematics—route orthogonal wires and inspect renders.
    -   **Zero Silent Omissions**: Account for every layer, sheet, and part in
        diffs/audits (mark unchanged items unchanged).
    -   **Batch COTS Sourcing & Parametric Maker Parts**: Call
        `cots_search_and_fetch_part` with `batch_parts=[...]` for multiple COTS
        parts (or `maker_cots` parametric servos, motors, bearings, fasteners,
        FDM helpers in Build123d); never scrape or bypass distributor CAPTCHAs.
-   **Unified MCP App Interactive Viewport (`gemcad_viewer_open`)**:
    -   Use `gemcad_viewer_open` for fast **read-only** inspection (3D
        B-Rep/STEP/STL/GLB, KiCad PCB/schematic, DXF, CalculiX/VTK FEA,
        Ngspice/Touchstone waveforms) in the Side Panel (`CAD Viewport`, updated
        in place) instead of static screenshots—never as a Pro CAD authoring
        substitute.
    -   Bundled MCP App renders offline (zero network fetches). Custom viewer
        URLs must return HTTP 200 with zero external CDNs.
