# Google Docs API

## Scopes

*   `https://www.googleapis.com/auth/documents.readonly` — View Docs.
*   `https://www.googleapis.com/auth/documents` — Create, edit, delete Docs.
*   `https://www.googleapis.com/auth/drive.file` — Per-file Drive access.
*   `https://www.googleapis.com/auth/drive.readonly` / `drive` — All Drive
    files.

## Pattern

```typescript
const doc = await fetchWorkspaceApi<{ title?: string; body?: unknown }>(
  `https://docs.googleapis.com/v1/documents/${encodeURIComponent(documentId)}`
);
```
