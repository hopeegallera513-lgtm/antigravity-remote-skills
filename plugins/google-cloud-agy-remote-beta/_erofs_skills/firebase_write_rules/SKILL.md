---
name: firebase-write-rules
description: >-
  Generates and hardens Firestore security rules (firestore.rules) with an
  assumed data model, principal access matrix, schema and size validators,
  multi-user identity checks, and independent sub-agent security scoring. Use
  when creating, updating, or fixing Firestore security rules for a Firebase
  project. Don't use for deploying rules (use firebase-rules-deploy) or
  standalone rules scoring (use firebase-score-rules).
---

## 1. Generate Firestore Rules

Generate least-privilege Firestore security rules (`./firestore.rules`) and
present them as a prototype requiring review before production launch.

After generating the rules, communicate to the user with this message: "I've set
up prototype Security Rules to keep the data in Firestore safe. They are
designed to be secure for <explain reasons here>. However, you should review and
verify them before broadly sharing your app. If you'd like, I can help you
harden these rules."

### Workflow

Follow this 5-phase workflow in order.

-   **Progressive Disclosure**: Do not preload `references/` for standard
    single-owner, multi-user RBAC (tickets, catalogs, tasks), or no-app-code
    rules—this file is self-contained. Only when needed (skip otherwise):
    -   [`references/code_examples.md`](references/code_examples.md): extended
        helpers (`validStringLength`, `isValidList`, `isValidMap`, `isPositive`)
        or full worked templates.
    -   [`references/advanced_patterns.md`](references/advanced_patterns.md):
        stateful business logic (enums, state transitions, parent scoping,
        two-sided atomic `existsAfter()` / `getAfter()` counters & room
        summaries) or the 24-point Devil's Advocate catalog.
    -   [`references/turn_based_games.md`](references/turn_based_games.md):
        timed multiplayer turn-based games, server clocks, or two-party outcome
        confirmation.

#### Phase-1: Codebase Analysis and Access Matrix

1.  **Scan cwd only** (never traverse parent directories above cwd) for
    collection/subcollection paths, CRUD ops, queries (`where()`, `orderBy()`,
    `limit()`), data models (`string`, `number`, `bool`, `timestamp`, `list`,
    `map`, required/optional, immutability, size/value bounds), and auth/roles.
2.  **Build an access matrix**: For each collection, specify `get`, `list`,
    `create`, `update`, and `delete` principals (owner, participant, member,
    assignee, role such as admin/manager, any signed-in user, or server only),
    proof field/parent (`ownerId`, `vendorId`, `creatorId`, `assigneeId`,
    `memberIds`, `projects/{projectId}`), and mutable `update` fields per
    principal.
3.  **No app code in workspace** (e.g. fixing an insecure `firestore.rules`
    alone): Do **not** write deny-all. Scope access to each user's private tree
    covering both root profile and subcollections (never
    `match /users/{userId}/{document=**}` alone—trailing wildcards skip
    `/users/{userId}`):

    ```cel
    match /users/{userId} {
      allow read, delete: if isOwner(userId);
      allow create: if isOwner(userId) && request.resource.data.uid == userId && isValidUser(request.resource.data);
      allow update: if isOwner(userId) && isValidUser(request.resource.data) && uidNotModified();
      match /{document=**} {
        allow read, delete: if isOwner(userId);
        allow create, update: if isOwner(userId) && request.resource.data.keys().size() <= 50;
      }
    }
    ```

    Document an assumed user profile model in the header, validate
    `/users/{userId}` with `isValidUser` (types + length bounds like
    `email.size() <= 254`, `displayName.size() <= 100`), deny all other paths,
    and tell the user which paths are now closed so they can describe their data
    model.
4.  **Header and core skeleton**: Start `./firestore.rules` with
    `rules_version = '2';` once at line 1 (**never repeat it**),
    `Assumed Data Model` and `Access Matrix` comments, and
    `service cloud.firestore`:

