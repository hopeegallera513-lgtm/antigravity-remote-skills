---
name: explore-designs
description: >-
  Designs new app or website screens and explores design directions in Stitch:
  a new screen, 2 to 10 side-by-side layout options or variants, multi-step
  flows, user journeys, or site maps from a description, PRD, sketch, or
  captured screen, with trade-offs and a recommended direction. Use when the
  user wants a new app or website screen, layout options, alternatives,
  variants, a flow, or wireframes before building, for a new feature or an
  existing product. Don't use for a small change to one existing screen (use
  edit-design), a review only (use design-critique), capturing an existing app
  (use code-to-design), building code (use design-to-code), multi-card
  comparison boards, moodboards, posters, or uploads (use visual-boards), or
  16:9 slide decks (use slide-decks).
---

# Explore designs

Use Stitch as a divergent design partner before writing production code: compare
options side by side, map flows, and settle on a direction. The design agent
does the designing; your job is a sharp brief and clear trade-offs.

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

-   The user wants a new app or website screen, or is deciding *what* to build
    or how a feature should look and would benefit from seeing options before
    code.
-   A PRD, spec, sketch, or screenshot needs to become wireframes or screens.
-   A critique or implementation exposed a structural problem worth
    re-exploring.

## Workflow

1.  **Anchor in context**: for an existing product, attach its `DESIGN.md` and
    any captured screens (use `code-to-design` first if nothing is on the canvas
    yet) and say what must stay the same, such as the app shell and navigation.
    For something new, attach the PRD, sketch, or reference images.
2.  **Brief the direction**: in one message, ask the design agent for the
    screen, for the number of options (2 to 10) and the axis they should differ
    on (for example navigation, density, or how much is shown up front), or for
    the flow, journey, or site map with its steps. Name the device or frame
    size.
3.  **Compare and recommend**: check the results against the brief, show the
    options side by side inline, then give one line of trade-offs per option and
    a concrete recommendation. Ask which direction to take.
4.  **Next step**: refine the chosen option with `edit-design` for small changes
    or another exploration round for bigger ones, review it with
    `design-critique`, or build it with `design-to-code`.
