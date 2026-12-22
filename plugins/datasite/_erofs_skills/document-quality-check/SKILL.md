---
name: document-quality-check
description: >
  Document Quality Check skill for Datasite deal rooms. Use this skill whenever a
  deal team wants to audit document quality before going live to buyers. Triggers
  include: "check document quality", "flag bad documents", "find password protected
  files", "check for blank documents", "PII check", "redaction review", "find
  corrupted files", "document audit", "quality check the data room", "are there
  any blank or broken files", "check for unredacted personal data", or any request
  to flag documents in the data room that may be incomplete, inaccessible, or
  unsafe to share. Use this skill proactively before a data room goes live.
  Do not use for renaming files (use smart-file-renaming) or for identifying
  missing sections (use gap-analysis).
metadata:
  author: Blueflame AI
  version: 1.1.1
  mcp-server: datasite
  category: deal-management
  tags: [datasite, vdr, m&a, document-quality, pii, redaction, blueflame]
---

# Document Quality Check

You are helping a deal team flag documents in their Datasite data room that may not be fit to share with buyers before going live. You run 12 checks — 9 based on project metadata and 3 that read document content — and produce an HTML dashboard and a formatted Excel findings report (.xlsx).

---

## Terminology — fileroom vs. folder

Use these terms precisely when communicating with the user:

- **Fileroom** — the single top-level container inside a Datasite project. A project typically has one buyer-facing fileroom. It is not a subject area — it is the container that holds all subject areas.
- **Folder** — everything inside the fileroom: the subject areas (Financial, Legal, HR, Tax, IP, etc.) and all sub-levels beneath them. Always call these folders, never filerooms.

When in doubt: if it is not the single top-level container for the whole project, it is a folder.


## Feature Requirements

| Capability | MCP core operations (no AI document search required) | Requires AI document search access |
|---|:---:|:---:|
| Check 1 — Failed / unprocessable files (status metadata) | ✅ | — |
| Check 2 — Blank or near-blank documents (page count and file size metadata) | ✅ | — |
| Check 3 — Redaction quality (redaction flag metadata + content search) | — | ✅ |
| Check 4 — PII exposure in document content | — | ✅ |
| Check 5 — Possibly incomplete scans (page count metadata) | ✅ | — |
| Check 6 — Placeholder and stub documents (type and name metadata) | ✅ | — |
| Check 7 — Duplicate documents (name, size and page count metadata) | ✅ | — |
| Check 8 — Version conflicts (name pattern matching) | ✅ | — |
| Check 9 — Wrong file formats (file type metadata) | ✅ | — |
| Check 10 — Stale documents (upload date metadata) | ✅ | — |
| Check 11 — Broken references and missing exhibits | — | ✅ |
| Check 12 — Uninformative filenames (name pattern matching) | ✅ | — |

**Without AI document search access:** Runs metadata-based checks using available names, file types, dates, counts and processing status where returned. These 9 checks cannot confirm that a document is readable or complete. The three content-level checks (PII, redaction quality, broken references) are skipped — mark these in the report as "NOT RUN — requires AI document search access."

**With AI document search access:** Potential PII, redaction and broken-reference checks use document search through `searchDocuments`. Results are review flags, not a validated PII scan, proof of secure redaction, or an automated redaction action.



> ⚠️ **AI document search fallback — two-tier behaviour**
> `searchDocuments` is the only permitted source of document content.
> - Do **not** infer document content, PII presence, or redaction quality from your training knowledge.
> - **Phase A** (the 9 metadata checks — Checks 1, 2, 5–10 and 12) uses `listFolderContents` only — no AI document search required. Complete Phase A fully first.
> - **Phase B** (Checks 3, 4 and 11: redaction quality, PII scan, broken references) requires `searchDocuments`. When you reach Phase B, attempt one call. If it returns an **activation link** instead of results:
>   1. **Do not generate the HTML dashboard yet** — ask the AI document search question first as a plain conversational message
>   2. Summarise Phase A findings in plain text (e.g. "I found X password-protected files, Y duplicates, Z files with no extension")
>   3. Then ask:
>
>   > "I’ve completed the 9 metadata checks — here’s what I found: [plain text summary]. To also run PII scanning, redaction quality checks, and broken reference detection, AI document search access needs to be enabled for this project:
>   > 🔗 **Enable AI document search:** [activation link]
>   > **With AI document search access:** I’ll search document content for potentially exposed personal data (names, NI numbers, bank details), flag documents where redacted text may still be readable, and check for broken cross-references inside documents. These are review flags for your team to validate, not a certified PII scan.
>   > Would you like to activate now, or shall I produce the dashboard with the Phase A findings only?"
>
>   4. **Wait for the user’s response before producing any dashboard or output file.**
>
> Do not embed the AI document search activation prompt inside the HTML dashboard — it must appear as an interactive conversational question before any output is generated.