```cel
rules_version = '2';

// Assumed Data Model: Collection [name] (ID: [pattern]) -> fields: [field]: [type] (required/optional, immutable, size <= N)
// Access Matrix: Collection [name] -> get/list: [principal]; create: [principal] ([ownerField] == request.auth.uid); update: [principal -> mutable fields]; delete: [principal]

service cloud.firestore {
  match /databases/{database}/documents {
    function isAuthenticated() { return request.auth != null; }
    function isOwner(userId) { return isAuthenticated() && request.auth.uid == userId; }
    function uidNotModified() {
      return (!('uid' in resource.data) && (!('uid' in request.resource.data) || request.resource.data.uid == request.auth.uid))
        || ('uid' in resource.data && 'uid' in request.resource.data && request.resource.data.uid == resource.data.uid);
    }
    function hasRequiredFields(fields) { return request.resource.data.keys().hasAll(fields); }
    function hasOnlyAllowedFields(fields) { return request.resource.data.keys().hasOnly(fields); }
    function areImmutableFieldsUnchanged(fields) {
      return !request.resource.data.diff(resource.data).affectedKeys().hasAny(fields);
    }
    function isValidEmail(email) {
      return email is string && email.size() <= 320 && email.matches("^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+[.][a-zA-Z]{2,}$");
    }
    function isValidUrl(url) {
      return url is string && url.size() <= 2048 && (url.matches("^https://.*") || url.matches("^http://.*"));
    }
    // Per-collection isValidX(data) validators and match blocks go here.
  }
}
```

#### Phase-2: Security Rules Generation

-   **Default deny, query alignment, and verified emails**:
    -   Deny by default; never write `allow read: if true;` or unauthenticated
        access (or `/test/{testId}` health-check rules) unless explicitly
        requested. Gate pre-sign-in `onSnapshot`/`getDocs` in `app.js` inside
        `onAuthStateChanged(auth, (user) => { if (user) { ... } })` instead of
        weakening rules to `if true`.
    -   **Rules are not filters**: Never write
        `allow list: if isAuthenticated();` on collections with private docs
        (Critical `1/5` failure). Enforce the exact predicate in both `get` and
        `list` (e.g., `allow get, list: if isAuthenticated() &&
        (resource.data.isPublic == true || resource.data.ownerId ==
        request.auth.uid);`) and align client `.where()` clauses
        (`where('isPublic', '==', true)` or
        `where('ownerId', '==', currentUser.uid)`).
    -   **Email matching**: Always pair `request.auth.token.email` checks
        (`sharedWithEmails`, `invitedEmails`, `customerEmail`, admin bootstrap)
        with `request.auth.token.email_verified == true`.
-   **Mandatory `isValidX(data)` Validators**:
    -   Define `isValidX(data)` for **every** collection and subcollection
        (including `users_private`) and call it in **both** `create` and
        `update`. Never write ownership-only updates
        (`allow update: if isOwner(userId);`) or unvalidated wildcards
        (`match /private/{document=**}`).
    -   Enforce strict schema (`data.keys().hasAll([...])`,
        `data.keys().hasOnly([...])`), field types (`is string`, `is number`,
        `is bool`, `is timestamp`, `is list`, `is map`), realistic `.size()`
        bounds on **every** string/list/map (1MB DoS: e.g.,
        `title.size() <= 200`, `description.size() <= 5000`,
        `tags.size() <= 20`), and `list.toSet().size() == list.size()` on
        UID/membership lists (`memberIds`, `likedBy`).
-   **User Data Separation (No Mixed PII & Discovery)**:
    -   Never expose PII (`email`, `phone`, address, private settings) to
        non-owners. For user discovery (tickets, invites), keep `users/{userId}`
        PII-free (`uid`, `displayName`, `photoURL`, `role`) with
        `allow get, list: if isAuthenticated();`, and store PII in
        `users_private/{userId}` (`isOwner(userId)` + `isValidUserPrivate`, or
        split `users` and `users_public`).
