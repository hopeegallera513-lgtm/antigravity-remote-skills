# Google Sheets API

## Scopes

*   `https://www.googleapis.com/auth/spreadsheets.readonly` — View Sheets.
*   `https://www.googleapis.com/auth/spreadsheets` — Create, edit, delete
    Sheets.
*   `https://www.googleapis.com/auth/drive.file` — Per-file Drive access.
*   `https://www.googleapis.com/auth/drive.readonly` / `drive` — All Drive
    files.

## Pattern

Never hardcode `"Sheet1"`: fetch spreadsheet metadata first to discover tab
titles, or let the user pick a sheet.

```typescript
const data = await fetchWorkspaceApi<{ values?: string[][] }>(
  `https://sheets.googleapis.com/v4/spreadsheets/${encodeURIComponent(spreadsheetId)}/values/${encodeURIComponent(range)}`
);
```
