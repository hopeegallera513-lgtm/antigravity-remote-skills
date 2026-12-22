# Firestore Security Rules Code Examples and Templates

Use these extended helpers and worked templates alongside the required
`rules_version = '2';` header, `Assumed Data Model`/`Access Matrix`, and core
helpers in `SKILL.md` (Phase-1, Step 4).

## 1. Extended Helper Functions

Add as needed inside `match /databases/{database}/documents` alongside the core
helpers from `SKILL.md`:

```cel
function isDocOwner() {
  return isAuthenticated() && request.auth.uid == resource.data.uid;
}
function uidUnchanged() {
  return !('uid' in request.resource.data) || request.resource.data.uid == request.auth.uid;
}
function validStringLength(field, minLen, maxLen) {
  return request.resource.data[field] is string &&
    request.resource.data[field].size() >= minLen &&
    request.resource.data[field].size() <= maxLen;
}
function isValidOptionalString(field, minLen, maxLen) {
  return !(field in request.resource.data) ||
    (request.resource.data[field] is string &&
     request.resource.data[field].size() >= minLen &&
     request.resource.data[field].size() <= maxLen);
}
function isValidDateString(dateStr) {
  return dateStr is string && dateStr.size() <= 64 &&
    dateStr.matches("^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}.*Z?$");
}
function isScopedPath(path) {
  return path is string && path.size() <= 1024 &&
    path.matches("^users/" + request.auth.uid + "/.*");
}
function isPositive(field) {
  return request.resource.data[field] is number && request.resource.data[field] > 0;
}
function isValidList(list, maxSize) {
  return list is list && list.size() <= maxSize;
}
function isValidMap(mapData, allowedKeys) {
  return mapData is map && mapData.keys().hasOnly(allowedKeys);
}
function isRecent(time) {
  return time is timestamp &&
    time > request.time - duration.value(5, 'm') && time <= request.time;
}
```

## 2. RBAC and Single Bootstrapped Admin Pattern

```cel
function isAdmin() {
  return isAuthenticated() &&
    request.auth.token.email == 'owner@example.com' &&
    request.auth.token.email_verified == true;
  // Only add a secondary DB role check if multi-admin assignment is explicitly requested:
  // || (exists(/databases/$(database)/documents/users/$(request.auth.uid)) &&
  //     get(/databases/$(database)/documents/users/$(request.auth.uid)).data.get('role', '') == 'admin')
}

function isValidUser(data) {
  return data.keys().hasAll(['uid', 'displayName', 'role']) &&
    data.keys().hasOnly(['uid', 'displayName', 'photoURL', 'role']) &&
    data.uid is string && data.uid.size() > 0 && data.uid.size() <= 128 &&
    data.displayName is string && data.displayName.size() > 0 && data.displayName.size() <= 100 &&
    (!('photoURL' in data) || isValidUrl(data.photoURL)) &&
    data.role in ['user', 'admin'];
}

match /users/{userId} {
  allow get, list: if isAuthenticated(); // Non-PII profile for user discovery
  allow create: if isAuthenticated() &&
    isValidUser(request.resource.data) &&
    request.resource.data.uid == userId &&
    ((isOwner(userId) && request.resource.data.role == 'user') || isAdmin());
  allow update: if isAuthenticated() &&
    isValidUser(request.resource.data) &&
    areImmutableFieldsUnchanged(['uid']) &&
    ((isOwner(userId) && areImmutableFieldsUnchanged(['role'])) || isAdmin());
  allow delete: if isAdmin();
}
```

## 3. Multi-User Ticket Assignment and Claiming Pattern

Always verify *who* is acting (`createdBy`, `assigneeId`, or `isAdmin()`) and
read optional fields with `.get()`:

```cel
allow update: if isAuthenticated() &&
  isValidTicket(request.resource.data) &&
  areImmutableFieldsUnchanged(['createdBy', 'createdAt', 'projectId']) && (
    isAdmin() ||
    resource.data.createdBy == request.auth.uid ||
    // Current assignee updates status or reassigns:
    (resource.data.get('assigneeId', '') == request.auth.uid &&
     request.resource.data.diff(resource.data).affectedKeys()
       .hasOnly(['assigneeId', 'status', 'updatedAt'])) ||
    // Optional self-claim of unassigned ticket (include only when requested):
    (resource.data.get('assigneeId', '') == '' &&
     request.resource.data.get('assigneeId', '') == request.auth.uid &&
     request.resource.data.diff(resource.data).affectedKeys()
       .hasOnly(['assigneeId', 'status', 'updatedAt']))
  );
```

## 4. Vendor/Product Ownership (Avoiding Diff-Only Trap)

```cel
// INSECURE: any signed-in user can overwrite another vendor's product:
// allow update: if isAuthenticated() &&
//   request.resource.data.diff(resource.data).affectedKeys().hasOnly(['title', 'price', 'stock']) &&
//   isValidProduct(request.resource.data);

// SECURE: binds update to vendorId or admin
allow update: if isAuthenticated() &&
  isValidProduct(request.resource.data) &&
  areImmutableFieldsUnchanged(['vendorId', 'createdAt']) &&
  (isAdmin() || resource.data.vendorId == request.auth.uid);
```

## 5. No-App-Code Content-Owner-Only Fallback Template

Scope access to each user's private subtree with root-doc `isValidUser` and
`uidNotModified()` validation (see `SKILL.md` Phase-1, Step 3) and deny all
other paths:

```cel
rules_version = '2';

// Assumed Data Model: /users/{userId} { uid (string, immutable), displayName (string, max 100), email (string, max 254, optional) }
// Access Matrix: /users/{userId} (+ subcollections) -> read/delete: owner; create/update: owner (validated)
service cloud.firestore {
  match /databases/{database}/documents {
    function isAuthenticated() { return request.auth != null; }
    function isOwner(userId) { return isAuthenticated() && request.auth.uid == userId; }
    function uidNotModified() {
      return (!('uid' in resource.data) && (!('uid' in request.resource.data) || request.resource.data.uid == request.auth.uid))
        || ('uid' in resource.data && 'uid' in request.resource.data && request.resource.data.uid == resource.data.uid);
    }
    function isValidUser(data) {
      return data.keys().hasAll(['uid', 'displayName'])
        && data.keys().hasOnly(['uid', 'displayName', 'email'])
        && data.uid is string && data.uid.size() > 0 && data.uid.size() <= 128
        && data.displayName is string && data.displayName.size() > 0 && data.displayName.size() <= 100
        && (!('email' in data) || (data.email is string && data.email.size() <= 254));
    }

    match /users/{userId} {
      allow read, delete: if isOwner(userId);
      allow create: if isOwner(userId)
        && request.resource.data.uid == userId
        && isValidUser(request.resource.data);
      allow update: if isOwner(userId)
        && isValidUser(request.resource.data)
        && uidNotModified();

      match /{document=**} {
        allow read, delete: if isOwner(userId);
        allow create, update: if isOwner(userId) &&
          request.resource.data.keys().size() <= 50;
      }
    }

    match /{document=**} {
      allow read, write: if false;
    }
  }
}
```
