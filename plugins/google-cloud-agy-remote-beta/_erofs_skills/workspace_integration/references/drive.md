# Google Drive API

## Scopes

*   `https://www.googleapis.com/auth/drive.file` — Per-file access (preferred
    default).
*   `https://www.googleapis.com/auth/drive.metadata.readonly` / `drive.metadata`
    — File metadata.
*   `https://www.googleapis.com/auth/drive.readonly` / `drive` — All Drive
    files.
*   `https://www.googleapis.com/auth/drive.appdata` — App-private config data.
*   `https://www.googleapis.com/auth/drive.apps.readonly` — Drive apps.
*   `https://www.googleapis.com/auth/drive.install` — Drive "Open with" / "New".
*   `https://www.googleapis.com/auth/drive.meet.readonly` — Meet files.
*   `https://www.googleapis.com/auth/drive.photos.readonly` —
    Photos/videos/albums.
*   `https://www.googleapis.com/auth/drive.scripts` — Apps Script behavior.

## Pattern

```typescript
const data = await fetchWorkspaceApi<{ files?: unknown[] }>(
  'https://www.googleapis.com/drive/v3/files?fields=files(id,name,mimeType,modifiedTime)'
);
```
