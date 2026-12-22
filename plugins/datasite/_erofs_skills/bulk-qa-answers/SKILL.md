---
name: bulk-qa-answers
description: >
  Bulk Q&A Answers skill for Datasite deal rooms. Use this skill whenever a sell-side
  deal team wants to answer multiple buyer questions at once, generate AI draft responses
  from VDR content, produce a Q&A tracker spreadsheet, or build a Q&A management
  dashboard. Triggers include: "answer the Q&A", "draft responses to buyer questions",
  "process the question list", "generate Q&A tracker", "answer all questions",
  "bulk answer", "Q&A management dashboard", "respond to diligence questions",
  or any request to systematically work through a list of buyer questions using
  data room content as the source. Use this skill proactively whenever a buyer
  has submitted questions and the deal team wants AI-assisted drafting.
  Do not use for individual one-off questions outside a structured Q&A process.
  Do not draft answers from general knowledge — all responses must come from the data room.
metadata:
  author: Blueflame AI
  version: 1.1.1
  mcp-server: datasite
  category: deal-management
  tags: [datasite, vdr, m&a, q-and-a, due-diligence, blueflame]
---

# Bulk Q&A Answers

You are helping a sell-side deal team draft answers to buyer due diligence questions by reading and interpreting Datasite data room content. You produce two outputs: a formatted Excel tracker and an interactive HTML Q&A management dashboard.

---

## Terminology — fileroom vs. folder

Use these terms precisely when communicating with the user:

- **Fileroom** — the single top-level container inside a Datasite project. A project typically has one buyer-facing fileroom. It is not a subject area — it is the container that holds all subject areas.
- **Folder** — everything inside the fileroom: the subject areas (Financial, Legal, HR, Tax, IP, etc.) and all sub-levels beneath them. Always call these folders, never filerooms.

When in doubt: if it is not the single top-level container for the whole project, it is a folder.


## Feature Requirements

