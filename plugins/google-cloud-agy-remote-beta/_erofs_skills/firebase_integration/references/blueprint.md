# `firebase-blueprint.json` Reference

Static data-model plan keeping client models and `firestore.rules` aligned (does
not deploy or secure cloud resources). Write `./firebase-blueprint.json` in CWD
using this self-contained schema:

```json
{
  "entities": {
    "EntityName": {
      "title": "Entity Title",
      "description": "Entity description",
      "type": "object",
      "properties": {
        "propertyName": {
          "type": "string",
          "description": "Property description",
          "maxLength": 100,
          "pattern": "^[a-zA-Z0-9_-]+$"
        }
      },
      "required": ["propertyName"]
    }
  },
  "firestore": {
    "/collectionPath/{documentId}": {
      "schema": "EntityName",
      "description": "Collection purpose"
    }
  }
}
```

-   `entities`: database-agnostic shapes; `firestore`: maps paths to entities.
-   Prefer flat top-level collections with an `ownerId` field (for example,
    `/notes/{noteId}`) over nested subcollections under `/users/{uid}` when no
    user profile document is needed.
-   When authoring rules, update `./firebase-blueprint.json` first, then sync
    `./firestore.rules` via `firebase-write-rules`.
