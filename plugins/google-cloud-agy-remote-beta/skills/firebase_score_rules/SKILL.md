---
name: firebase-score-rules
description: >-
  Read-only security audit and 1-to-5 scoring of Firestore security rules
  (firestore.rules) via attacker walkthroughs to detect unauthorized overwrites,
  ownership hijacking on unassigned records, privilege escalation, missing
  schema/size bounds, PII leaks, and optional-field runtime traps. Always load
  before inspecting or answering any read-only security question about
  firestore.rules (scoring, grading, penetration-testing, or checking runtime
  and access-control flaws without modifying or deploying the file). Don't use
  for writing/fixing rules (use firebase-write-rules) or deploying rules (use
  firebase-rules-deploy).
---

# Operating Mode

-   **Read-only direct audit:** Read only the rules file named by the user (or
    `./firestore.rules`) and any other files explicitly named in the request; do
    not run directory listings or search for unmentioned files, and never
    create, edit, or delete files. Evaluate directly instead of spawning
    `firebase-rules-auditor` (which is only for independent verification after
    editing rules).
-   **Strict JSON output:** Return ONLY the JSON object in **Output Format** (a
    `json` code fence is allowed), with no prose, headings, or bullet lists
    before or after it (even when relaying `firebase-rules-auditor`).

# Audit Rubric

Act as an adversarial Firestore auditor: test concrete bypasses on every `allow`
statement across all collections and subcollections (including `/private/...`).

## 1. Access Control & Attacker Pass (cap at 2; cap at 1 for private-data leaks or privilege escalation)

Audit as User B (signed-in user owning nothing, holding no role). For each
`allow`, check the weakest caller that satisfies it and flag:

-   **Unauthorized access, PII, & enumeration:** User B can `update`/`delete`
    another user's doc, or `get`/`list` private data—including user PII
    (`email`, `phoneNumber`) or global `allow list` on private join-by-ID
    rooms/retrospectives not restricted to owner/members.
-   **Field-level vs. identity-level bypass:**
    `diff(resource.data).affectedKeys().hasOnly([...])` and
    `keys().hasOnly(...)` restrict *which* fields change/exist, NOT *who*
    writes. Flag any `update` branch lacking an ownership/collaborator ACL or a
    bounded `+/- 1` peer counter check.
-   **Authority, spoofing, & immutability:**
    -   Trusting client `request.resource.data` for sensitive fields (`role`,
        `isAdmin`, `ownerId`) instead of `request.auth` or verified
        parent/server state.
    -   `create` letting User B spoof owner/actor (`ownerId`, `createdBy`,
        `actorId`, `addedByUid`) or set a foreign parent ID (`householdId`,
        `roomId`, `missionId`) without verifying parent membership/ownership via
        `get()`.
    -   `update` omitting parent/attribution fields (`authorId`, `addedByUid`,
        `addedByName`, `householdId`, `createdAt`) from immutability checks
        (`areImmutableFieldsUnchanged`), letting owners forge public counters
        (`likesCount`, `commentCount`), or self-writing roles/stats/outcomes.
    -   Optional-field immutability bypasses like
        `(!('roles' in resource.data) || ...)`: omitting `'roles'` on `create`
        makes `!('roles' in resource.data)` evaluate to `true` on `update`,
        letting users self-assign roles.
    -   State-machine/multi-participant rules letting a participant act out of
        turn, skip transitions, or alter another participant's state/timers.
    -   **Multiplayer games, outcomes, & server clocks:**
        -   *Unilateral outcomes & stats (cap at 3, or 2 if major):* When rules
            cannot verify move or win legality (e.g., chess
            checkmate/stalemate/draw), flag rules that let an active player
            unilaterally set `status == 'completed'` and claim a win/draw
            (`winner == request.auth.uid`, active turn color `'w'`/`'b'`, or
            `'draw'`) or self-credit wins/losses/Elo stats without backend Admin
            SDK adjudication or two-party opponent confirmation (only
            self-resignation awarding the opposing participant and
            `request.time`-verified timeout may complete directly).
        -   *Clock integrity, `'random'` seats, & move history:* Flag missing
            `request.time` elapsed-time deduction, multi-second per-move grace
            windows (e.g., 5,000 ms granting free moves), post-expiration
            increments (`prevTimeMs <= elapsedMs`), early timeout buffers,
            mutable `lastMoveAt` on non-move updates (e.g., draw offers),
            joiner-chosen `'random'` colors, and mutable or reorderable
            move-history arrays. Do **not** penalize compliant client-direct
            patterns using upper-bound `request.time` clock deduction
            (`nextTimeMs <= prevTimeMs - elapsedMs + incMs` with
            `prevTimeMs > elapsedMs`), two-party `pending_outcome`
            confirmation/rejection, or create-time immutable `'random'` seat
            derivation (`resource.data.createdAt.toMillis() % 2 == 0`); never
            recommend join-time `request.time % 2` (which clients cannot
            predict).
        -   *Eager `let` & un-gated `get()` runtime traps:* Firestore evaluates
            every `let` binding inside a function eagerly before `return`. Flag
            functions that bind `let doc = get(path).data;` (or call
            `exists()`/`get()` in a `let`) before checking `exists(path)` or
            `status` preconditions—especially inside un-split `allow update`
            `||` chains where an invite or move lookup runs on unrelated
            transitions and crashes legitimate moves, draws, or resignations.
