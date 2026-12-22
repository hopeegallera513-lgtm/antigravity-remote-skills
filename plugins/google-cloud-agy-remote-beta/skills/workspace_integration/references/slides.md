# Google Slides API

## Scopes

*   `https://www.googleapis.com/auth/presentations.readonly` — View Slides.
*   `https://www.googleapis.com/auth/presentations` — Create, edit, delete
    Slides.
*   `https://www.googleapis.com/auth/drive.file` — Per-file Drive access.
*   `https://www.googleapis.com/auth/drive.readonly` / `drive` — All Drive
    files.
*   `https://www.googleapis.com/auth/spreadsheets.readonly` / `spreadsheets` —
    Linked Sheets charts/data.

## Pattern

```typescript
const presentation = await fetchWorkspaceApi<{ presentationId?: string; slides?: unknown[] }>(
  `https://slides.googleapis.com/v1/presentations/${encodeURIComponent(presentationId)}`
);

export async function createSlidePresentation(title: string, slides?: Array<{ layout?: string }>): Promise<{ presentationId: string }> {
  const presentation = await fetchWorkspaceApi<{ presentationId: string }>(
    'https://slides.googleapis.com/v1/presentations',
    { method: 'POST', body: JSON.stringify({ title }) }
  );
  // createSlide creates blank layout placeholders; text requires insertText targeting placeholder shape objectIds.
  if (slides?.length) {
    await fetchWorkspaceApi(
      `https://slides.googleapis.com/v1/presentations/${encodeURIComponent(presentation.presentationId)}:batchUpdate`,
      {
        method: 'POST',
        body: JSON.stringify({
          requests: slides.map((s) => ({
            createSlide: { slideLayoutReference: { predefinedLayout: s.layout ?? 'TITLE_AND_BODY' } },
          })),
        }),
      }
    );
  }
  return presentation;
}
```
