# Google Tasks API

## Scopes

*   `https://www.googleapis.com/auth/tasks.readonly` — View tasks.
*   `https://www.googleapis.com/auth/tasks` — Create, edit, delete tasks.

## Pattern

```typescript
const data = await fetchWorkspaceApi<{ items?: unknown[] }>(
  'https://tasks.googleapis.com/tasks/v1/lists/@default/tasks'
);
```