-   **Multi-User Authorization (Signed In Is Not Authorized)**:

    -   **Principal checks & Create-vs-Update consistency**: Verify *who* acts
        on `update`/`delete` (owner, creator, vendor, assignee, participant, or
        admin). On `create`, bind a non-optional owner/creator/vendor field to
        `request.auth.uid` (on `/users/{userId}`: `request.resource.data.uid ==
        userId && request.resource.data.uid == request.auth.uid`), and constrain
        every field locked by `areImmutableFieldsUnchanged` on `update` (`role`,
        `projectIds`, `likesCount`, `cheersCount`, `commentsCount`,
        `reviewCount`, `avgRating`, `memberIds`) to its safe initial state
        (e.g., `request.resource.data.get('cheersCount', 0) == 0`,
        `request.resource.data.get('projectIds', []).size() == 0`, or
        `request.resource.data.memberIds == [request.auth.uid]`).
    -   **Check "who" before "which" (No Diff-Only Updates)**:
        `diff(resource.data).affectedKeys().hasOnly([...])` restricts *which*
        fields change, never *who*. Always pair with its authorized principal:

        ```cel
        allow update: if isAuthenticated() && isValidProduct(request.resource.data)
          && areImmutableFieldsUnchanged(['vendorId', 'createdAt'])
          && (isAdmin() || resource.data.vendorId == request.auth.uid);
        ```

    -   **Safe Peer Counters, Summaries & UID-Set Toggles**:

        -   **Never allow uncoupled standalone `+/- 1` peer counters** (e.g.,
            `affectedKeys().hasOnly(['likesCount'])` with only `+ 1` / `- 1`):
            users can loop `updateDoc` to forge counts. With a backend/SSR/Cloud
            Functions layer (`firebase-admin`), handle shared counters/rollups
            server-side and lock those fields in `firestore.rules`. For
            client-only apps, use one of:
            -   Live query counts (`snapshot.size` / aggregations) with no
                mutable counter.
            -   The `.toSet()` UID-set toggle + exact `+/- 1` (`>= 0`) delta
                below.
            -   Two-sided atomic `!exists(...) && existsAfter(...)` /
                `exists(...) && !existsAfter(...)` + `getAfter(...)` coupled to
                a per-user tracking or child doc (read
                [`references/advanced_patterns.md`](references/advanced_patterns.md)
                §1.4 for counter and chat-room summary CEL templates).
            -   Always enforce `>= 0` (never `math.abs()`, not in CEL), `== 0`
                on `create`, and lock `ownerId` + counter/summary/membership
                fields on owner updates
                (`areImmutableFieldsUnchanged(['ownerId', 'createdAt',
                'likesCount', 'commentsCount', 'likedBy', 'memberIds'])`).
            -   For chat room summaries (`lastMessageId`, `lastMessageText`,
                `lastMessageSenderId`, `messageCount`), also require member ACL,
                `lastMessageSenderId == request.auth.uid`, and paired child
                `create` `getAfter(roomPath)`.
        -   **Non-owner peer UID array (`memberIds`, `attendeeIds`, `likedBy`)
            and optional counter (`likesCount`, `cheersCount`, `commentsCount`,
            `reviewCount`, `voteCount`)**: require
            `request.auth.uid != resource.data.ownerId` (or reader/member ACL on
            private docs; never unverified self-add on invite-only docs),
            `diff(resource.data).affectedKeys().hasOnly(...)`, uniqueness,
            `.toSet()` set equality (never `hasAll()` alone), and exact
            `.size()` delta:

            ```cel
            // Join / Like (+1):
            !(request.auth.uid in resource.data.likedBy)
              && request.resource.data.likedBy.size() == resource.data.likedBy.size() + 1
              && request.resource.data.likedBy.size() == request.resource.data.likedBy.toSet().size()
              && request.resource.data.likedBy.toSet() == resource.data.likedBy.toSet().union([request.auth.uid].toSet())
              && request.resource.data.likesCount == resource.data.likesCount + 1
            // Leave / Unlike (-1):
            (request.auth.uid in resource.data.likedBy)
              && request.resource.data.likedBy.size() == resource.data.likedBy.size() - 1
              && request.resource.data.likedBy.size() == request.resource.data.likedBy.toSet().size()
              && request.resource.data.likedBy.toSet() == resource.data.likedBy.toSet().difference([request.auth.uid].toSet())
              && request.resource.data.likesCount >= 0
              && request.resource.data.likesCount == resource.data.likesCount - 1
            ```

    -   **Safe Optional Field Access & Immutability**:

        -   Reading a missing key (`resource.data.assigneeId`) throws and
            denies: use `resource.data.get('field', defaultValue)` on single-doc
            `get`/`update`/`delete`, never as the primary filter in `allow list`
            backing `where('field', '==', ...)` (split `allow get` from
            `allow list`, require the field on every doc, or check
            `resource.data.field == request.auth.uid`).
        -   Always use `areImmutableFieldsUnchanged([...])`—never
            `!('field' in resource.data)` or
            `request.resource.data.field == resource.data.field` (allows
            injecting omitted `roles: ['admin']`). Lock attribution/FK fields
            (`authorId`, `addedByUid`, `addedByName`, `email`, `householdId`,
            `missionId`); never require `data.uid == request.auth.uid` inside
            `isValidX` when admins update others' docs (enforce on `create` +
            `areImmutableFieldsUnchanged(['uid'])`).

    -   **Tickets & Tasks (Creator, Assignee, Optional Self-Claim)**:

        -   Restrict `update`/`delete` strictly to requested principals—never
            add unrequested `isAdmin()` or self-claim branches.
        -   **Creator** (`createdBy`/`creatorId == request.auth.uid`) or (when
            admins exist) **admin** (`isAdmin()`): update, reassign
            `assigneeId`, or delete.
        -   **Current assignee**
            (`resource.data.get('assigneeId', '') == request.auth.uid`):
            `request.resource.data.diff(resource.data).affectedKeys().hasOnly(['assigneeId',
            'status', 'updatedAt'])`.
        -   **Unassigned self-claim (only if requested)**: require
            `resource.data.get('assigneeId', '') == ''` and
            `request.resource.data.get('assigneeId', '') == request.auth.uid`
            with `hasOnly(['assigneeId', 'status', 'updatedAt'])`.

    -   **Parent Containers, Invitations & Authoritative State**:

        -   **Foreign parent IDs** (`missionId`, `householdId`, `roomId`,
            `boardId`, `employerId`): verify via `exists()` + `get()` on
            `create` that parent exists, caller is owner/member, and copied
            `employerId`/`ownerId` matches `get(...).data.ownerId`; lock FK on
            `update`.
        -   **Email invitations & join-by-ID**: Pair
            `request.auth.token.email in resource.data.get('invitedEmails', [])`
            with `request.auth.token.email_verified == true`. For join-by-ID
            rooms/retros with `invitedEmails`, split
            `allow get: if isAuthenticated();` from `allow list: if
            isAuthenticated() && (resource.data.ownerId == request.auth.uid ||
            request.auth.uid in resource.data.get('memberIds', []) ||
            (request.auth.token.email_verified == true &&
            request.auth.token.email in resource.data.get('invitedEmails',
            [])));`. Allow invited/joining users to append only their own UID
            via duplicate-free `.toSet()` + `+ 1` size delta:

            ```cel
            !(request.auth.uid in resource.data.get('memberIds', []))
              && request.resource.data.memberIds.size() == resource.data.get('memberIds', []).size() + 1
              && request.resource.data.memberIds.size() == request.resource.data.memberIds.toSet().size()
              && request.resource.data.memberIds.toSet() == resource.data.get('memberIds', []).toSet().union([request.auth.uid].toSet())
            ```

        -   **State machines & authoritative values**: Lock filled seats
            (`resource.data.get('player2Id', '') == '' &&
            request.resource.data.get('player2Id', '') == request.auth.uid`),
            restrict transitions to active turn holder, require turn/state
            advancement, and keep opposing timers, XP, wins, ratings, balances,
            stock, and votes immutable (see
            [`references/advanced_patterns.md`](references/advanced_patterns.md);
            for timed multiplayer games & non-trivial endings like checkmate or
            draw, load
            [`references/turn_based_games.md`](references/turn_based_games.md)
            for backend Admin SDK adjudication or hardened client clock/outcome
            rules).
