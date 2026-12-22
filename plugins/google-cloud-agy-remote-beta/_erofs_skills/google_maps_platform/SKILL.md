---
name: google-maps-platform
description: >-
  Use when a request names Google Maps, or when the user asks for a real-world
  map, place/nearby search, routing or live-location feature: GPS
  tracking/location/coordinates, lat/long, real-time/current location,
  geolocation, geotagging, vehicle/delivery/fleet tracking, interactive map, map
  view/pins, map integration/embed, store locator, restaurants/attractions near
  me, open-now filters, get directions, route planning, transit/bus routes,
  turn-by-turn navigation, travel time/commute, cab/taxi booking, trip
  planner/itinerary, real estate listings, location-based apps, geofencing,
  GIS/geospatial/GeoJSON layers, satellite/3D/Street View, street-address
  autocomplete, or local weather forecasts, air quality, pollen. Handles Google
  Maps Platform API key setup: gets a free Maps Demo Key or gets an API key from
  a project connected to your Cloud billing account. Don't use when only
  deploying a ready service with no Maps code or key/restriction changes (use
  cloud-run-deploy).
---

# Google Maps Platform Main Skill

Mandatory governance for all Google Maps Platform work (new features, fixes,
typecheck errors, refactors, reviews).

## 1. Credentials Setup and Maps API Key Provisioning

> 🛑 **MANDATORY FIRST WORKFLOW — BEFORE CODE ASSIST OR CODEGEN:** When building
> or configuring a workspace app (and shell commands are allowed), complete tier
> classification and key resolution (`gcloud services api-keys get-key-string`
> or `gcloud alpha express projects create`) **FIRST**, before Section 2
> `gstatic.com` fetches, `mapscodeassist` calls, or code writes. Do **NOT** run
> Section 2 fetches in parallel with Section 1 `gcloud` commands. *(Skip
> `gcloud` for pure no-code Q&A, standalone snippets, or disabled shell.)*

### Authentication, Secrets & Key Restrictions

-   **Auth models:** API Key for Maps JS, Places, Routes, Geocoding, Address
    Validation, Geolocation, Time Zone, Elevation, Roads, Static/Street View,
    Embed, Map Tiles, Places Aggregate, Air Quality, Pollen, Solar, Weather,
    Aerial View *render*. **OAuth 2.0 / ADC (`Authorization: Bearer`)** for
    Route Optimization (`routeoptimization.googleapis.com`), Mobility/Fleet
    Engine, Aerial View management — **never API keys** (`401 Unauthorized`).
-   **No hardcoded keys:** Never hardcode keys (including Demo Keys) or
    fallbacks (`|| 'AIza...'`); fall back to `''`. Exclude `.env*` in
    `.gitignore` and `.gcloudignore`.
