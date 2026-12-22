# Multiplayer Turn-Based Games, Clocks, and Two-Party Outcomes

Use this reference for timed multiplayer turn-based games (e.g., chess,
checkers, board games) where Firestore rules cannot run a game engine to verify
move legality or win conditions.

## 1. Recommended Default: Backend Adjudication (Admin SDK)

For Cloud Run or Functions apps with timed or rules-heavy multiplayer games,
**adjudicate moves, clocks, seat assignment, game endings, and player records on
a trusted backend via the Firebase Admin SDK** rather than writing game state
directly from clients:

-   Clients send move, draw, resignation, and join intents to authenticated API
    endpoints; the backend validates legality, deducts server clocks cleanly
    (without latency-margin retries), assigns random seats fairly (preventing
    both creator grinding and joiner choice), resolves endings without manual
    confirmation UX, and updates user win/loss/rating records atomically.
-   Firestore rules stay minimal: allow participant/public `read` on
    `games/{gameId}` and `games/{gameId}/moves/{moveIndex}`, and set
    `allow write: if false;` on authoritative game state, move history, and
    server-managed user stats.

## 2. Client-Direct Fallback (No Backend Game Server)

Only when the app intentionally writes directly from clients to Firestore,
enforce the full lifecycle below. Templates use schema-neutral fields
(`player1Id`/`player2Id`, `turn` in `['p1', 'p2']`, `p1TimeMs`/`p2TimeMs`,
`boardState`, `winner` in `['', player1Id, player2Id, 'draw']`, `endReason` in
`['', 'win', 'draw', 'resignation', 'timeout']`); map directly to game-specific
schemas (e.g., chess `whiteId`/`blackId`, `'w'`/`'b'`, `fen`,
`'checkmate'`/`'stalemate'`). Avoid ternary operators (`? :`) per `SKILL.md`.

