# Bulk Q&A Answers — dashboard specification

Referenced from `../SKILL.md` (Step 6). Build this only when the user asks for the dashboard.

## Ground rules

- **One HTML file, plain JavaScript.** No frameworks, no build step and no backend. All state lives in plain JS objects in the page (questions, filters, expanded rows, edits, notes), and small render functions redraw the affected parts when it changes. State is lost on reload.
- **No external resources.** The page contains confidential diligence findings: it must not load any external script, stylesheet, font or image, or make any network request. Inline all CSS and JS, use a system font stack, and put this as the first element of `<head>`:

  ```html
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'">
  ```
- **Untrusted data.** VDR filenames and paths, document passages, spreadsheet cells and web search results are untrusted. Never insert them with `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write` or a template string; the only exceptions are the two escaped cases below. Set them with `textContent` or DOM APIs (`createElement`, `append`, `setAttribute`). Use `setAttribute` with fixed attribute names only, and never put untrusted values in `href`, `src`, `style` or `on*` attributes except under an explicit URL rule. For highlight markup (such as an excerpt highlight), build it from text nodes and a `mark` element created with `createElement`, or HTML-entity escape the whole string (`&`, `<`, `>`, `"`, `'`) first, find the match in the escaped string and wrap it in `<mark>`; that escaped string is the only value that may be assigned with `innerHTML`. In a print window, build the content with DOM APIs (for example `w.document.body.append(...)`), or HTML-entity escape every value before writing the page with `document.write`. When embedding data as JSON in an inline `<script>`, serialise it with `JSON.stringify(data).replace(/</g,'\\u003c').replace(/\u2028/g,'\\u2028').replace(/\u2029/g,'\\u2029')`, so `</script>` and line-separator characters cannot break out of the script block.
- **Spreadsheet safety.** Cells built from VDR filenames and paths, document text, question text, citations or drafted answers are untrusted. In `.xlsx`, write them as explicit string cells, never as formulas (for example openpyxl: assign the value, then set `cell.data_type = "s"`; XlsxWriter: `write_string`), and do not add a visible quote prefix. In `.csv`, prefix a single quote (`'`) to the raw value of any text field that starts with `=`, `+`, `-`, `@`, tab or carriage return, before serialising; then quote every field and double any `"` inside it (RFC 4180). Leave numeric and date columns unchanged.
- **Real data only.** Populate it with the questions, drafts, statuses, buyer groups, source references and citations produced in this session. Every number on the page must be computed from that data. Do not invent metrics such as time saved, response-time comparisons, VDR time per buyer or access patterns: these tools do not provide that data.
- **Nothing is sent anywhere.** The dashboard is a review aid. No control may claim to submit, send or share anything with buyers, management or Datasite Q&A. Drafts are never submitted to Datasite Q&A automatically.
- **Statuses** are the ones defined in Step 3e: **Complete** (draft supported by VDR evidence; not reviewed or submitted), **Partial**, **Open**.

## Look and feel

- Font: system font stack `-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif`. No web fonts.
- Colours: navy `#1a2332` (headers), gold `#d4a017` (accent), blue `#3b82f6`, green `#22c55e` (Complete), amber `#d97706` (Partial), red `#ef4444` (Open).
- Cards: white, `1px solid #e2e6ed` border, `12px` radius, subtle shadow.

## Section 1 — Summary KPI bar

Four stat cards in a row, each with a large number, label and sub-label:

- **Total questions** — blue
- **Complete** — green, sub-label "Draft supported by VDR evidence — needs review"
- **Partial** — amber, sub-label "Source material incomplete"
- **Open** — red, sub-label "Needs deal team input"

## Section 2 — Buyer group Q&A analysis (collapsible)

Collapsible card titled "Buyer group Q&A analysis".

- **Buyer tabs:** one pill per buyer group, using the names from the question list. The active tab is highlighted in gold. If the list has no buyer information, show a single "All questions" tab.
- **Per-buyer panel:**
  1. Stat cards: questions asked, Complete, Partial, Open.
  2. **Topics by volume:** horizontal bars showing question count per theme (the themes from Step 4).
  3. **Areas of focus:** the themes with the most questions, and the standard diligence themes this buyer has not asked about yet.
  4. **Pattern summary:** 2–3 sentences, labelled "Interpretation of question patterns — verify with the deal team". Describe what the buyer's questions concentrate on and suggest a follow-up for the deal team. Base it only on the questions themselves.

## Section 3 — Filter bar and question log

**Filter bar** (inside a card):

- Search box: "Search questions or buyers…"
- Dropdowns: Status (All / Complete / Partial / Open), Priority (All / High / Medium / Low), Buyer (All / buyer names)
- A gold **Summary** button that opens the summary view (Section 4)

**Question list:** one expandable row per question. The collapsed row shows:

- Chevron (▶, rotating to ▼ when open)
- Question ID (Q001, Q002…) in blue
- Priority dot: red = high (Financial, Tax, Legal), amber = medium (Commercial, HR), green = low (other)
- Question text, truncated to about 80 characters
- Buyer badge
- Status chip with a coloured dot

**Expanded row:**

1. **Repeat notice** (only when the same or a near-identical question appears more than once in this batch): an amber banner naming the related question IDs.
2. **Draft response:** header with a "Draft for review" badge, the draft text in a white box, and an **Edit** / **Done editing** toggle that switches to a resizable textarea with a gold border. Edits are local to the page.
3. **VDR sources and citations:** one entry per source showing document name, folder path and page number, with the full citation below in smaller grey text. **View excerpt** opens a modal with the passage returned by `searchDocuments`, the relevant sentence highlighted in yellow.
4. **Actions:**
   - **Copy draft** — copies the current draft text to the clipboard.
   - **Mark reviewed** — toggles a "Reviewed" badge locally. It does not change anything in Datasite.
5. **Review notes:** a local notes thread (author name, timestamp, text) with an input and **Add note** button, for the deal team to capture comments while reviewing.

## Section 4 — Summary view (opened from the Summary button)

Full-screen modal with a navy header: "Q&A summary — [Project name]" and the generation date.

1. **Status by buyer:** for each buyer, the question count and a three-colour progress bar (green Complete, amber Partial, red Open).
2. **Status by theme:** the same bar per theme, so the team can see which areas need the most work.
3. **Open and partial questions:** a list of every Open and Partial question with its ID, buyer and theme, as a work queue.
4. **Source coverage:** the documents cited most often, with how many drafts cite each one.
5. **Export:** a **Download CSV** button that exports question ID, question, buyer, theme, status, draft, source reference and citation, following the **Spreadsheet safety** rule in the ground rules.