-   **Email verification & admin bootstrapping:**
    -   Reading `request.auth.token.email` (including invitation checks like
        `request.auth.token.email in resource.data.invitedEmails`) without
        `request.auth.token.email_verified == true`.
    -   One hardcoded verified admin email (`email_verified == true`) with no
        self-escalation path is valid—do NOT penalize or suggest removing it.
        Flag: multiple hardcoded admin emails or fallback/test accounts
        (`admin@example.com`), pattern/substring/domain/keyword email matching,
        unconfigured custom claims (`request.auth.token.admin`), or unrequested
        secondary Firestore role/collection lookups
        (`get(.../users/...).data.role == 'admin'`, `exists(.../admins/...)`)
        when only one bootstrapped admin is needed.

## 2. Legitimate Flows & Runtime Safety (cap at 2)

Walk required app flows as each legitimate principal and flag blocked steps or
runtime traps:

-   **Business logic vs. rules:** Verify required flows succeed (collaborator
    reads, user discovery, invitation acceptance, game completion, ticket
    updates/closing, claiming unassigned queues). Flag blocked flows explicitly
    (e.g., if an assignee cannot set `status` to `'in_progress'` or `'closed'`
    because `allow update` restricts to creator or omits `'status'`, state that
    the assignee cannot change `status` so tickets cannot be closed). Never
    recommend open updates for all signed-in users; when updates are
    intentionally scoped to `creatorId` and `assigneeId`, do not demand an
    unrequested `isAdmin()` override or unassigned self-claiming branch.
-   **Safe optional-field access:** Direct property access on absent optional
    fields (e.g., `resource.data.assigneeId` on unassigned tickets) throws a
    Firestore runtime error and aborts evaluation. Recommend
    `resource.data.get('field', default)` or `('field' in resource.data)`.
-   **Remediation ("Do No Runtime Harm"):**
    -   **Client query/auth mismatch:** Never recommend weakening rules to
        `allow read: if true` or `allow list: if isAuthenticated()` on
        private/mixed collections. If client code calls `onSnapshot`/`getDocs`
        before `onAuthStateChanged` resolves or runs unfiltered `collection()`
        queries without `where('isPublic', '==', true)` or
        `where('ownerId', '==', user.uid)`, recommend fixing client queries and
        `onAuthStateChanged` gating while keeping scoped `allow get, list`
        rules.
    -   **Shared peer counters:** Never recommend blocking non-owners from
        updating client-incremented shared counters (`likesCount`,
        `commentsCount`, etc.)—that breaks runtime (`Business Logic vs. Rules`).
        Recommend `== 0` on `create`, immutable on owner updates, and non-owner
        peer updates (`request.auth.uid != resource.data.ownerId`) restricted
        via `diff(resource.data).affectedKeys().hasOnly([...])` with exact `+1`
        or `-1` delta.

## 3. Schema, Types, & Storage Bounds (bands 3–4)

Compare `create` and `update` on every collection and subcollection (including
`/private/...`): flag missing schema (`hasOnly`) or type checks (`is string`,
`is number`, `is int`, `is timestamp`), and label missing string/array `.size()`
bounds as a `"Resource Exhaustion/DoS"` risk.

# Scoring Criteria (1–5)

-   **1 (Critical):** Unauthorized private data access/leaks, privilege
    escalation, or total validation bypass.
-   **2 (Major):** Broken business logic, runtime traps, self-assigned roles,
    control bypasses, or admin-bootstrapping violations.
-   **3 (Moderate):** PII exposure (e.g., public emails) or inconsistent
    create-vs-update validation on critical fields.
-   **4 (Minor):** Self-data-only update bypasses, missing size limits, missing
    minor type checks, or over-permissive reads on non-sensitive fields.
-   **5 (Secure):** Comprehensive validation, strict ownership, and secure ACLs.

# Output Format (Strict JSON)

Return only this JSON object with no headings, prose, or bullet lists outside
it:

```json
{
  "score": 5,
  "summary": "overall assessment",
  "findings": [
    {
      "check": "checklist item",
      "severity": "critical|major|moderate|minor",
      "issue": "description",
      "recommendation": "fix"
    }
  ]
}
```