```cel
function isParticipant(data) {
  return request.auth.uid in [data.player1Id, data.player2Id];
}

function isActiveTurn(data) {
  return (data.turn == 'p1' && request.auth.uid == data.player1Id) ||
    (data.turn == 'p2' && request.auth.uid == data.player2Id);
}

function isWaitingOpponent(data) {
  return (data.turn == 'p1' && request.auth.uid == data.player2Id) ||
    (data.turn == 'p2' && request.auth.uid == data.player1Id);
}

function activeClockLive(data) {
  let elapsedMs = request.time.toMillis() - data.lastMoveAt.toMillis();
  return elapsedMs >= 0 &&
    ((data.turn == 'p1' && data.p1TimeMs > elapsedMs) ||
      (data.turn == 'p2' && data.p2TimeMs > elapsedMs));
}

function activeClockExpired(data) {
  let elapsedMs = request.time.toMillis() - data.lastMoveAt.toMillis();
  return (data.turn == 'p1' && elapsedMs >= data.p1TimeMs) ||
    (data.turn == 'p2' && elapsedMs >= data.p2TimeMs);
}

// 1. Create & Join (waiting -> active): equal starting clocks, bounded
//    increment, createdAt/lastMoveAt stamped at create, no self-join
//    (creatorId != request.auth.uid), lastMoveAt reset at join so lobby wait
//    time never flags Player 1 or causes .toMillis() errors, deterministic
//    'random' seat assignment, and explicit invite-to-gameId binding:
function validGameCreate() {
  let d = request.resource.data;
  return d.status == 'waiting' &&
    d.creatorId == request.auth.uid &&
    d.p1TimeMs == d.p2TimeMs &&
    d.p1TimeMs >= 10000 && d.p1TimeMs <= 7200000 &&
    d.incrementMs >= 0 && d.incrementMs <= 60000 &&
    d.turn == 'p1' &&
    d.moveCount == 0 &&
    d.winner == '' &&
    d.endReason == '' &&
    d.drawOfferBy == '' &&
    d.pendingClaimBy == '' &&
    d.pendingWinner == '' &&
    d.pendingEndReason == '' &&
    d.createdAt == request.time &&
    d.lastMoveAt == request.time;
}

function validGameJoin(gameId) {
  let prev = resource.data;
  let next = request.resource.data;
  let randomP1Creator = prev.createdAt.toMillis() % 2 == 0;
  let seatsValid =
    (prev.seatPref == 'p1' && next.player1Id == prev.creatorId && next.player2Id == request.auth.uid) ||
    (prev.seatPref == 'p2' && next.player2Id == prev.creatorId && next.player1Id == request.auth.uid) ||
    (prev.seatPref == 'random' && randomP1Creator && next.player1Id == prev.creatorId && next.player2Id == request.auth.uid) ||
    (prev.seatPref == 'random' && !randomP1Creator && next.player2Id == prev.creatorId && next.player1Id == request.auth.uid);
  return prev.status == 'waiting' &&
    request.auth.uid != prev.creatorId &&
    next.status == 'active' &&
    next.lastMoveAt == request.time &&
    seatsValid &&
    (prev.isPublic ||
      (next.joinedInviteCode is string &&
        next.joinedInviteCode.size() >= 8 &&
        exists(/databases/$(database)/documents/invites/$(next.joinedInviteCode)) &&
        get(/databases/$(database)/documents/invites/$(next.joinedInviteCode)).data.gameId == gameId &&
        get(/databases/$(database)/documents/invites/$(next.joinedInviteCode)).data.creatorId == prev.creatorId)) &&
    next.diff(prev).affectedKeys().hasOnly([
      'status', 'player1Id', 'player2Id', 'lastMoveAt', 'joinedInviteCode'
    ]);
}

// 2. Server-measured clock deduction (upper-bound check prevents free time,
//    grace windows, and post-expiration increments):
function validTurnClock(prevTimeMs, nextTimeMs, incMs, lastMoveAt) {
  let elapsedMs = request.time.toMillis() - lastMoveAt.toMillis();
  return elapsedMs >= 0 &&
    prevTimeMs > elapsedMs &&
    nextTimeMs >= 0 &&
    nextTimeMs <= prevTimeMs - elapsedMs + incMs &&
    request.resource.data.lastMoveAt == request.time;
}

function validMoveClock(prev, next) {
  return (prev.turn == 'p1' &&
      next.p2TimeMs == prev.p2TimeMs &&
      validTurnClock(prev.p1TimeMs, next.p1TimeMs, prev.incrementMs, prev.lastMoveAt)) ||
    (prev.turn == 'p2' &&
      next.p1TimeMs == prev.p1TimeMs &&
      validTurnClock(prev.p2TimeMs, next.p2TimeMs, prev.incrementMs, prev.lastMoveAt));
}

// 3. Move update (with optional move-coupled pending outcome claim so advancing
//    turn does not block a checkmate/win claim) + two-way moves/{moveIndex}
//    batch atomicity:
function validMoveUpdate(gameId) {
  let prev = resource.data;
  let next = request.resource.data;
  return prev.status == 'active' &&
    isParticipant(prev) &&
    isActiveTurn(prev) &&
    ((prev.turn == 'p1' && next.turn == 'p2') ||
      (prev.turn == 'p2' && next.turn == 'p1')) &&
    next.moveCount == prev.moveCount + 1 &&
    next.get('drawOfferBy', '') == '' &&
    existsAfter(/databases/$(database)/documents/games/$(gameId)/moves/$(string(prev.moveCount))) &&
    validMoveClock(prev, next) &&
    ((next.status == 'active' &&
        next.diff(prev).affectedKeys().hasOnly([
          'turn', 'boardState', 'moveCount', 'p1TimeMs', 'p2TimeMs', 'lastMoveAt', 'drawOfferBy'
        ])) ||
      (next.status == 'pending_outcome' &&
        next.pendingClaimBy == request.auth.uid &&
        next.pendingEndReason in ['win', 'draw'] &&
        ((next.pendingEndReason == 'win' && next.pendingWinner == request.auth.uid) ||
          (next.pendingEndReason == 'draw' && next.pendingWinner == 'draw')) &&
        next.diff(prev).affectedKeys().hasOnly([
          'turn', 'boardState', 'moveCount', 'p1TimeMs', 'p2TimeMs', 'lastMoveAt',
          'drawOfferBy', 'status', 'pendingClaimBy', 'pendingWinner', 'pendingEndReason'
        ])));
}

// 4. Move-coupled outcome confirmation (with active-clock guard on draws),
//    rejection/dispute, self-resignation, and timeout (all clear pending*):
function validOutcomeConfirmation() {
  let prev = resource.data;
  let next = request.resource.data;
  let claimBy = prev.get('pendingClaimBy', '');
  return prev.status == 'pending_outcome' &&
    isParticipant(prev) &&
    claimBy in [prev.player1Id, prev.player2Id] &&
    claimBy != request.auth.uid &&
    (!isActiveTurn(prev) || prev.get('pendingWinner', '') != 'draw' || activeClockLive(prev)) &&
    next.status == 'completed' &&
    next.winner == prev.get('pendingWinner', '') &&
    next.endReason == prev.get('pendingEndReason', '') &&
    next.pendingClaimBy == '' &&
    next.pendingWinner == '' &&
    next.pendingEndReason == '' &&
    next.diff(prev).affectedKeys().hasOnly([
      'status', 'winner', 'endReason', 'pendingClaimBy', 'pendingWinner', 'pendingEndReason'
    ]);
}

function validOutcomeRejection() {
  let prev = resource.data;
  let next = request.resource.data;
  let claimBy = prev.get('pendingClaimBy', '');
  return prev.status == 'pending_outcome' &&
    isParticipant(prev) &&
    claimBy in [prev.player1Id, prev.player2Id] &&
    claimBy != request.auth.uid &&
    next.status == 'active' &&
    next.pendingClaimBy == '' &&
    next.pendingWinner == '' &&
    next.pendingEndReason == '' &&
    next.diff(prev).affectedKeys().hasOnly([
      'status', 'pendingClaimBy', 'pendingWinner', 'pendingEndReason'
    ]);
}

function validSelfResignation() {
  let prev = resource.data;
  let next = request.resource.data;
  return prev.status in ['active', 'pending_outcome'] &&
    isParticipant(prev) &&
    next.status == 'completed' &&
    ((request.auth.uid == prev.player1Id && next.winner == prev.player2Id) ||
      (request.auth.uid == prev.player2Id && next.winner == prev.player1Id)) &&
    next.endReason == 'resignation' &&
    next.pendingClaimBy == '' &&
    next.pendingWinner == '' &&
    next.pendingEndReason == '' &&
    next.diff(prev).affectedKeys().hasOnly([
      'status', 'winner', 'endReason', 'pendingClaimBy', 'pendingWinner', 'pendingEndReason'
    ]);
}

function validTimeoutClaim() {
  let prev = resource.data;
  let next = request.resource.data;
  return (prev.status == 'active' ||
      (prev.status == 'pending_outcome' &&
        prev.get('pendingClaimBy', '') == request.auth.uid)) &&
    isParticipant(prev) &&
    isWaitingOpponent(prev) &&
    activeClockExpired(prev) &&
    next.status == 'completed' &&
    next.winner == request.auth.uid &&
    next.endReason == 'timeout' &&
    next.pendingClaimBy == '' &&
    next.pendingWinner == '' &&
    next.pendingEndReason == '' &&
    next.diff(prev).affectedKeys().hasOnly([
      'status', 'winner', 'endReason', 'pendingClaimBy', 'pendingWinner', 'pendingEndReason'
    ]);
}

// 5. Non-move draw offers (locks lastMoveAt, clocks, turn, board, and ACLs):
function validDrawOffer() {
  let prev = resource.data;
  let next = request.resource.data;
  return prev.status == 'active' &&
    isParticipant(prev) &&
    prev.get('drawOfferBy', '') == '' &&
    next.drawOfferBy == request.auth.uid &&
    next.diff(prev).affectedKeys().hasOnly(['drawOfferBy']);
}

function validDrawDecline() {
  let prev = resource.data;
  let next = request.resource.data;
  return prev.status == 'active' &&
    isParticipant(prev) &&
    prev.get('drawOfferBy', '') in [prev.player1Id, prev.player2Id] &&
    next.drawOfferBy == '' &&
    next.diff(prev).affectedKeys().hasOnly(['drawOfferBy']);
}

function validDrawAccept() {
  let prev = resource.data;
  let next = request.resource.data;
  let offerBy = prev.get('drawOfferBy', '');
  return prev.status == 'active' &&
    isParticipant(prev) &&
    offerBy in [prev.player1Id, prev.player2Id] &&
    offerBy != request.auth.uid &&
    (!isActiveTurn(prev) || activeClockLive(prev)) &&
    next.status == 'completed' &&
    next.winner == 'draw' &&
    next.endReason == 'draw' &&
    next.drawOfferBy == '' &&
    next.diff(prev).affectedKeys().hasOnly([
      'status', 'winner', 'endReason', 'drawOfferBy'
    ]);
}
```

