# Gmail API

## Scopes

*   `https://www.googleapis.com/auth/gmail.readonly` — Read messages/settings.
*   `https://www.googleapis.com/auth/gmail.send` — Send only.
*   `https://www.googleapis.com/auth/gmail.compose` — Drafts and send.
*   `https://www.googleapis.com/auth/gmail.modify` — Read, send, modify
    labels/trash.
*   `https://www.googleapis.com/auth/gmail.metadata` — Labels/headers only.
*   `https://www.googleapis.com/auth/gmail.labels` — Manage labels.
*   `https://www.googleapis.com/auth/gmail.insert` — Insert emails.
*   `https://www.googleapis.com/auth/gmail.settings.basic` / `.settings.sharing`
    — Filters/settings / sharing settings.
*   `https://mail.google.com/` — Full mailbox access (incl. permanent delete).
*   Add-ons (`https://www.googleapis.com/auth/gmail.addons.current.*`):
    `action.compose`, `message.action`, `message.metadata`, `message.readonly`.

## Pattern

```typescript
const data = await fetchWorkspaceApi<{ messages?: Array<{ id: string }> }>(
  'https://gmail.googleapis.com/gmail/v1/users/me/messages?maxResults=20'
);
```
