# Science Visualization Priority Rules

For any science visualization task, except Mass Spec, **prefer the interactive
viewers (MCP Apps or sidecars)** (e.g. Biomolecular Structure Viewer) over
static image generation, Generative UI, or text-based representations. The
interactive viewers provide a live experience that the user can explore
directly.

## Key Rules

-   Only fall back to other visualization skills (e.g. `pymol`) when no
    interactive viewer can do what the user needs.

-   **Do not use the Biomolecular Structure Viewer
    (`biomolecular-structure-viewer`) for mass spectrometry tasks.** For mass
    spectrometry analysis, use 2D chemical depictions rather than invoking the
    3D biomolecular structure viewer.

-   **Surface a sidecar link when the viewer is a sidecar.** Whenever the agent
    loads or updates a visualization in a sidecar viewer (i.e. its skill
    provides a `sidecar://` link), it **MUST** include that viewer's
    `sidecar://` pill link in the chat response so the user can open the viewer
    panel with one click. Copy the exact link given in the viewer's skill; don't
    read sidecar files to build it. MCP App viewers open automatically when you
    call their tools and do not use `sidecar://` links.