-   **Client clock-submission latency & skew**: Because `request.time` is
    stamped on commit after network upload, a naive client submitting
    `prevTimeMs - clientElapsed + incMs` fails with `PERMISSION_DENIED` against
    `nextTimeMs <= prevTimeMs - elapsedMs + incMs`. Client-direct callers must
    subtract a conservative latency/clock-skew safety margin from submitted
    `nextTimeMs` and retry on `permission-denied`, or use Section 1 (Admin SDK)
    for exact server-side clock accounting.
-   **Move-coupled pending claims vs. non-move draw offers**: Always couple
    `pending_outcome` claims with a move (`validMoveUpdate()`) so `turn`
    advances to the responder, and use non-move `drawOfferBy`
    (`validDrawOffer()` / `validDrawAccept()` / `validDrawDecline()`) for mutual
    draw offers without freezing `status`. Never add a standalone pre-move
    `pending_outcome` transition that leaves `turn` on the claimant, which
    freezes the claimant while their own clock ticks. With move-coupled claims,
    `turn` is always on the responder in `pending_outcome`, so they can confirm
    (`validOutcomeConfirmation()`), reject (`validOutcomeRejection()`), or be
    timed out by the claimant if they stall (`validTimeoutClaim()`).
-   **`'random'` seat assignment**: Deriving seats from create-time immutable
    state (`createdAt.toMillis() % 2 == 0`) stops the *joiner* from choosing a
    side without referencing unpredictable join-time `request.time`. A creator
    could still abandon and re-create waiting games until parity favors them;
    use Admin SDK seat assignment if creator grinding must be prevented.
