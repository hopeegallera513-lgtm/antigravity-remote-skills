---
name: code-to-design
description: >-
  Brings an existing local or running web app (React, Vite, Next.js, Angular,
  Vue, Svelte, or static HTML) into Stitch as editable screens on the canvas,
  so redesign and exploration start from the real product. Use when the user
  wants to capture, import, save, or upload their app, a localhost page, or
  local HTML files into Stitch. Don't use for extracting only DESIGN.md tokens
  (use design-md), generating new options for a feature (use
  explore-designs), or turning Stitch designs into code (use design-to-code).
---

# Code to design

Put the user's real UI on the Stitch canvas as editable screens, so critique and
exploration start from what ships instead of a blank page.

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

-   The user wants to redesign, explore, or review an app that already exists.
-   They want a shared visual snapshot of their current UI on the canvas.
-   Capture beats describing: never ask the design agent to recreate an existing
    app from a written description.

## Workflow

1.  **Confirm the scope**: which app, which routes or pages, and whether a dev
    server is already running. Ask before starting a dev server or running any
    repo script, and only do so in a repository the user trusts.
2.  **Capture**: follow the CLI skill's code-to-design and capture references to
    capture each route as HTML. Keep the repository clean: do not edit source
    files to get past sign-in screens or write capture scripts into the repo. If
    a sign-in wall blocks a page, ask the user to sign in in the browser or skip
    that page.
3.  **Upload and lay out**: confirm the list of screens with the user before a
    batch upload, then upload them to a Stitch project (new or the one the user
    names) and place them side by side, named by route.
4.  **Match tokens**: if the project has no `DESIGN.md` yet, use the `design-md`
    skill so later variations match the captured app.
5.  **Report and hand off**: show the captured screens inline, list what was
    captured (and anything skipped), and offer next steps: `explore-designs` for
    new options or `design-critique` for a review.
