# Web (JS / TS / React) Firebase SQL Reference

## 1. Install & Configure

```bash
npm install --save-exact firebase@eap-sql && npm install -D typescript
```

Must use `firebase@eap-sql` (pulls in `@firebase/sql@eap-sql` and exposes
`firebase/sql`; `latest` lacks SQL SDK). Fetch Web App config via
`gcloud alpha firebase apps sdk-config "${APP_ID}" --project="${PROJECT_ID}"`
(never `get-sdk-config`/`get-config`), save to `firebase-applet-config.json`
(use a placeholder if scaffolding before provisioning), and init `firebase.ts`:

```typescript
import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';
import { getSql } from 'firebase/sql';
import firebaseConfig from './firebase-applet-config.json';

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const client = getSql({
  location: "<must-match-project-location>", // via canonical-location
  serviceId: "todo-list", // Required: matches `services create <service-id>`
});
```

## 2. SDK Usage & Type-Checking

Fluent builder: `client.from(table)` with `.select()`, `.insert()`, `.update()`,
`.upsert()`, `.delete()`, and filters (`.eq('id', 42)`). Preview SDK docs are
unpublished—use `node_modules/@firebase/sql/dist/src/api/*.d.ts` as the API
source of truth. Enable `"resolveJsonModule": true` and modern
`"moduleResolution"` (`"bundler"`, `"node16"`, or `"nodenext"`) in
`tsconfig.json`, and verify with `npx tsc --noEmit`.

```typescript
import { client } from './firebase';

const { data: rows } = await client.from('todos').select('id, name').eq('id', 42);
const { data: created } = await client
  .from('todos')
  .insert({ title: 'Buy groceries', is_completed: false })
  .select(); // Optional: omit when not returning inserted row
```

## 3. React & Auth Lifecycle

-   Initialize Auth and SQL client once at root (`FirebaseProvider`); track auth
    state with `onAuthStateChanged`.
-   Run authenticated SQL queries only after auth resolves and
    `auth.currentUser` is present.
-   Prefer `signInWithPopup(auth, provider)` in browsers (avoids redirect
    allowlist issues); enable Google Sign-In via `firebase-integration`.