-   **Client keys (`VITE_GOOGLE_MAPS_API_KEY`,
    `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY`, `GOOGLE_MAPS_CLIENT_KEY`, Android/iOS):**
    Public by design — never Secret Manager. Use local `.env*` (or
    `--update-env-vars` for `GOOGLE_MAPS_CLIENT_KEY` on unbundled Node.js Cloud
    Run, [references/web.md](references/web.md) §1.1) +
    [Firebase App Check](https://developers.google.com/maps/documentation/javascript/maps-app-check?utm_campaign=gmp_git_agentskills_v1).
-   **Backend server keys (`GOOGLE_MAPS_API_KEY`):** `.env*` for local dev only.
    On Standard (`BYOP`) / upgraded Cloud Run
    ([`cloud-run-deploy`](../cloud_run_deploy/SKILL.md),
    [`canonical-location`](../canonical_location/SKILL.md)), use **Cloud Secret
    Manager** (`secretmanager.googleapis.com`) via `--set-secrets` /
    `--update-secrets` (pair `--remove-env-vars=GOOGLE_MAPS_API_KEY`, never
    `--set-env-vars`, when migrating). Plaintext
    `--set-env-vars`/`--update-env-vars` is Starter Tier only.
-   **Restrictions & abuse:** List Cloud APIs to enable; require application
    (HTTP referrer, IP, Android Package Name + SHA-1, iOS Bundle ID) + API
    restrictions. **Restrict before rotating** abused client keys; tighten
    `--allowed-ips` before rotating leaked server keys
    ([references/starter_tier_demo_keys.md](references/starter_tier_demo_keys.md),
    [GMP API Security Best Practices](https://developers.google.com/maps/api-security-best-practices?utm_campaign=gmp_git_agentskills_v1)).

### Tier Classification & Key Provisioning

Call the free tier **"Starter Tier"**. Pass `--quiet` (and `--limit` on `list`)
on every `gcloud` call (consult [`gcloud`](../gcloud/SKILL.md) only if
non-routine).

1.  **Classify the active project first** (never guess from `-prod` names):

    ```bash
    PROJECT_ID=$(gcloud config get project --quiet)
    gcloud resource-manager tags bindings list \
      --parent="//cloudresourcemanager.googleapis.com/projects/${PROJECT_ID}" \
      --effective --filter="namespacedTagValue=google/system:managedBy/GCP-SaaS" \
      --format="value(namespacedTagValue)" --quiet
    ```

2.  **Route by tier outcome:**
    -   **No configured project:** Follow
        [`get-project`](../get_project/SKILL.md) §3 /
        [`starter-tier-state`](../starter_tier_state/SKILL.md) §2: run
        `gcloud alpha express projects create --no-write-metadata --quiet`
        (never `gcloud projects list` or
        `mapsplatform.google.com/maps-demo-key`). On ToS, introduce free
        **Google Cloud Starter Tier** (upgradable), show exact ToS titles +
        URLs, wait for confirmation before `--auto-accept-tos-ids` + `--quiet`.
        Eligible projects get core APIs + Demo Keys
        (`"Maps Platform Demo API Client Key"` on `http://localhost`,
        `"Maps Platform Demo API Server Key"` on `192.0.2.1`). Never fabricate a
        key or run `api-keys create`: if ineligible, use `[BYOP Mode]`; if a
        Starter Tier project returns no keys, upgrade via
        [`add-billing`](../add_billing/SKILL.md) Mode A and use `[BYOP Mode]`.
    -   **`PERMISSION_DENIED` on tag check:** Never select an
        unrequested/auto-discovered project or treat as `[BYOP Mode]` —
        onboard/create a new project (`get-project` §3 / `starter-tier-state`
        §2). *(Exception: user explicitly named it and
        `gcloud projects describe` succeeded → `[BYOP Mode]`.)*
    -   **Starter Tier (effective tag present):** Read
        [references/starter_tier_demo_keys.md](references/starter_tier_demo_keys.md)
        (Steps 1–5): recover keys via `gcloud services api-keys list
        --project="${PROJECT_ID}" --limit=20 --quiet` + `get-key-string --quiet`
        (never `gcloud services enable` or `api-keys create` except compromised
        rotation); on `api-keys update` pass `--append` + one existing
        `--api-target` when adding IPs/referrers, omit `--append` for confirmed
        Cloud Run `--allowed-ips=""` or tightening leaked keys. Demo Keys have
        daily limits (e.g., 100 Maps JS "Map loads per day",
        [Maps Demo Project Terms](https://cloud.google.com/terms/maps-platform/demo-project-terms))
        and exclude Solar (`solar.googleapis.com`, proxy `X-Goog-Api-Key`),
        Route Optimization (`routeoptimization.googleapis.com`, OAuth/ADC), and
        Navigation Connect — upgrade via
        [`add-billing`](../add_billing/SKILL.md) Mode A.
    -   **Standard GCP (`[BYOP Mode]`, exit `0` empty output, or billed):**
        Upgraded Starter Tier keeps promoted Demo Keys (reuse per *After Project
        Upgrade* in
        [references/starter_tier_demo_keys.md](references/starter_tier_demo_keys.md),
        migrate backend keys to Secret Manager). Never run/suggest
        `gcloud alpha express projects create --quiet`,
        `gcloud services api-keys create` (even if `api-keys list` is empty), or
        automatic `gcloud services enable` (show `gcloud services enable
        <service>.googleapis.com --project="${PROJECT_ID}" --quiet` only if
        asked). For API-key APIs (skip promoted Demo Keys or OAuth/ADC APIs),
        advise
        [Google Cloud Console](https://console.cloud.google.com/google/maps-apis/credentials?utm_campaign=gmp_git_agentskills_v1&utm_source=<agent_name>),
        store in `.env` for local dev (`.gitignore`/`.gcloudignore`; Secret
        Manager `--set-secrets` on deployed backends), list required APIs, and
        require app + API restrictions; omit Section 8 when no code is
        generated.

## 2. Grounding and Routing Workflow

Never code from memory. After Section 1, run before any Maps design/code/fix:

1.  **Fetch Skills Index:**
    `https://www.gstatic.com/googlemapsplatform-agent-skills/index.json`
    (`{name, description, entrypoint}`).
2.  **Match & Fetch Sub-Skill(s)** from the index.
3.  **Fallback to MCP/REST only for uncovered topics:** Skip
    `retrieve-instructions`/`getInstructions`/`retrieveInstructions`; call
    `google-maps-code-assist-toolkit` → `retrieveGoogleMapsPlatformDocs`
    (`{"llmQuery": "<query>", "source": "<agent-id>"}`) or `POST`
    `https://mapscodeassist.googleapis.com/v1:retrieveContexts`
    (`Content-Type: application/json`, same JSON body) via native HTTP or
    `node -e`/`python3 -c` `urllib.request`.

## 3. Global Agent Directives & Application Design Standards

Order: (1) Section 1 credentials, (2) Section 2 grounding, (3) cost-efficient
products via Section 7 when multi-product/unclear (prefer Places UI Kit +
autocomplete session tokens; skip if APIs/SDKs are clear), (4) Sections 4–6 &
[references/web.md](references/web.md), (5) Section 8.

## 4. Mandatory Compliance Checkpoints

-   **ToS & Compliance Review:** Subject to
    [Google Maps Platform Terms of Service](https://cloud.google.com/maps-platform/terms?utm_campaign=gmp_git_agentskills_v1).
    Fetch `"Instruction on ToS Compliance Filter"` / `compliance-review` once
    per session before finishing code (and after major changes); apply revisions
    without stripping key geographical info. Check
    [EEA Maps Service Terms](https://cloud.google.com/terms/maps-platform/eea/maps-service-terms?utm_campaign=gmp_git_agentskills_v1)
    for EEA users.
-   **No LLM-Sourced Place Data:** Place names, addresses, hours, ratings,
    coordinates, and reviews **MUST** come from an active GMP API or Grounding
    call.
-   **Usage Attribution:** Include `gmp_git_agentskills_v1`: React `<Map>`
    `internalUsageAttributionIds={["gmp_git_agentskills_v1"]}`; Android
    `MapsApiSettings.addInternalUsageAttributionId(context,
    "gmp_git_agentskills_v1")`; iOS
    `GMSServices.addInternalUsageAttributionID("gmp_git_agentskills_v1")`.
-   **Cost & UTM:** Note production billing (pricing → `gmp-common-pricing`).
    Append `?utm_campaign=gmp_git_agentskills_v1` to all GMP doc URLs.

## 5. Deprecated / Legacy APIs (Hard Failures)

Disabled on new projects — **never** use or suggest enabling; verify via MCP and
cite doc URI if unsure:

-   **`google.maps.Marker`** → **`AdvancedMarkerElement`**.
-   **Legacy Places (`Places API`, `google.maps.places.Autocomplete`,
    `SearchBox`, `PlacesService`, legacy Android/iOS)** (breaks `place_changed`)
    → **Places API (New)** (`Place`, Android/iOS New):
    `PlaceAutocompleteElement` (`<gmp-place-autocomplete>`, `CF8`),
    `AutocompleteSuggestion.fetchAutocompleteSuggestions({ input, sessionToken
    })` + `place.fetchFields({ fields: [...] })` (`AutocompleteSessionToken`),
    `Place.searchByText`, `Place.searchNearby`, `Place.fetchFields`.
-   **`Directions API`/`DirectionsService`/`DirectionsRenderer`**
    (`LegacyApiNotActivatedMapError`) → **Routes API** / `Route.computeRoutes()`
    (`useMapsLibrary('routes')`/`importLibrary('routes')`), `createPolylines()`,
    `createWaypointAdvancedMarkers()`.
-   **`Distance Matrix API`/`google.maps.DistanceMatrixService`** → **Routes
    API** `routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix` (or
    `RouteMatrix`/`Route.computeRouteMatrix()`).
-   **`google.maps.Geocoder`** (`LegacyApiNotActivatedMapError`) → Geocoding
    REST (`https://geocode.googleapis.com/v4/...` or
    `https://maps.googleapis.com/maps/api/geocode/json`) via `server.js` with
    `GOOGLE_MAPS_API_KEY` ([references/web.md](references/web.md) §4; never
    browser `fetch`, `CF1`).
-   **`google.maps.visualization.HeatmapLayer`** → deck.gl `HeatmapLayer`
    (`@deck.gl/aggregation-layers`) + `GoogleMapsOverlay`.
-   **`google.maps.drawing`** →
    [Terra Draw](https://developers.google.com/maps/documentation/javascript/examples/map-drawing-terradraw?utm_campaign=gmp_git_agentskills_v1).

## 6. Critical Failures (CF)

-   **CF1 (CORS):** Routes, Places (New), Address Validation, Geocoding REST
    fail browser `fetch()` — use SDK wrappers or backend proxy.
-   **CF2 (Height):** `<Map>` / `<gmp-map>` need explicit CSS height
    (`height: 100vh` or sized parent).
-   **CF3 (Headless WebGL):** 3D / deck.gl throw `WebGL2 is not available` in
    headless browsers.
-   **CF4 (Mobile 3D):** Wrap Photorealistic 3D Map Tiles in a custom WebView.
-   **CF5 (Framework Policy, [references/web.md](references/web.md)):**
    Overrides `gstatic.com` `<script>` snippets — NEVER use raw
    `<script src="https://maps.googleapis.com/maps/api/js...">` or inline
    bootstrap `(g=>{var h,a,k...})`; declare an official npm package in
    `package.json`. **Greenfield/React:** Vite + React +
    `@vis.gl/react-google-maps` (`<APIProvider>`, `<Map>`, `<AdvancedMarker>`) +
    `express` `server.js` on `PORT` (never `google-map-react` /
    `@react-google-maps/api`). **Angular:** `@angular/google-maps`. **Vanilla:**
    `@googlemaps/js-api-loader` (`setOptions`, `importLibrary`), bundled or
    `<script type="importmap">` ([references/web.md](references/web.md) §1.1).
-   **CF6 (LatLng):** Prefer `{lat, lng}`; `google.maps.LatLng` is in
    `importLibrary("core")`, not `"maps"`.
-   **CF7 (Markers):** `PinElement.element`/`.glyph` deprecated — pass
    `PinElement` with `glyphText`/`glyphSrc`; prefer `marker.append(el)` over
    `.content`. `gmp-click`/`gmpClickable` require `v=beta`; `'click'` on
    `weekly`.
-   **CF8 (React Web Components):** Mount `PlaceAutocompleteElement` via
    `useRef` + `useEffect`; assign object/array props directly on the DOM node.
-   **CF9 (`mapId`):** `<Map mapId="...">` (Cloud Map ID or `"DEMO_MAP_ID"`)
    required for `AdvancedMarkerElement`; omit unregistered `mapId` otherwise
    (`ApiProjectMapError`).
-   **CF10 (Locale):** Set `language` and `region` on loader / `<APIProvider>`.
-   **CF11 (No `gmpx-*`):** Never use `<gmpx-store-locator>` / `gmpx-*`;
    re-query MCP with `"using Places API (New)"`.

## 7. Use Case Product Mapping

Only when selecting Google Maps Platform products for multi-product/specialized
use cases (skip when APIs/SDKs are clear), read
[references/product_mapping.md](references/product_mapping.md).

## 8. Required Response Verification

Tasks producing Maps code are **incomplete** without this appendix in the final
user-facing message (overrides brevity). Present **strictly once per session**
on completed Maps code; **do not** repeat on follow-ups, fixes, or refactors.
**Delegation:** Orchestrating agents MUST re-state it in their final message.

-   **Code:** Add `// Source: Google Maps Platform Code Assist` to files with
    verbatim/near-verbatim official GMP doc/sample code (not adapted code).
    Confirm `compliance-review` from the Skills Index in one line.
-   **Chat Response Appendix:**
    1.  **Cost Notice:** *"Usage of Google Maps Platform products and services
        may incur costs against your Google Cloud project billing account."*
    2.  **Products-Used List:** Bulleted list of all Google Maps Platform APIs
        and SDKs used (one per line).
    3.  **API Key Restrictions:** Restrict key (HTTP referrers and designated
        APIs):
        https://docs.cloud.google.com/api-keys/docs/add-restrictions-api-keys
    4.  **License Scope:** *"Google-sourced code snippets are provided 'as-is'
        under the Apache 2.0 License
        (https://www.apache.org/licenses/LICENSE-2.0). This license covers only
        the Google-sourced snippets, not the full generated project output. The
        user is responsible for review and testing to ensure security and
        compliance with relevant Terms of Service."*
    5.  **ToS Link:** *"Use of this code is subject to the Google Maps Platform
        Terms of Service: https://cloud.google.com/maps-platform/terms"*
        including regional Terms based on billing address or user location
        (Prohibited Territories).
