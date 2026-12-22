# Web (JS / TS / React) Firebase Integration Reference

## 1. SDK Initialization

With `firebase-applet-config.json` (SDK config + `firestoreDatabaseId`) in the
project root:

```typescript
import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';
import { getFirestore } from 'firebase/firestore';
import firebaseConfig from './firebase-applet-config.json';

const app = initializeApp(firebaseConfig);
export const db = getFirestore(app, firebaseConfig.firestoreDatabaseId);
export const auth = getAuth(app);
```

-   **Connectivity check:** if using `getDocFromServer`, run it inside
    `onAuthStateChanged` on an authenticated path (e.g.
    `doc(db, 'users', user.uid)`) and log configuration hints only if the error
    includes `'the client is offline'`. Never add an unauthenticated
    `match /test/{testId} { allow get: if true; }` rule.

## 2. Structured Error Handling

On `Missing or insufficient permissions`, catch and throw JSON-serialized
`FirestoreErrorInfo`:

```typescript
import { auth } from './firebase';

export enum OperationType {
  CREATE = 'create', UPDATE = 'update', DELETE = 'delete',
  LIST = 'list', GET = 'get', WRITE = 'write',
}

export interface FirestoreErrorInfo {
  error: string;
  operationType: OperationType;
  path: string | null;
  authInfo: {
    userId?: string | null;
    email?: string | null;
    emailVerified?: boolean | null;
    isAnonymous?: boolean | null;
    tenantId?: string | null;
    providerInfo?: { providerId?: string | null; email?: string | null }[];
  };
}

export function handleFirestoreError(
  error: unknown,
  operationType: OperationType,
  path: string | null
): never {
  const u = auth.currentUser;
  const errInfo: FirestoreErrorInfo = {
    error: error instanceof Error ? error.message : String(error),
    operationType,
    path,
    authInfo: {
      userId: u?.uid,
      email: u?.email,
      emailVerified: u?.emailVerified,
      isAnonymous: u?.isAnonymous,
      tenantId: u?.tenantId,
      providerInfo: u?.providerData?.map((p) => ({ providerId: p.providerId, email: p.email })) || [],
    },
  };
  console.error('Firestore Error: ', JSON.stringify(errInfo));
  throw new Error(JSON.stringify(errInfo));
}
```

-   **Reads/Writes (`getDocs`, `setDoc`, `updateDoc`):** wrap in `try/catch` and
    call `handleFirestoreError(err, OperationType.GET /* or WRITE */, path)`.
-   **Realtime listeners (`onSnapshot`):** gate inside `onAuthStateChanged`,
    unsubscribe on sign-out, and always pass an error callback:

```typescript
let unsub: Unsubscribe | null = null;
onAuthStateChanged(auth, (user) => {
  unsub?.();
  unsub = null;
  if (!user) return;
  unsub = onSnapshot(
    collection(db, 'users'),
    (snap) => { /* handle */ },
    (err) => handleFirestoreError(err, OperationType.LIST, 'users')
  );
});
```

## 3. ESLint for Security Rules

Install
`npm install --save-dev eslint @firebase/eslint-plugin-security-rules@0.0.2` (if
adding to `package.json` directly, pin `"eslint": "^9.0.0"` and
`"@firebase/eslint-plugin-security-rules": "0.0.2"`), enable
`firebaseRulesPlugin.configs['flat/recommended']` in `eslint.config.js`
(ignoring `dist/**/*`, `node_modules/**/*`), and run
`npx eslint firestore.rules`.

## 4. Security Rules Unit Tests (`firestore.rules.test.ts`)

Use `@firebase/rules-unit-testing`: call `initializeTestEnvironment` with
`firestore.rules` (`host: '127.0.0.1'`, `port: 8080`), `clearFirestore()` in
`beforeEach`, and `cleanup()` in `afterAll`. Assert unauthenticated reads and
privilege escalation fail with `assertFails`, and authorized owner operations
succeed with `assertSucceeds`.

## 5. React Integration & Lifecycle

-   **`FirebaseProvider` & Scoped Listeners:** initialize Auth/Firestore once at
    the root, track auth via `onAuthStateChanged`, and attach `onSnapshot` only
    after `auth.currentUser` resolves.
-   **Authentication (`signInWithPopup` Only, `localhost` Guard & Embedded
    Webview Fallback):**

    -   Use `signInWithPopup(auth, new GoogleAuthProvider())` only. Never use
        `signInWithRedirect` (fails with `missing initial state` under
        cross-origin/partitioned storage) or raw GIS
        (`google.accounts.oauth2.initTokenClient`).
    -   Firebase Auth pre-authorizes `localhost`, not `127.0.0.1`
        (`--redirect-uris` rejects numeric IPv4). Normalize `127.0.0.1` to
        `localhost` before `signInWithPopup` (or on load) and return early:

        ```typescript
        const standaloneUrl = new URL(window.location.href);
        if (standaloneUrl.hostname === '127.0.0.1') {
          standaloneUrl.hostname = 'localhost';
          window.location.replace(standaloneUrl.toString());
          return;
        }
        ```

    -   In embedded IDE previews (`window.self !== window.top`) or on
        `auth/popup-blocked`, `auth/popup-closed-by-user`,
        `auth/cancelled-popup-request`, or `auth/unauthorized-domain`, render a
        visible **"Open in Browser to Sign In"** link (`<a
        href={standaloneUrl.toString()} target="_blank" rel="noopener
        noreferrer">Open in Browser to Sign In</a>`).
-   **Deferred Sign-In on Save:** gate save/create on `auth.currentUser` — call
    `await signInWithPopup(auth, new GoogleAuthProvider())` first, then write to
    Firestore with `auth.currentUser.uid` (no `localStorage` or guest IDs).
-   **Validation Synchronicity:** match client validation (`maxLength`,
    `pattern`, allowed keys) to `firebase-blueprint.json` and `firestore.rules`.
