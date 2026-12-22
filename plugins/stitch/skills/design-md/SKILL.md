---
name: design-md
description: >-
  Creates, extracts, and applies a Stitch project's DESIGN.md so Stitch
  designs match a product's real colors, type, spacing, and components. Use
  when the user specifically wants a DESIGN.md or design system in Stitch
  extracted from their frontend code (CSS, Tailwind, theme files), a brand
  guide, or a live website, wants to update DESIGN.md, or wants existing Stitch
  screens restyled to match it. Don't use for capturing or importing existing
  apps, HTML pages, or routes into Stitch as editable screens (use
  code-to-design), architecture or engineering design docs (including a repo
  design.md about system design), posters, moodboards, brand kits, or social
  posts (use visual-boards), 16:9 slide decks (use slide-decks), generating new
  screens or variants (use explore-designs), or implementing designs in code
  (use design-to-code).
---

# DESIGN.md in Stitch

Ground Stitch in the product's real design system before designing anything, so
every screen the design agent makes matches what already ships.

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

-   The user has an existing app or brand and wants Stitch designs to match it.
-   A `code-to-design` capture or `explore-designs` run is about to start and
    the project has no `DESIGN.md` yet.
-   The product's tokens changed and Stitch screens should follow.

## Workflow

1.  **Pick the source**:
    -   *Frontend code*: extract `DESIGN.md` statically, following the CLI
        skill's `DESIGN.md` extraction reference. Read files only: never install
        packages or run builds, dev servers, or repo scripts for this.
    -   *Brand guide, logo, or style doc*: upload it to the project and ask the
        design agent to write `DESIGN.md` from it.
    -   *Live website*: capture a page with the CLI (see `code-to-design`) and
        ask the design agent to derive `DESIGN.md` from it.
2.  **Put it in the project**: save `DESIGN.md` to the Stitch project and place
    it on the canvas as a design system node, as the CLI skill describes. Offer
    to keep a copy in the repo (for example `.stitch/DESIGN.md`) only if the
    user wants one.
3.  **Apply it**: when `DESIGN.md` changes, send it to the design agent as
    context and ask it to restyle the affected screens in one message.
4.  **Report**: summarize the main tokens found (palette, type, spacing, key
    components) in two or three lines and show the restyled screens inline.