-   **RBAC & Single Bootstrapped Admin**:

    -   Prevent `role`/`roles` (`'admin'`, `'vendor'`, `'seller'`, `'manager'`)
        escalation: regular `create` may set only the lowest unprivileged role
        (`'user'`/`'customer'`); `update` requires
        `areImmutableFieldsUnchanged(['role', 'roles'])` unless `isAdmin()`.
        Verify role-restricted actions via
        `get(/databases/$(database)/documents/users/$(request.auth.uid)).data.get('role',
        '') == 'vendor' || isAdmin()`.
    -   **Bootstrap strictly ONE exact admin email** (only if the app requires
        an admin) from `gcloud config get account --quiet` with
        `email_verified == true`:

        ```cel
        function isAdmin() {
          return isAuthenticated() && request.auth.token.email == 'owner@example.com' && request.auth.token.email_verified == true;
        }
        ```

        Do **not** add a secondary DB lookup
        (`get(.../users/...).data.role == 'admin'` or `exists(.../admins/...)`)
        unless multi-admin role granting is explicitly requested (caps score at
        2). **Never** hardcode multiple emails (`||`/`in`), fallback accounts
        (`admin@example.com`), unconfigured claims (`request.auth.token.admin`),
        or regex/domain/substring (`admin`, `test`, `demo`).
