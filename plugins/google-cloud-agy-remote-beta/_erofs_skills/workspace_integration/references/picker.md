# Google Picker API

Client-side JS widget loaded via `https://apis.google.com/js/api.js`
(`gapi.load('picker', ...)`), not a REST API.

## Scopes (BOTH Required Together)

*   `https://www.googleapis.com/auth/drive.file`
*   `https://www.googleapis.com/auth/drive.metadata.readonly`

## Starter Tier vs. `[BYOP Mode]`

Check tier via `starter-tier-state`:

*   **Starter Tier**: Do **not** run
    `gcloud services api-keys create --api-target=service=picker.googleapis.com`
    or call `.setDeveloperKey(apiKey)`
    (`customConstraints/custom.restrictTrafficKeyServices` blocks Picker API
    keys; `.setOAuthToken` + `.setOrigin` works alone).
*   **`[BYOP Mode]`**: Reuse an existing key permitted for
    `picker.googleapis.com`, or create one restricted to Picker + HTTP referrers
    and expose as `VITE_GOOGLE_API_KEY` in `.env` (read via
    `import.meta.env.VITE_GOOGLE_API_KEY`, pass to `.setDeveloperKey(apiKey)`).
    Never reuse a Gemini API key or unpermitted key:

```bash
gcloud services api-keys create \
  --display-name="Google Picker browser key" \
  --api-target=service=picker.googleapis.com \
  --allowed-referrers="${SERVICE_URL}/*" \
  --project="${PROJECT_ID}" --quiet
```

## Pattern

```javascript
function createPicker(accessToken, apiKey) {
  const pickerOrigin = window.location.ancestorOrigins?.length
    ? window.location.ancestorOrigins[window.location.ancestorOrigins.length - 1]
    : window.location.origin;

  const builder = new google.picker.PickerBuilder()
    .addView(google.picker.ViewId.DOCS)
    .setOAuthToken(accessToken)
    .setCallback((data) => {
      if (data.action === google.picker.Action.PICKED) console.log(data.docs[0].name);
    })
    .setOrigin(pickerOrigin);

  // [BYOP Mode] only; omit on Starter Tier.
  if (apiKey) builder.setDeveloperKey(apiKey);
  builder.build().setVisible(true);
}
```