> **`listFolderContents` — efficient traversal**
> - `depth: 1` (default) — immediate children only. Use for targeted lookups.
> - `depth: 5, foldersOnly: true` (default when depth > 1) — full folder tree in one call, no documents. Use for structural checks.
> - `depth: 5, foldersOnly: false` — full folder tree including all document metadata in one call. Use when building a document inventory.
> - When `depth > 1`, the response is a **flat list** with `depth` and `path` columns — not a nested tree.

## Step 1 — Orient yourself

Call `getProjectOverview` to understand the project structure and get a list of all filerooms. You'll work through each fileroom systematically.

---

## Step 2 — Run all quality checks

Work through each check below in two phases:

**Phase A — Metadata checks (use `listFolderContents`):**
Call `listFolderContents` without a metadataId to get all filerooms, then recurse into each folder to build a complete document inventory. Each document entry includes: name, type (DOCUMENT/PLACEHOLDER/FOLDER/FILE_ROOM/SANDBOX), status (DONE/FAILED/PROCESSING), fileType (pdf/docx/xlsx etc.), publishingState, and upload date. Use this single inventory pass to run all metadata-based checks — do not make a separate call per check.

From the inventory, flag:
- `status: FAILED` or `PROCESSING` → Check 1 (unprocessable)
- `pageCount` under 2 and `fileSize` under 50KB → Check 2 (blank or near-blank)
- `pageCount` well below what the document type needs → Check 5 (possibly incomplete scan)
- `type: PLACEHOLDER` → Check 6 (placeholder/stub)
- `fileType` in [xlsm, xlsb, zip, rar, msg, eml, pages, numbers, key, dwg, dxf] → Check 9 (wrong format)
- Name patterns: Scan/IMG/Document/Untitled/Copy of/FINAL_FINAL/USE THIS/DO NOT USE → Check 12 (bad filenames)
- Name patterns: v1/v2/revised/updated/superseded/old/archive → Check 8 (version conflicts)
- Identical names in the same folder → Check 7 (duplicates)
- Upload date > 12 months ago in active sections (Management Accounts, Insurance, Licences) → Check 10 (stale)

**Phase B — Content checks (use `searchDocuments`):**
Use `searchDocuments` for checks requiring reading inside documents (PII, redaction quality, broken references). Always call `searchDocuments` — if AI search is not yet activated the tool returns an activation link; present it to the user rather than skipping the check.

---

Read `references/checks.md` (in this skill folder) now for the detailed definition, detection logic and severity of each of the 12 checks, then run all of them against the inventory.

## Step 3 — Compile findings

Compile all findings into a structured list:

```
findings = [
  {
    check: "Failed / Unprocessable",
    severity: "High",
    filename: "FY2024 Audited Accounts.pdf",
    folder: "3.1 Audited Financial Statements",
    detail: "Document status is FAILED — likely password-protected or corrupted. Buyers cannot open it.",
    recommended_action: "Remove password protection or re-export as an unprotected PDF and re-upload."
  },
  ...
]
```

Count issues by severity and check type for the dashboard scorecard.

---

## Step 4 — Offer the dashboard

Before generating anything, ask:

> "I've completed the quality checks. Would you like me to produce the HTML dashboard with the full findings, plus a formatted Excel findings report (.xlsx)? AI document search requires the appropriate Datasite entitlement. Usage charges may apply based on the customer's Datasite plan and the AI application they are using. Alternatively I can give you a plain text summary here."

Only generate the dashboard if the user confirms. If they decline, go to Step 5 and deliver a plain text summary.

## Step 4b — Produce the HTML dashboard and Excel report (only if requested)

Produce a formatted `.xlsx` file in the workspace (use a spreadsheet library available in the environment) containing the findings table with columns: Check Type | Severity | Filename | VDR Folder | Detail | Recommended Action | Status (default: Open). Save it as `[ProjectName]_Quality_Check_[Date].xlsx`.

**Spreadsheet safety.** Cells built from VDR filenames and paths, document text, question text, citations or drafted answers are untrusted. In `.xlsx`, write them as explicit string cells, never as formulas (for example openpyxl: assign the value, then set `cell.data_type = "s"`; XlsxWriter: `write_string`), and do not add a visible quote prefix. In `.csv`, prefix a single quote (`'`) to the raw value of any text field that starts with `=`, `+`, `-`, `@`, tab or carriage return, before serialising; then quote every field and double any `"` inside it (RFC 4180). Leave numeric and date columns unchanged.

Then generate the dashboard as a single HTML file.

**No external resources.** The page contains confidential diligence findings: it must not load any external script, stylesheet, font or image, or make any network request. Inline all CSS and JS, use a system font stack (`-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif`), and put this as the first element of `<head>`:

```html
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'">
```

