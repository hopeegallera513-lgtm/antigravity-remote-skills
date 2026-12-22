# Deep Review

Interactive follow-up Q&A, comment triage, citation verification repair, and
safe manuscript revisions for peer reviews exported from
[Deep Review](https://research.google/deepreview).

## What This Plugin Does

When you click **Open in Antigravity** from a completed Deep Review report, Deep
Review exports a dedicated Google Drive folder containing your manuscript
snapshot, full Markdown report, and structured comments JSON (preserving which
comments you dismissed). This plugin teaches Antigravity how to:

-   **Triage comments interactively** by generating both a structured Markdown
    triage artifact (grouped by severity for native inline comments) and a
    self-contained HTML comments viewer with search, severity filters, dismissed
    toggles, and one-click copy for suggested edits and BibTeX entries.
-   **Answer grounded follow-up questions** referencing exact pages, sections,
    and verbatim quotes from your manuscript.
-   **Repair flagged citations** using retrieved metadata and ready-to-paste
    BibTeX entries.
-   **Draft manuscript revisions safely** without altering your original PDF or
    silently overwriting a live Google Doc without confirmation or a working
    copy.

## Requirements

Delegates Google Drive and Google Docs access to Antigravity's first-party
**Google Drive (`gdrive`)** and **Google Docs (`gdocs`)** plugins. No separate
OAuth setup is required. Includes both a local split-pane UI sidecar
(`sidecars/deep_review_viewer`) and a stdlib-only standalone HTML viewer builder
(`skills/deep-review/scripts/build_viewer.py`) for environments without
sidecars.