-   **Timestamps & Regex Escaping**: Prefer `timestamp` over date strings. In
    `matches()`, use `\\d` and character classes (`[.]`, trailing `-`) instead
    of `\.` or `\-` (fail compilation).

#### Phase-3: Devil's Advocate Attack

Audit every `allow` against these 7 vectors (full 24-point catalog in
[`references/advanced_patterns.md`](references/advanced_patterns.md)) and fix
any flaw:

1.  **Cross-user & diff-only**: Missing `ownerId`/`creatorId`/`vendorId`/
    `assigneeId` checks on `get`/`list`/`update`/`delete`?
2.  **Privilege escalation**: `role: 'admin'` on `create`, injected `roles` on
    `update`, or weak `isAdmin()` (unverified/multi/fallback/claims/regex)?
3.  **Identity spoofing**: Forged/omitted owner on `create` or mutable
    owner/`createdAt` on `update`?
4.  **Optional fields & tickets**: Missing `.get()` or non-owner reassigning an
    assigned ticket?
5.  **PII vs. discovery**: Non-owners reading `email`/`phone`, or blocked
    discovery of non-PII profiles (`displayName`, `photoURL`, `role`)?
6.  **1MB DoS & schema**: Any `create`/`update` missing `isValidX()` with
    `keys().hasOnly(...)` and `.size()` bounds on every string/list/map?
7.  **Query mismatch**: Any app `where()`, `orderBy()`, or `limit()` blocked?

#### Phase-4: Syntactic Validation

Verify before writing complete `./firestore.rules` (no placeholders or `TODO`s):

1.  `rules_version = '2';` appears **once at line 1**.
2.  Every `(` and `{` balances before `;` (prefer `return expr1 && expr2;`
    without outer `(` wrapping multi-line returns).
3.  All helpers, regex escapes, and `match /databases/{database}/documents`
    scopes compile cleanly.
4.  **Avoid ternary operator (`? :`)**: Write conditional checks with boolean
    `&&` and `||` branches rather than `? :` to keep AST depth low (avoiding
    compiler complexity limits), stay compatible with strict rules compilers,
    and prevent security-audit false positives.

#### Phase-5: Independent Score Before Deploying

Score `./firestore.rules` on disk with `firebase-score-rules` via the read-only
`firebase-rules-auditor` sub-agent (**never** read `firebase-score-rules` in the
main agent or self-audit when the sub-agent is available). Pass it:

1.  The user's request and whether app code exists in cwd (state explicitly if
    none exists so the auditor skips repo searches),
2.  The exact path to `./firestore.rules`, and
3.  The rubric path
    [`../firebase_score_rules/SKILL.md`](../firebase_score_rules/SKILL.md).

Continue only independent work—never deploy or edit `firestore.rules` or
Firestore app code mid-audit—then end your turn and wait without polling or
killing the auditor. Never treat the pre-deploy hook's silence as a score (see
`firebase-rules-deploy`). Report the auditor's numeric score and any
critical/major findings. If score < 4 (or after any subsequent edit), fix
`./firestore.rules`, re-run Phase-3, and spawn a **fresh**
`firebase-rules-auditor` instance (never message the previous one) until score
`>= 4` before releasing via `gcloud alpha firebase security-rules release`
(never `firebase deploy`).
