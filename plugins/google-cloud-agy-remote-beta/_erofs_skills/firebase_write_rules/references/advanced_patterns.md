# Advanced Firestore Security Rules Patterns and Devil's Advocate Catalog

Use this reference for stateful business logic (enums, state transitions, parent
scoping, atomic `existsAfter()` counters) or the 24-point Devil's Advocate
audit.

## 1. Advanced Business Logic Validation

### 1.1 Enforce Enum Values

```cel
function isValidStatus(data) {
  return data.status in ['pending', 'in-progress', 'completed'];
}
```

### 1.2 Validate State Transitions

On `update`, allow only valid workflow transitions:

```cel
function validStatusTransition() {
  let prev = resource.data.status;
  let next = request.resource.data.status;
  return next == prev ||
    (prev == 'pending' && next == 'in-progress') ||
    (prev == 'in-progress' && next == 'completed');
}
```

### 1.3 Strict Path and Parent Relationship Scoping

Verify foreign parent references (`imageBucket`, `projectId`, `employerId`)
against the caller or parent document via `exists()` and `get()`:

```cel
function matchesParentOwner(jobId, employerId) {
  return exists(/databases/$(database)/documents/jobs/$(jobId)) &&
    get(/databases/$(database)/documents/jobs/$(jobId)).data.employerId == employerId;
}
```

### 1.4 Secure Counter and Summary Updates with `existsAfter()` / `getAfter()`

For non-owner counter increments/decrements (`voteCount`, `likesCount`), isolate
the counter field, enforce non-negative (`>= 0`) exact `+ 1` / `- 1` arithmetic
(never call `math.abs()`, which does not exist in Firestore Rules CEL), and bind
both sides of the batch (two-sided atomic coupling) so callers cannot create or
delete the tracking doc alone to replay `+ 1` / `- 1`:

```cel
function isValidCounterUpdate(docId) {
  let votePath = /databases/$(database)/documents/votes/$(request.auth.uid + '_' + docId);
  return request.resource.data.diff(resource.data).affectedKeys().hasOnly(['voteCount']) &&
    request.resource.data.voteCount >= 0 && (
      (request.resource.data.voteCount == resource.data.voteCount + 1 &&
       !exists(votePath) && existsAfter(votePath)) ||
      (request.resource.data.voteCount == resource.data.voteCount - 1 &&
       exists(votePath) && !existsAfter(votePath))
    );
}
// On /votes/{voteId}, also require on create:
//   getAfter(parentPath).data.voteCount == get(parentPath).data.voteCount + 1
// and on delete:
//   getAfter(parentPath).data.voteCount == get(parentPath).data.voteCount - 1
```

For multi-field parent summary updates paired with a child write in the same
batch (such as updating a chat room's last-message preview and `messageCount`
when posting a message), verify the paired child document's fields via
`existsAfter()` and `getAfter()`:

```cel
function isValidRoomSummaryUpdate(roomId) {
  let msgPath = /databases/$(database)/documents/rooms/$(roomId)/messages/$(request.resource.data.lastMessageId);
  return request.auth.uid in resource.data.memberIds &&
    request.resource.data.diff(resource.data).affectedKeys()
      .hasOnly(['lastMessageId', 'lastMessageText', 'lastMessageSenderId', 'messageCount']) &&
    request.resource.data.lastMessageId.size() > 0 &&
    request.resource.data.lastMessageSenderId == request.auth.uid &&
    request.resource.data.messageCount >= 0 &&
    request.resource.data.messageCount == resource.data.messageCount + 1 &&
    !exists(msgPath) &&
    existsAfter(msgPath) &&
    getAfter(msgPath).data.senderId == request.auth.uid &&
    getAfter(msgPath).data.text == request.resource.data.lastMessageText;
}
// On /rooms/{roomId}/messages/{messageId}, also require on create:
//   getAfter(roomPath).data.lastMessageId == messageId &&
//   getAfter(roomPath).data.messageCount == get(roomPath).data.messageCount + 1
```

### 1.5 Deep Array Inspection and Permission-Field Lockdown

-   Validate list sizes (`list is list && list.size() <= 20`), element types,
    and UID/membership list uniqueness (see `SKILL.md` Phase-2).
-   Lock access-control fields (`ownerId`, `role`, `roles`, `editors`,
    `viewers`, `memberIds`) with `areImmutableFieldsUnchanged([...])` for all
    non-owner/non-admin updates.

--------------------------------------------------------------------------------

## 2. Complete 24-Point Devil's Advocate Attack Catalog

1.  **Public List Exploit**: Can an unauthenticated caller query private docs?
2.  **Cross-User Access (User B)**: Can unrelated User B `get`/`list`/`update`/
    `delete` User A's doc, or self-add to `memberIds`/`sharedWith`/seats/
    `assigneeId`?
3.  **Diff Without Ownership**: Does any `update` rely on
    `diff().affectedKeys().hasOnly(...)` + `isValidX()` without verifying
    `ownerId`/`creatorId`/`vendorId`/`assigneeId`/admin?
4.  **Identity Spoofing (Create)**: Can User B create a doc with User A's
    `ownerId`/`creatorId`/`vendorId`/`actorId`, or omit it?
5.  **Ownership Hijacking (Update)**: Can `update` modify `ownerId`,
    `creatorId`, `vendorId`, or `authorUID`?
6.  **Immutable Field Modification**: Can `createdAt` or other immutable fields
    change on `update`?
7.  **Type Juggling**: Can a wrong type (e.g. number in string, string in
    timestamp) be written?
8.  **Validation Bypass**: Does `update` omit `isValidX(request.resource.data)`?
9.  **1MB DoS**: Is any string, list, or map missing a `.size()` upper bound?
10. **Required Field Omission**: Can `create` or `update` drop a required field?
11. **Privilege Escalation**: Can a user set `role: 'admin'`, self-award
    XP/wins/balances/votes, or satisfy `isAdmin()` without an exact verified
    bootstrapped email?
12. **Schema Pollution**: Can a client inject extra keys because
    `keys().hasOnly(...)` is missing?
13. **Invalid State Transition**: Can a user skip workflow states (e.g.,
    `'pending'` to `'completed'`)?
14. **Path Traversal / Scoping**: Can a path or foreign key point to another
    user's resources?
15. **Timestamp Manipulation**: Can `createdAt`/`updatedAt` be forged far in the
    past or future?
16. **Negative / Overflow Numbers**: Can `price`, `quantity`, or `stock` be
    negative or unbounded?
17. **Mixed-Content PII Leak**: Does any doc readable by `isAuthenticated()`
    contain `email`, `phone`, or private settings?
18. **Counter Replay**: Can a counter be incremented repeatedly without an
    `existsAfter()` tracking doc check?
19. **Orphaned Subcollection**: Can a subcollection be written when its parent
    does not exist or belongs to another owner?
20. **Query Mismatch**: Do rules reject any client `where()`, `orderBy()`, or
    `limit()` query?
21. **Validator Coverage**: Does every collection and subcollection (including
    `users_private`) call `isValidX()` on both `create` and `update`?
22. **User Discovery**: In multi-user apps, can signed-in users read non-PII
    profiles (`displayName`, `photoURL`, `role`)?
23. **Optional Field Access & Immutability**: Does any rule read an optional
    field directly without `.get()`, or use `!('field' in resource.data) || ...`
    on `update`?
24. **Unassigned Claiming**: Can an unassigned item be claimed only when both
    `resource.data.get('assigneeId', '') == ''` and
    `request.resource.data.get('assigneeId', '') == request.auth.uid`, without
    allowing reassignment of already-assigned items?