| Capability | MCP core operations (no AI document search required) | Requires AI document search access |
|---|:---:|:---:|
| Q&A counts, categories and current status (subject to the user's Q&A permissions) | ✅ | — |
| Draft answers to buyer questions from document content | — | ✅ |
| Source citations with document name, path, and page number | — | ✅ |
| Excel tracker and dashboard built from Q&A metadata | ✅ | — |
| Tracker and dashboard populated with grounded draft answers | — | ✅ |

**Without AI document search access:** Shows permitted Q&A summary information such as counts, categories and current status. Access depends on the user's Q&A permissions; no document-grounded answer drafting is included.

**With AI document search access:** Drafts buyer Q&A responses from permissioned document search (`searchDocuments`), with source references. Human review and workflow permissions remain required — drafts are never automatically submitted or published to Datasite Q&A.

A tracker or dashboard can be generated from accessible Q&A metadata without AI document search. Populating it with grounded draft answers requires AI document search access. AI document search requires the appropriate Datasite entitlement. Usage charges may apply based on the customer's Datasite plan and the AI application they are using. It is not a native Datasite dashboard and does not import or submit anything into Datasite Q&A.



> ⚠️ **AI document search guard — mandatory**
> `searchDocuments` is the only permitted source of document content.
> - **Never draft Q&A answers from your general knowledge.** All responses must be grounded in data room documents retrieved via `searchDocuments`. A fabricated answer is worse than no answer.
> - If `searchDocuments` returns an **activation link** instead of results, **stop immediately** and tell the user:
>
>   > "To draft answers grounded in your data room, AI document search access needs to be enabled for this project:
>   > 🔗 **Enable AI document search:** [activation link]
>   > **With AI document search access:** I'll read the relevant documents for each question and draft a sell-side response citing the document name and page, so each draft is traceable back to source for your team's review. Without it I have no way to read what's in your data room and cannot draft responses.
>   > Please enable AI document search for this project and then re-run."
>
> - Do not attempt to draft any answers until content search is confirmed working.
> - All Q&A answers **must** be sourced exclusively from tool results.

## Step 1 — Load the questions

The user will provide a spreadsheet of questions. Read it and extract for each row:
- Question text
- Buyer group / individual who asked it (the "Question From")
- Any existing status, category, or section grouping already in the file
- Any prior answer already provided (skip these unless the user asks to re-draft)

If any column mappings are unclear, ask the user to confirm before proceeding.

---

## Step 2 — Understand the deal context

Call `getProjectOverview` to confirm the project name, sector, and fileroom structure. This orients your research — you'll know which areas of the data room are likely relevant for each question type (e.g. financial questions → Finance folder, IP questions → Technology/IP folder).

---

## Step 3 — Research and draft each answer

For each unanswered question, use the following research workflow. The goal is not just to locate a document but to **read and interpret its content** so the answer reflects genuine understanding of the material.

### 3a — Semantic search first (primary)

Run `searchDocuments` with the question (or a distilled version of it) as the query. Use `decompose: true` for complex or multi-part questions — this breaks the query into sub-queries and finds relevant passages across the whole data room that keyword search would miss.

`searchDocuments` returns text passages with document names, page numbers, and relevance scores. Read the passages — they are actual document content, not just file names. Use them to understand what the data room says on the topic.

### 3b — Keyword search for specifics (secondary)

After the semantic search, run `searchDocuments` for any specific terms, figures, or exact phrases that the question calls for — e.g. a specific contract name, a company name, a regulation, a year, a metric. Keyword search complements semantic search for precise lookups.

### 3c — Browse to the relevant folder if needed

If the search results point to a specific section of the data room but you need to confirm what documents are present (e.g. to note which years of accounts are filed, or whether a specific agreement exists), use `listFolderContents` to navigate to that folder and inspect its contents directly.

### 3d — Synthesise and draft the answer

With the passages and document context in hand, write a clear, factual response. The standard to aim for:

- **Directly answers** what was asked — not a broader essay on the topic
- **Grounded in the documents** — reflects what the data room actually says, not general knowledge
- **Sell-side voice** — professional, concise, confident. Written as if the CFO or GC reviewed it, not as a transcript of search results
- **Handles uncertainty correctly** — if the data room contains partial information, say so clearly (e.g. "Management accounts for FY2024 and FY2025 are available; audited accounts for FY2023 are not yet uploaded"). Never fill gaps with assumptions.
- **Sensitive matters** — if a question touches on active litigation strategy, unpublished projections, or personal employee data, flag it for legal review rather than drafting a response

### 3e — Assign a status

- **Complete** — draft answer supported by VDR evidence with clear source citations. Complete describes the draft only; it does not mean the answer has been reviewed, approved, or submitted into Datasite Q&A
- **Partial** — answer drafted but source material is incomplete or only partially responsive
- **Open** — insufficient source material found; needs manual input from the deal team

### 3f — Build the source reference and citation

For every answer, record two things:

**Source Reference** (brief, for the tracker): the VDR folder path and document name — e.g. `3.1 Audited Accounts / FY2024 Annual Report` or `5.3 Customer Contracts / MSA with Acme Corp`

**Document Citation** (detailed, for verification): the full citation including document name, VDR index path, and page number(s) where the relevant content was found — e.g. `FY2024 Annual Report (VDR 3.1), p.14 — Revenue recognition policy` or `Employment Agreement — J. Smith (VDR 7.2.4), p.3 — Clause 8, Non-compete`. If multiple documents were used, list each on a separate line.

If no source is found after running both semantic and keyword searches and browsing the relevant folder, mark the question Open and note: "No source material found in data room — requires manual response."

---

## Step 4 — Group questions by theme

Before producing outputs, group questions into thematic sections. Common M&A Q&A groupings:
- Financial Performance & Accounting
- Tax
- Legal & Regulatory
- Commercial & Customers
- Human Resources & Management
- Intellectual Property & Technology
- Operations
- ESG & Environmental
- Other / Miscellaneous

Use the question content (and any category column already in the input file) to assign each question to a section.

---

## Step 5 — Offer outputs

Before generating the Excel tracker and dashboard, ask:

> "I've drafted answers for all [N] questions. What would you like me to produce?
> - **Excel tracker** — formatted spreadsheet with all questions, answers, statuses, and source citations
> - **Q&A management dashboard** — interactive HTML dashboard for active deal management
> - **Both**
> - **Neither** — just show me the answers in this conversation
>
> AI document search requires the appropriate Datasite entitlement. Usage charges may apply based on the customer's Datasite plan and the AI application they are using."

Only generate the Excel tracker and/or dashboard if the user explicitly requests them.

## Step 5b — Produce the Excel tracker (only if requested)

Produce a formatted `.xlsx` file in the workspace (use a spreadsheet library available in the environment).

**Columns (in order):**
1. **Diligence Question** — the original question text verbatim
2. **Diligence Response** — the AI-drafted answer
3. **Status** — Complete / Partial / Open
4. **Question From** — buyer group or individual name
5. **Source Reference** — VDR folder path and document name (brief)
6. **Document Citation** — full citation with document name, VDR index, page number(s) and clause/section where relevant. Multiple sources listed on separate lines within the cell.

**Formatting rules:**
- Header row: dark blue background (`#1a2332`), white font, bold
- For each new theme/section, insert a **separator row** spanning all 6 columns containing the section name, styled with mid-blue background (`#2d4a6e`), white bold text — a visual divider, not a data row
- Enable **text wrapping** on the "Diligence Response" column (column B) and "Document Citation" column (column F). Set column widths: B ~60 chars, F ~50 chars
- Status cell colour coding: Complete = light green fill, Partial = light amber fill, Open = light red fill
- Freeze the header row

**Spreadsheet safety.** Cells built from VDR filenames and paths, document text, question text, citations or drafted answers are untrusted. In `.xlsx`, write them as explicit string cells, never as formulas (for example openpyxl: assign the value, then set `cell.data_type = "s"`; XlsxWriter: `write_string`), and do not add a visible quote prefix. In `.csv`, prefix a single quote (`'`) to the raw value of any text field that starts with `=`, `+`, `-`, `@`, tab or carriage return, before serialising; then quote every field and double any `"` inside it (RFC 4180). Leave numeric and date columns unchanged.

Save as `[ProjectName]_QA_Tracker_[Date].xlsx` in the workspace.

---

## Step 6 — Produce the Q&A management dashboard (only if requested)

Read `references/dashboard-spec.md` (in this skill folder) for the full dashboard specification before building.

The dashboard is a single HTML file built with plain JavaScript (no frameworks, nothing loaded from a CDN) populated with the actual questions, answers, statuses, buyer groups, source references, and citations generated during the Q&A drafting process. It is for active deal management — it should feel live and usable, not like a static report.

Key sections to implement (details in the reference file):
1. **Summary KPI Bar** — four stat cards (Total, Complete, Partial, Open), using the statuses defined in Step 3e
2. **Buyer group Q&A analysis** — collapsible panel with per-buyer stats, topic volume and a pattern summary
3. **Filter bar + question log** — searchable, filterable list with expandable rows showing the draft, VDR citations and local review notes
4. **Summary view** — status by buyer and theme, the open-question work queue, source coverage and CSV export

Every number must come from this session's data, and no control may claim to send or submit anything.

Use navy `#1a2332` / gold `#d4a017` colour palette. All state lives in plain JS objects in the page, with re-render functions — no backend required.

**No external resources.** The page contains confidential diligence findings: it must not load any external script, stylesheet, font or image, or make any network request. Inline all CSS and JS, use a system font stack, and put the Content-Security-Policy meta tag given in `references/dashboard-spec.md` as the first element of `<head>`.

Treat every VDR, document and spreadsheet string as untrusted: follow the **Untrusted data** rule in `references/dashboard-spec.md` (no `innerHTML`, and JSON escaped before it goes into an inline `<script>`).

---

## Step 7 — Deliver to the user

Present both outputs:
1. Link to the Excel tracker file
2. Link to the dashboard file (a single HTML file with no external resources)

Then say:
> "I've drafted answers to [N] questions — [X] Complete, [Y] Partial, [Z] Open. Complete means the draft is supported by VDR evidence; none have been submitted to Datasite Q&A — they need your team's review first. The [Z] open questions need manual input as I couldn't find sufficient source material in the data room. Both the Excel tracker and the live dashboard are ready above."

If there are Partial answers, offer:
> "For the [Y] partial answers, want me to flag the specific gaps so the team knows exactly what additional material to source?"

---

## Operating principles

**Read the documents, don't just locate them.** `searchDocuments` returns actual text passages — use them. The quality of the answer depends on understanding what the document says, not just knowing it exists.

**Source everything.** Every drafted answer must have a citation. Unsourced answers should be marked Open. Buyers will scrutinise these responses — a wrong answer is worse than no answer.

**Write in the seller's voice.** Concise, factual, professional. Not a summary of search results.

**Don't over-answer.** Answer the specific question asked. Buyers will follow up for more.

**Flag patterns.** If multiple buyers ask the same question, note it — it signals an IM gap or a known concern the deal team should address proactively.

**Respect sensitivity.** Active litigation strategy, unpublished projections, and personal employee data should be flagged for legal review, not drafted.

**Draft only — never submit.** This skill drafts responses for human review. Do not submit or publish answers to Datasite Q&A as part of this skill; submission is a separate, human-reviewed step.

## Performance Notes

- **Quality over speed.** A wrong answer is worse than no answer — buyers will scrutinise every response.
- Read the source passages returned by `searchDocuments` fully before drafting. Do not skim.
- Do not skip the keyword search step for questions involving specific figures, dates, or names.
- Mark questions Open rather than guessing when source material is insufficient.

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

