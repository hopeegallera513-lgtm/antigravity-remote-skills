---
name: analyze-vault
description: Query, analyze, and manage the user's GC AI Contract Intelligence vaults—filter and sort extracted contract fields, ask cross-contract questions across a vault, upload contracts into a vault, define custom extraction columns, or correct extracted cell values. Use when the question is about the user's own contracts in a vault, such as their contract portfolio, renewal or expiration dates, or obligations across their agreements, or about managing a GC AI vault. Not for questions about laws, regulations, or other legal research that does not depend on the user's contracts; use the ask skill for those.
---

# Analyze and manage a GC AI Contract Intelligence vault

Work with a Contract Intelligence vault—both its structured extraction table and the underlying contract text—on the user's behalf.

## Steps

1. **Locate the vault and read its schema first.**
   - Call `get_vaults` (with `q` if the user named a vault) to get the `vault_id`. If the user wants a new vault, call `create_vault` first.
   - If the user did not name a vault and more than one could fit, ask which one instead of querying several.
   - Call `get_vault_columns({ vault_id })` once per vault before querying rows, filtering, or editing cells, and reuse the result for the rest of the conversation. Use the returned `field_key`, `field_type`, `kind`, and `editable` fields—never guess column keys. Keys differ between vaults (one vault's expiration column may be custom, another's may not exist).

2. **Choose the right query path: file-level metadata vs. effective legal state.**
   A vault table (`get_vault_documents`) is **file-scoped**—one row per document, extracted independently—so it does not merge amendments, renewals, estoppels, or termination notices into a single current agreement.
   - **File-level metadata lookups** (counts, expiring in a date window, `autoRenewal = true`, counterparty lookups, missing values, sorting): call `get_vault_documents({ vault_id, filters, sort, limit })`. Combine `filters` with AND using exact `field_key`s and valid operators (`contains`, `equals`, `in`, `date_range`, `is_before`, `is_after`, `number_range`, `boolean`, `list_length`, `equals_only`, `party_contains`, `not_contains`, `not_equals`, `is_empty`, `is_not_empty`).
   - **Every row is heavy.** Each row returns every column with metadata (several KB per document), and there is no way to select fewer columns. Always filter in the query rather than fetching rows and filtering them yourself, and never page through a whole vault.
   - **Counting:** the response includes `total_count`, the number of documents matching the filters. For "how many" questions, make one call with the filters and `limit: 1` and report `total_count`. Do not page to count.
   - **Listing:** fetch only as many rows as the answer needs (`limit` up to 100, sorted so the most relevant come first). Use `cursor` only if the user asks for more than one page.
   - **Relative dates** ("soon", "upcoming", "this quarter"): turn them into a concrete `date_range` from today's date. For "soon" with no other cue, use the next 90 days. State the window you used in the answer instead of asking first.
   - **Effective legal state, cross-document synthesis, and clause nuance**: call `ask_gcai({ vault_id, message })` instead of aggregating raw rows whenever the answer depends on:
     - Layered or superseding documents (amendments, renewals, SOWs, estoppels, or termination notices overriding a base agreement).
     - Portfolio rollups across files that may overlap or mix units/cadences (e.g., annualized run rates, total spend, or deduplicated counterparty exposure).
     - Clause nuance, carve-outs, or conditional/time-dependent triggers not fully captured by a column (e.g., uncapped liability carve-outs, M&A change-of-control exceptions, auto-renewal or option-term timing).
     - Contract text not captured in columns at all.
     Do not use `ask_gcai` for simple file-level lookups the columns can answer directly; it searches the whole vault and is much slower. Poll `ask_gcai_status` until terminal status (`succeeded`, `failed`, or `canceled`).

3. **Manage vault documents, columns, and cells when requested.**
   - **Add contracts:** Upload with `upload_file` (or `start_file_upload` + `finish_file_upload` for sandbox files) passing `vault_id`. Confirm upload readiness with `get_files({ id })`, not `get_vaults.document_count`.
   - **Add or edit columns:** Call `create_vault_column` (providing `instructions` for `ai` columns and `field_meta` for `enum`/`multi_enum`) or `update_vault_column` (only on `custom` columns where `editable: true`).
   - **Correct or revert a cell:** Call `update_vault_document_cell` with `vault_id`, `document_id`, `field_key`, and either `value` (in the column's format; empty string clears) or `revert: true` to restore the AI-extracted value.
   - **Rename, describe, change visibility, or archive/restore a vault:** Call `update_vault` (owner only).

4. **Present clear, structured findings.**
   - Format structured values cleanly (`date` is `YYYY-MM-DD`, `currency` is `{"amount","currency"}`, `multi_enum` is a JSON array, `null` means no value found).
   - Call out any caveats that affect what the user sees next (such as scan lag or manual backfill).

## Notes

- **No auto-backfill on new columns:** `create_vault_column` starts empty for documents already in the vault and only extracts automatically for documents added afterward. Tell the user to trigger a backfill in the GC AI app if they want existing documents populated—do not wait for values to appear.
- **Scan lag after upload:** A newly uploaded contract appears in `get_vault_documents` a few minutes after upload once its initial scan writes values. A missing row right after `upload_file` is expected, not a failed upload.
- **Built-in vs. custom columns:** Only `custom` columns can be modified with `update_vault_column`; `built_in` and `system` columns are managed by GC AI.
- **Complete async work in one turn:** When using `ask_gcai` with a `vault_id`, poll `ask_gcai_status` yourself until finished.