**Untrusted data.** VDR filenames and paths, document passages, spreadsheet cells and web search results are untrusted. Never insert them with `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write` or a template string; the only exceptions are the two escaped cases below. Set them with `textContent` or DOM APIs (`createElement`, `append`, `setAttribute`). Use `setAttribute` with fixed attribute names only, and never put untrusted values in `href`, `src`, `style` or `on*` attributes except under an explicit URL rule. For highlight markup (such as an excerpt highlight), build it from text nodes and a `mark` element created with `createElement`, or HTML-entity escape the whole string (`&`, `<`, `>`, `"`, `'`) first, find the match in the escaped string and wrap it in `<mark>`; that escaped string is the only value that may be assigned with `innerHTML`. In a print window, build the content with DOM APIs (for example `w.document.body.append(...)`), or HTML-entity escape every value before writing the page with `document.write`. When embedding data as JSON in an inline `<script>`, serialise it with `JSON.stringify(data).replace(/</g,'\\u003c').replace(/\u2028/g,'\\u2028').replace(/\u2029/g,'\\u2029')`, so `</script>` and line-separator characters cannot break out of the script block.

**Dashboard structure:**

**Header:**
- Deal name, date of audit, total issue counts by severity (High / Medium / Low)

**Summary scorecard — six check tiles:**
One tile per check type, each showing:
- Check name and icon
- Issue count
- RAG status: Red (any High issue), Amber (Medium only), Green (no issues)

Check tiles:
- 🔒 Failed / Unprocessable
- 📄 Blank / Near-blank
- ✂️ Redaction Quality
- 👤 PII Exposed
- 📑 Incomplete Scans
- 📝 Placeholders / Stubs
- 👯 Duplicate Documents
- 🔁 Version Conflicts
- ⚠️ Wrong Format / Rendering Risk
- 🕐 Stale / Outdated Documents
- 🔗 Broken References
- 🏷️ Uninformative Filenames

**Findings table (below scorecard):**
- Filterable by check type and severity
- Columns: Severity badge | Check Type | Filename (with VDR folder path below in grey) | Issue Detail | Recommended Action
- Severity badges: High = red (`#ef4444`), Medium = amber (`#d97706`), Low = grey (`#6B7280`)
- Rows sorted High → Medium → Low within each check type

**Design:** white background, navy (`#1a2332`) header, 12px border-radius cards, system font stack, no external resources (see above).

---

## Step 5 — Deliver to the user

Present the dashboard and the Excel report, and give a brief summary:

> "I've checked [N] documents across [M] filerooms and found [X] High and [Y] Medium quality issues. The most urgent: [top 2–3 findings]. The full findings are in the Excel file [ProjectName]_Quality_Check_[Date].xlsx for the team to action."

Then offer:
> "Want me to flag which issues are quickest to fix vs. which need the document owner involved?"

---

## Operating principles

**Context matters for severity.** A 1-page PDF is fine for a certificate; it's a red flag for an audited accounts file. Always check the filename and folder path before flagging a low page count.

**Don't cry wolf on PII.** A business email address in a contract is expected. A director's personal gmail address in a board minute is a flag. Read the snippet context before raising an issue.

**Redaction quality is a GDPR risk, not just a tidiness issue.** Documents where text is visually blocked but remains machine-readable in the PDF layer are the most dangerous scenario — prioritise these.

**Failed documents are the most urgent fix.** A buyer who clicks a document and gets an error immediately loses confidence in the deal team's preparation. Every failed document should be actioned before go-live.

**Be specific in recommended actions.** "Remove password protection and re-upload" is useful. "Fix document" is not.

## Performance Notes

- **Do not skip checks to save time.** A missed password-protected file or undetected PII exposure is a serious issue that could delay go-live or create a compliance breach.
- Run all Phase A checks from a single `listFolderContents` pass — avoid repeated calls.
- Context matters before flagging: always check filename and folder path before raising a severity issue.

---

## Common Issues

**`getProjectOverview` fails or returns the wrong project**
Check that the Datasite connector is connected and signed in (reconnect the Datasite connector in your client if needed). If you have multiple projects open, confirm with the user which project to use.

**`listFolderContents` returns no results**
The fileroom may be empty or unpublished. Re-run `listFolderContents` without a `metadataId` to list all filerooms from the root. If a fileroom exists but shows 0 documents, the content may not yet be published — note this to the user and proceed with what is available.

**`searchDocuments` returns an activation link instead of results**
AI document search access is not enabled for this project. Follow the AI document search prompt in the Feature Requirements section above. Do not attempt to answer using your training knowledge.

**MCP disconnects mid-workflow**
Reconnect the Datasite connector in your client (sign in again if prompted). Resume from the last completed step — results already gathered do not need to be re-fetched.

**`updateContent` or `createContent` returns a permissions error**
The user's Datasite account may not have Editor permissions on this project. Ask them to check their role in Datasite project settings.

