# Document Quality Check — check definitions

Referenced from `../SKILL.md` (Step 2). Run every check below against the single inventory built in Step 2.

### Check 1 — Failed / unprocessable documents
*Catches: password-protected files, corrupted files, files that couldn't be indexed*

```
listFolderContents(projectId, query="*", filter=["status:EQ:FAILED", "type:EQ:DOCUMENT"])
listFolderContents(projectId, query="*", filter=["status:EQ:PROCESSING", "type:EQ:DOCUMENT"])
```

`FAILED` = Datasite could not process the file — most commonly because it is password-protected or corrupted. `PROCESSING` documents that have been in that state for more than a few minutes are likely stuck (possible corruption or unsupported format).

For each result note: filename, VDR folder path, file size, extension.

**Severity:** High — buyers cannot open these documents.

---

### Check 2 — Blank or near-blank documents
*Catches: accidentally uploaded blank pages, empty documents, placeholder files*

```
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "pageCount:LT:2", "fileSize:LT:50000"])
```

A document with fewer than 2 pages AND under 50KB is almost certainly blank or a single near-empty page. Cross-reference against the folder context — a 1-page certificate of incorporation is fine; a 1-page "FY2024 Audited Accounts" is not.

Also flag zero-byte files:
```
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "fileSize:LT:1000"])
```

For each result, check the filename and folder path to judge whether the low page count is expected. Flag only where it looks wrong for the document type.

**Severity:** High (if it's a material document), Medium (if it's a supporting file).

---

### Check 3 — Suspicious redaction quality (poorly blacklined documents)
*Catches: documents with redactions that may be incomplete or incorrectly applied*

```
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "redacted:EQ:true"])
```

This returns all documents Datasite has flagged as containing redactions. For each one, use `searchDocuments` to check whether sensitive content that should have been redacted is still readable — e.g. if a document is flagged as redacted but the underlying text was not properly removed (a common issue with image-based PDFs where black boxes are overlaid on text that remains in the file layer).

Search queries to run on redacted documents:
- `searchDocuments` with query "salary" or "compensation" — check for unredacted pay figures
- `searchDocuments` with query "date of birth" or "national insurance" — check for unredacted personal identifiers
- `searchDocuments` with query "account number" or "IBAN" — check for unredacted banking details

Flag any redacted document where searchable text appears beneath the redaction, or where the expected content is still visible in snippets.

Also flag documents where the filename suggests redaction was needed (e.g. "Employment Agreements", "Payroll", "Personal Data") but `redacted:EQ:false` — these may have been shared without any redaction applied.

**Severity:** High — unredacted personal or sensitive data in a buyer-facing data room is a GDPR/privacy breach.

---

### Check 4 — PII exposed without redaction
*Catches: personal data visible in documents that haven't been redacted at all*

Run the following `searchDocuments` queries across the full data room. Each targets a specific PII category. Read the snippets returned and flag any document where personal data is clearly visible.

**Personal identifiers:**
- `"date of birth"` or `"DOB"` or `"born on"` — personal birth dates
- `"passport number"` or `"passport no"` — passport identifiers
- `"national insurance"` or `"NI number"` or `"social security"` or `"SSN"` — government ID numbers
- `"home address"` or `"residential address"` — personal addresses (distinguish from business addresses)
- `"driving licence"` or `"driver's license number"` — licence identifiers

**Financial details:**
- `"sort code"` and `"account number"` — personal bank account details
- `"IBAN"` — international bank account numbers
- `"salary"` with a named individual — personal salary data linked to a person's name
- `"payslip"` or `"pay stub"` — payroll documents that typically contain personal financial data

**Contact data:**
- Search for personal email domain patterns: `"@gmail.com"` or `"@yahoo.com"` or `"@hotmail.com"` or `"@icloud.com"` — personal email addresses (business emails like @companyname.com are expected and fine)
- `"mobile"` or `"personal phone"` alongside a person's name — personal phone numbers

