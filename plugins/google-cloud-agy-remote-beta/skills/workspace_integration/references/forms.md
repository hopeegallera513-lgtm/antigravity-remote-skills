# Google Forms API

## Scopes

*   `https://www.googleapis.com/auth/forms.body.readonly` — View Forms.
*   `https://www.googleapis.com/auth/forms.body` — Create, edit, delete Forms.
*   `https://www.googleapis.com/auth/forms.responses.readonly` — View Form
    responses.
*   `https://www.googleapis.com/auth/drive.file` — Per-file Drive access.
*   `https://www.googleapis.com/auth/drive.readonly` / `drive` — All Drive
    files.

## Pattern

Always URL-encode `formId` (`encodeURIComponent(formId.trim())`). Form structure
and form responses use disjoint scopes; request both scopes only when calling
both endpoints.

### Read form metadata and questions

Requires `https://www.googleapis.com/auth/forms.body.readonly` or
`https://www.googleapis.com/auth/forms.body`:

```typescript
const safeFormId = encodeURIComponent(formId.trim());
const form = await fetchWorkspaceApi<{
  formId?: string;
  info?: { title?: string };
  items?: unknown[];
}>(`https://forms.googleapis.com/v1/forms/${safeFormId}`);
```

### Read form responses

Requires `https://www.googleapis.com/auth/forms.responses.readonly`
(`forms.body` alone does not grant response read access):

```typescript
const safeFormId = encodeURIComponent(formId.trim());
const { responses = [] } = await fetchWorkspaceApi<{ responses?: unknown[] }>(
  `https://forms.googleapis.com/v1/forms/${safeFormId}/responses`
);
```
