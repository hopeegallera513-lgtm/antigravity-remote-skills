# Google Calendar API

## Scopes

*   `https://www.googleapis.com/auth/calendar.events.readonly` — View events.
*   `https://www.googleapis.com/auth/calendar.events` — Manage events.
*   `https://www.googleapis.com/auth/calendar.freebusy` — View own availability.
*   `https://www.googleapis.com/auth/calendar.events.freebusy` — View accessible
    calendar availability.
*   `https://www.googleapis.com/auth/calendar.events.owned` / `.owned.readonly`
    — Owned calendar events.
*   `https://www.googleapis.com/auth/calendar.events.public.readonly` — Public
    events.
*   `https://www.googleapis.com/auth/calendar.readonly` / `calendar` — Read /
    full calendar access.
*   `https://www.googleapis.com/auth/calendar.calendars` / `.calendars.readonly`
    — Calendar properties.
*   `https://www.googleapis.com/auth/calendar.calendarlist` /
    `.calendarlist.readonly` — Subscribed list.
*   `https://www.googleapis.com/auth/calendar.acls` / `.acls.readonly` — Sharing
    ACLs.
*   `https://www.googleapis.com/auth/calendar.app.created` — Secondary calendars
    created by app.
*   `https://www.googleapis.com/auth/calendar.settings.readonly` — Calendar
    settings.

## Pattern

```typescript
const data = await fetchWorkspaceApi<{ items?: unknown[] }>(
  `https://www.googleapis.com/calendar/v3/calendars/primary/events?singleEvents=true&orderBy=startTime&timeMin=${encodeURIComponent(new Date().toISOString())}`
);
```