For each snippet returned, assess whether it appears in a context that warrants redaction (e.g. an employee's salary in a payroll schedule = High risk; a reference to "date of birth required for background check" in an HR policy = Low risk).

**Severity:** High for direct identifiers (passport, NI/SSN, bank account); Medium for contact data and salary where it's incidental.

---

### Check 5 — Suspiciously small or potentially incomplete scanned documents
*Catches: multi-page documents where pages may be missing*

For scanned documents (PDFs from physical paper), page count alone can reveal gaps. Use:
```
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:pdf"], sort=["pageCount,ASC"])
```

Cross-reference page count against what's expected based on document type and filename:
- A "Lease Agreement" with 2 pages is suspicious — commercial leases are typically 20–100 pages
- An "Employment Agreement" with 1 page is suspicious — these typically run 5–30 pages
- An "Audited Financial Statements" document with 3 pages is suspicious — audited accounts are typically 30–100+ pages
- A "Certificate of Incorporation" with 1–2 pages is fine

Flag documents where the page count appears materially below what the document type would normally require. Note the filename, VDR path, current page count, and the expected range.

**Severity:** Medium — missing pages may mean incomplete disclosure. High if it's a key legal or financial document.

---

### Check 6 — Placeholder or stub documents
*Catches: files named as placeholders, zero-content uploads, "TBC" files*

```
listFolderContents(projectId, query="placeholder", filter=["type:EQ:DOCUMENT"])
listFolderContents(projectId, query="TBC", filter=["type:EQ:DOCUMENT"])
listFolderContents(projectId, query="draft", filter=["type:EQ:DOCUMENT"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:placeholder"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:TBC"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:WIP"])
```

Also check for documents with generic names that suggest they haven't been properly named or are still in progress: "Document1", "Untitled", "Copy of", "v1", "DRAFT", "temp".

**Severity:** Medium — placeholder documents signal incomplete preparation; buyers will notice.

---

### Check 7 — Duplicate documents
*Catches: exact or near-duplicate files that inflate apparent completeness and expose version inconsistencies*

```
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT"], sort=["fileSize,ASC"])
```

Group results by file size. Where two or more documents share the same `fileSize`, compare their filenames. Exact file size match + near-identical filename = likely duplicate. Also flag same `pageCount` + same folder path with minor filename variation (e.g. `Agreement_v1.pdf` and `Agreement_final.pdf` in the same folder).

For suspected duplicates in high-risk areas (financial statements, contracts), run `searchDocuments` on both documents to compare leading paragraphs — if content is near-identical, flag as a confirmed duplicate.

Highest risk: duplicate financial statements or contracts where versions may differ in a key figure or clause.

**Severity:** High (if material documents like contracts or financials are duplicated with differing content), Medium (identical duplicates — one just needs removing).

---

### Check 8 — Version conflicts and superseded documents
*Catches: old or draft versions left in the room alongside current ones, which buyers may read and draw incorrect conclusions from*

```
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:v1"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:revised"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:updated"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:superseded"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:previous"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:archive"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:old"])
```

Also search for: `"v2"`, `"final"`, `"draft"` in filenames. Where multiple versions exist in the same folder, flag all but the most recently modified (`sort: availableDate,DESC`) as potentially superseded.

Cross-reference `availableDate` against document content date where visible — a file uploaded in 2026 but containing a 2023 date header warrants flagging.

**Severity:** High (if two versions of a contract or financial statement coexist with potentially different terms or figures), Medium (clear drafts or superseded copies that are obviously not current).

---

### Check 9 — Wrong file format or rendering risk
*Catches: files that buyers cannot open in-browser, macro-enabled files (security risk), and archive files that block search indexing*

```
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:msg"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:eml"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:xlsm"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:xlsb"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:zip"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:rar"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:dwg"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:dxf"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:pages"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:numbers"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "extension:EQ:key"])
```

Flag each by issue type:
- `.xlsm` / `.xlsb` → macro-enabled Excel — security risk for buyers, may be blocked by corporate IT; recommend saving as `.xlsx`
- `.zip` / `.rar` → archive files — content invisible to VDR search indexing, buyers cannot open in-browser; recommend unpacking and uploading individual files
- `.msg` / `.eml` → email files — rarely intentional, likely contain unintended PII or privileged content; recommend converting to PDF
- `.dwg` / `.dxf` → CAD files — buyers without AutoCAD cannot open; recommend PDF export
- `.pages` / `.numbers` / `.key` → Apple-native formats — Windows users (most buyers) cannot open; recommend PDF or Office format

**Severity:** High for `.msg`/`.eml` (PII/privilege risk) and `.zip` (invisible to search), Medium for rendering-incompatible formats.

---

### Check 10 — Stale or outdated documents
*Catches: documents that appear current but haven't been updated in over a year, particularly in areas where buyers expect current data*

```
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "availableDate:LT:[12_months_ago_epoch]"], sort=["availableDate,ASC"])
```

Calculate the epoch timestamp for 12 months ago from today's date and substitute it into the filter. From the results, focus on document types where staleness is a material risk:
- Management accounts — must be current; flagging anything older than 3 months
- Financial models and projections — flag if older than 6 months
- Employee lists and org charts — flag if older than 12 months
- Insurance schedules — flag if upload date is older than 12 months (policy may have expired)
- Regulatory licences and certificates — flag if older than 12 months (renewal may be overdue)
- Board minutes — flag if the most recent entry is older than 6 months

Don't flag inherently historical documents (e.g. FY2022 audited accounts — they're supposed to be from 2022).

**Severity:** High (management accounts, insurance, regulatory licences past renewal date), Medium (financial models, employee lists).

---

### Check 11 — Broken references and missing linked content
*Catches: documents referencing exhibits, appendices, or schedules that were never uploaded — buyers encounter dead ends*

Use `searchDocuments` with the following queries:

- `"see attached"` or `"refer to appendix"` or `"as per schedule"` — cross-reference whether the referenced exhibit exists in the same folder
- `"exhibit"` or `"annex"` or `"schedule"` — check whether named attachments are present
- `"[TBC]"` or `"[insert"` or `"[link]"` or `"[see tab"` — internal authoring placeholders never resolved before upload
- `"see accompanying"` or `"as set out in"` or `"detailed in the attached"` — general cross-reference language

For each match, check whether the referenced document is present in the same folder using `listFolderContents`. Flag where it is absent.

For Excel financial models specifically: if a CIM or management presentation references a "detailed financial model" and the only Excel file in the folder has `fileSize:LT:100000`, it is likely a stub or broken-link version — flag for review.

**Severity:** High (missing exhibit to a contract, missing appendix to audited accounts), Medium (unresolved placeholder text).

---

### Check 12 — Uninformative or unprofessional filenames
*Catches: filenames that signal poor preparation and make navigation impossible for buyers — a direct reputational risk*

```
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:Scan"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:Document"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:Copy of"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:FINAL_FINAL"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:USE THIS"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:DO NOT USE"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:Untitled"])
listFolderContents(projectId, query="*", filter=["type:EQ:DOCUMENT", "name:LIKE:New "])
```

Also flag:
- Files with sequential numbering in the name: match patterns like `001`, `002`, `(1)`, `(2)`, `(3)`
- Files with double extensions: `.pdf.pdf`, `.docx.pdf` — artefacts of bulk upload tools
- Any folder where more than 20% of filenames match these generic patterns — flag the entire folder for a renaming pass, not just individual files

**Severity:** Medium across the board — these don't block access but signal poor preparation to buyers. Flag the folder-level pattern as more severe than individual files.

---

