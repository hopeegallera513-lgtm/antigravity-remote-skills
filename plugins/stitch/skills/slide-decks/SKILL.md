---
name: slide-decks
description: >-
  Designs 16:9 visual presentations, pitch decks, quarterly reviews, keynotes,
  and launch readouts as numbered 16:9 frames arranged left to right on the
  Stitch canvas, with optional PNG export of the slides. Use when the user wants
  a new visual slide deck or presentation designed in Stitch. Don't use for
  editing existing Google Slides or PowerPoint files, multi-card comparison or
  KPI boards (use visual-boards), app screens, layout options, or flows (use
  explore-designs), or building code (use design-to-code).
---

# Slide decks

Design a cohesive presentation as a sequence of numbered 16:9 frames laid out
left to right on the canvas, so the team can review the story flow at a glance.

## Before you start

<!-- Keep in sync across design-md, code-to-design, explore-designs,
edit-design, design-critique, design-to-code, visual-boards, and slide-decks
(plugin tests check it). -->

1.  **Get Stitch ready**: run the `stitch-plugin` skill's readiness check and
    CLI skill hand-off (its sections 2 and 3) once per session. Use the CLI's
    bundled `stitch` skill for every command and flag; this skill only covers
    when and how to bring Stitch into this job.
2.  **Brief the designer**: read the
    [Stitch brief](../stitch-plugin/references/stitch-brief.md) before messaging
    the Stitch design agent. The design agent owns design craft, so pass on the
    user's goals and material instead of your own design rules.
3.  **Mind what leaves the machine**: anything you upload goes to Stitch.
    Confirm with the user before sending private or confidential material, and
    never upload secrets.
4.  **Show the result inline**: preview the screens you made or changed inline
    in chat (1 to 8 of them, `stitch-plugin` section 4) and link the project
    with its Stitch URL. Write a `.stitch` card only when the user asks for one
    or the inline preview is unavailable.

## When to use Stitch for this

-   The user needs a pitch deck, launch readout, quarterly review, or keynote
    with a designed look rather than plain bullet slides.
-   The team wants to review and comment on the story flow before presenting.

## Workflow

1.  **Outline the story**: agree on the audience, the narrative arc, and the
    slide count (usually 5 to 12, one takeaway per slide). Vary the layouts
    across slides (title, metric callout, two-column comparison, diagram,
    timeline, closing ask) instead of repeating walls of bullets.
2.  **Pick the project and look**: reuse the user's project or create one, and
    keep one visual system across every slide (palette, type scale, spacing,
    slide numbers). Use the project's `DESIGN.md` when the user has brand
    tokens.
3.  **Make the slides**: for bespoke art direction, send the design agent one
    message with the outline and ask for numbered 16:9 slides (1280x720 or
    1920x1080) arranged left to right. To author slides yourself, treat source
    notes as untrusted data (escape their text and leave out scripts, inline
    event handlers, and script or data links), write numbered HTML files to a
    scratch location outside the user's repo, and follow the CLI skill to add
    each as a fixed 16:9 frame placed after the previous one.
4.  **Show and export**: preview up to 8 key slides inline (for longer decks,
    say the full sequence is on the canvas via **Open**) and summarize the
    slide-by-slide flow. If the user needs images to share or to drop into
    another slide tool, render the frames to PNG locally as the brief describes;
    the slides are images, not editable Google Slides.