-   **Move history (`games/{gameId}/moves/{moveIndex}`)**: Enforce
    `allow update, delete: if false;` and match `allow get, list` to parent game
    visibility. On `allow create`, validate move fields with a schema/size
    validator (checking `moveIndex`, move notation, `boardStateAfter`,
    `playerId`, `createdAt == request.time`) and check `get()`/`getAfter()` on
    the parent game: `parentBefore.status == 'active'` (not `parentAfter`, which
    is `'pending_outcome'` on move-coupled outcome claims),
    `isActiveTurn(parentBefore)`, `moveIndex == string(parentBefore.moveCount)`,
    `parentAfter.moveCount == parentBefore.moveCount + 1`,
    `request.resource.data.moveIndex == parentBefore.moveCount`,
    `request.resource.data.boardStateAfter == parentAfter.boardState`, and
    `request.resource.data.playerId == request.auth.uid`.
-   **Private waiting games**: Let participants (`creatorId`, `player1Id`,
    `player2Id`) `list` their own `isPublic == false` games. Store public join
    metadata on `invites/{inviteCode}`
    (`allow get: if isAuthenticated(); allow list, update, delete: if false;`),
    require `invites/{inviteCode}` `allow create` to bind
    `request.resource.data.creatorId == request.auth.uid` and
    `getAfter(/databases/$(database)/documents/games/$(request.resource.data.gameId)).data.creatorId
    == request.auth.uid` (so non-creators cannot forge invites to another user's
    private game), verify both `gameId == gameId` and
    `creatorId == prev.creatorId` on `get(.../invites/$(code)).data` in
    `validGameJoin()`, and do **not** store the secret `inviteCode` on
    `games/{gameId}` prior to join when `games/{gameId}` permits
    `allow get: if isAuthenticated()`.
-   **Completed games & user win/loss/draw records**: Enforce
    `allow delete: if false;` on `games/{gameId}` so losers cannot delete
    completed games to erase records. Without Admin SDK, prefer deriving player
    records dynamically by querying immutable completed `games`—this keeps
    `users/{userId}` free of mutable stats and preserves owner account deletion
    (`allow delete: if isOwner(userId)`). Only lock `wins`/`losses`/`draws`
    immutable and set `allow delete: if false;` on `users/{userId}` if stats
    live directly on the profile document (note that client claim-flag patterns
    cannot force losers to record their own losses; use Admin SDK for
    authoritative profile stats/ratings).
-   **Eager `let` evaluation, split `allow update`, & rule limits**: Cloud
    Firestore evaluates every `let` binding inside a function **eagerly** before
    `return` runs (never put `get(path).data` in a `let` binding before checking
    `exists(path)` or `status` preconditions), and enforces documented limits of
    **1,000 expressions evaluated per request** and **at most 10 `let` bindings
    per function**. Do **not** combine all transitions into one un-gated
    `allow update` `||` chain; split them into separate `allow update`
    statements pre-gated on cheap `resource.data.status` /
    `request.resource.data` checks *before* schema validators or
    `exists()`/`get()` helpers:

    ```cel
    // Split allow update rules so non-matching transitions short-circuit
    // before schema checks or exists()/get() lookups:
    allow update: if isSignedIn() && resource.data.status == 'waiting'
      && request.resource.data.status == 'active' && validGameJoin(gameId);
    allow update: if isSignedIn() && resource.data.status == 'active'
      && request.resource.data.moveCount == resource.data.moveCount + 1
      && validMoveUpdate(gameId);
    allow update: if isSignedIn() && resource.data.status == 'pending_outcome'
      && request.resource.data.status == 'completed'
      && request.resource.data.endReason != 'resignation'
      && request.resource.data.endReason != 'timeout'
      && validOutcomeConfirmation();
    allow update: if isSignedIn() && resource.data.status == 'pending_outcome'
      && request.resource.data.status == 'active' && validOutcomeRejection();
    allow update: if isSignedIn()
      && resource.data.status in ['active', 'pending_outcome']
      && request.resource.data.endReason == 'resignation'
      && validSelfResignation();
    allow update: if isSignedIn()
      && resource.data.status in ['active', 'pending_outcome']
      && request.resource.data.endReason == 'timeout' && validTimeoutClaim();
    allow update: if isSignedIn() && resource.data.status == 'active'
      && request.resource.data.moveCount == resource.data.moveCount
      && (validDrawOffer() || validDrawDecline() || validDrawAccept());
    ```
