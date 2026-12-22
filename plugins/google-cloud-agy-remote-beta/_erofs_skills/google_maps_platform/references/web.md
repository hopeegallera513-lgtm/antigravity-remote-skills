# Google Maps Platform Web, React & Backend Proxy Reference

Patterns for React (`@vis.gl/react-google-maps`), Vanilla JS/TS
(`@googlemaps/js-api-loader`), and Express backends (`server.js` REST &
OAuth/ADC proxies).

> **Two-Key Architecture (Mandatory on Starter Tier, Default on
> `[BYOP Mode]`):**
>
> -   **Precedence:** In any workspace web app (`./package.json` present or
>     created, including Vite-only scaffolds without `express`, or `.env`/setup
>     tasks), **Two-Key + §4 `server.js` proxy** overrides single-key browser
>     wrappers in `gstatic.com` sub-skills and `../SKILL.md` §5/`CF1`/`CF8`. Use
>     **§5** only for standalone client snippets (no `./package.json`) or when a
>     `[BYOP Mode]` user explicitly requests one key.
> -   **Client Key (`VITE_GOOGLE_MAPS_API_KEY`):** Browser rendering only (§1–3:
>     `<Map>`, `<AdvancedMarker>`/`PinElement`, `<InfoWindow>`, `Polyline`,
>     `geometry.encoding.decodePath()`, `maps3d`, Maps Embed), restricted by
>     HTTP referrers (`http://localhost`, `http://127.0.0.1`,
>     `https://<domain>/*`; never port wildcards) + client SDK targets. Map-only
>     apps need only this key.
> -   **Server Key (`GOOGLE_MAPS_API_KEY`, never `VITE_`):** Backend `server.js`
>     proxies (§4) for Places (New), Routes, Geocoding, Elevation, Address
>     Validation, Weather, Solar, Air Quality, Pollen — restricted by IP (or
>     server-only) + specific APIs.
> -   **Starter Tier:** MUST use both Demo Keys + §4 `server.js` for any Web
>     Service — **never** call browser Places, Routes
>     (`useMapsLibrary('routes')` / `Route.computeRoutes`), Geocoding, or
>     Elevation with `VITE_GOOGLE_MAPS_API_KEY`, **not even in a `catch`
>     fallback**. Follow [starter_tier_demo_keys.md](starter_tier_demo_keys.md)
>     Steps 1–5.
> -   **`[BYOP Mode]`:** Create and restrict both keys in
>     [Google Cloud Console](https://console.cloud.google.com/google/maps-apis/credentials?utm_campaign=gmp_git_agentskills_v1&utm_source=<agent_name>),
>     wire `.env` (§1), and scaffold §4 `server.js` for Web Services.

--------------------------------------------------------------------------------

## 1. Package Installation, Two-Key `.env` & Cloud Run Wiring

Every web map app **MUST** declare an official Maps npm package in
`./package.json` — **NEVER** use raw
`<script src="https://maps.googleapis.com/maps/api/js...">` or inline bootstrap
`(g=>{var h,a,k...})`:

-   **Greenfield web apps (default) & React:** Vite + React +
    `npm install @vis.gl/react-google-maps express` (`server.js` serves proxies
    and `vite build` on `PORT`; never `google-map-react` or
    `@react-google-maps/api`).
-   **Existing / requested Vanilla JS/TS:**
    `npm install @googlemaps/js-api-loader express` + bundle (Vite/`esbuild`),
    or importmap for existing unbundled servers (§1.1).
-   **Angular:** `@angular/google-maps`.

Write `./.env` (exclude `.env*` in `.gitignore` & `.gcloudignore`; load `.env`
in Node 20.12+ via `try { process.loadEnvFile?.(path.join(__dirname, '.env')); }
catch (err) { if (err?.code !== 'ENOENT') throw err; }`):

```bash
VITE_GOOGLE_MAPS_API_KEY=your_client_api_key
VITE_GOOGLE_MAPS_MAP_ID=DEMO_MAP_ID
GOOGLE_MAPS_API_KEY=your_server_api_key
```

-   **Cloud Run (`cloud-run-deploy` & `canonical-location`):** Resolve
    `--region` (`us-east1` fallback; never `--region=<REGION>`), deploy via
    `gcloud alpha run deploy` (`--max=1 --no-cpu-boost` on Starter Tier), and
    run `npm run build` first so Vite embeds `VITE_GOOGLE_MAPS_API_KEY`. For
    `GOOGLE_MAPS_API_KEY`: **Starter Tier only** uses
    [`--set-env-vars`](https://docs.cloud.google.com/sdk/gcloud/reference/run/deploy#--set-env-vars)
    / `--update-env-vars` (plus
    [starter_tier_demo_keys.md](starter_tier_demo_keys.md) Steps 3 & 5);
    **`[BYOP Mode]` / upgraded** mounts from Cloud Secret Manager via
    `--set-secrets=GOOGLE_MAPS_API_KEY=<SECRET_NAME>:latest` (or
    `--update-secrets`, `../SKILL.md` §1).
-   **Browser env access** (fall back to `''`, never a key literal):
    `const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY || '';`
    `const mapId = import.meta.env.VITE_GOOGLE_MAPS_MAP_ID || 'DEMO_MAP_ID';`

### 1.1 Existing Plain Node.js / Express Static Servers (No Frontend Bundler)

Use **only** for an existing unbundled Express server serving `public/`, or when
no bundler is explicitly requested (greenfield uses Vite + React, `CF5`). Store
client key as `GOOGLE_MAPS_CLIENT_KEY` in `.env` (keep `GOOGLE_MAPS_API_KEY`
server-only per §4 if proxying):

1.  `npm install @googlemaps/js-api-loader@^2`
2.  In ESM `server.js`, load `.env` conditionally (never `node --env-file=.env`
    in `start` — `.env` is excluded by `.gcloudignore`), serve loader `dist/`,
    and expose `/api/maps-config`:

    ```js
    import express from 'express';
    import path from 'node:path';
    import { fileURLToPath } from 'node:url';

    const __dirname = path.dirname(fileURLToPath(import.meta.url));
    try { process.loadEnvFile(path.join(__dirname, '.env')); }
    catch (err) { if (err?.code !== 'ENOENT') throw err; }

    const app = express();
    app.use('/vendor/js-api-loader', express.static(path.join(__dirname, 'node_modules/@googlemaps/js-api-loader/dist')));
    app.get('/api/maps-config', (_req, res) => res.json({
      apiKey: process.env.GOOGLE_MAPS_CLIENT_KEY || '',
      mapId: process.env.GOOGLE_MAPS_MAP_ID || 'DEMO_MAP_ID',
    }));
    ```

3.  In `public/index.html`, shim `process.env.NODE_ENV` (read by
    `dist/index.js`) and map the ESM entry before `app.js`:

    ```html
    <script>window.process = { env: { NODE_ENV: 'production' } };</script>
    <script type="importmap">{ "imports": { "@googlemaps/js-api-loader": "/vendor/js-api-loader/index.js" } }</script>
    <script type="module" src="/app.js"></script>
    ```

4.  In `public/app.js`, fetch `/api/maps-config`, show a visible error if empty,
    then call `setOptions` + `importLibrary`:

    ```js
    import { setOptions, importLibrary } from '@googlemaps/js-api-loader';
    const res = await fetch('/api/maps-config');
    const { apiKey, mapId } = res.ok ? await res.json() : {};
    if (!apiKey) {
      document.getElementById('map').textContent = 'Google Maps not configured (missing GOOGLE_MAPS_CLIENT_KEY).';
    } else {
      setOptions({ key: apiKey, v: 'weekly' });
      const { Map } = await importLibrary('maps');
      new Map(document.getElementById('map'), { center: { lat: 37.7749, lng: -122.4194 }, zoom: 12, mapId });
    }
    ```

5.  Deploy via `cloud-run-deploy` (`gcloud alpha run deploy`, resolved
    `--region`, never GA `gcloud run deploy`) with
    `--update-env-vars="GOOGLE_MAPS_CLIENT_KEY=<CLIENT_KEY_STRING>"` (preserves
    existing env vars like `GOOGLE_MAPS_API_KEY`).

--------------------------------------------------------------------------------

## 2. React: Interactive Map, Advanced Markers, and InfoWindow (Client Key)

Require explicit container height, `mapId={mapId}` with `<AdvancedMarker>`
(`CF9`), `internalUsageAttributionIds={['gmp_git_agentskills_v1']}`, and a
`role="alert"` banner for missing key / `gm_authFailure`. If also using JS
`new Map()`, alias
`import { Map as GoogleMap } from '@vis.gl/react-google-maps'`.

```tsx
import React, { useEffect, useState } from 'react';
import { APIProvider, Map, AdvancedMarker, Pin, InfoWindow } from '@vis.gl/react-google-maps';

export interface LocationItem { id: string; name: string; address: string; position: { lat: number; lng: number }; }

export function InteractiveMap({ locations }: { locations: LocationItem[] }) {
  const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY || '';
  const mapId = import.meta.env.VITE_GOOGLE_MAPS_MAP_ID || 'DEMO_MAP_ID';
  const [selected, setSelected] = useState<LocationItem | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);

  useEffect(() => {
    (window as unknown as { gm_authFailure?: () => void }).gm_authFailure = () =>
      setAuthError('Google Maps authentication failed (gm_authFailure). Check key restrictions and enabled services.');
  }, []);

  if (!apiKey || authError) {
    return <div role="alert">{authError ?? 'Missing VITE_GOOGLE_MAPS_API_KEY. Configure a restricted Client Key.'}</div>;
  }

  return (
    <APIProvider apiKey={apiKey}>
      <div style={{ width: '100%', height: '500px' }}>
        <Map
          defaultCenter={locations[0]?.position ?? { lat: 37.7749, lng: -122.4194 }}
          defaultZoom={13}
          mapId={mapId}
          internalUsageAttributionIds={['gmp_git_agentskills_v1']}
          gestureHandling="greedy"
          style={{ width: '100%', height: '100%' }}
        >
          {locations.map((loc) => (
            <AdvancedMarker key={loc.id} position={loc.position} title={loc.name} onClick={() => setSelected(loc)}>
              <Pin background="#1a73e8" glyphColor="#ffffff" borderColor="#0d47a1" />
            </AdvancedMarker>
          ))}
          {selected && (
            <InfoWindow position={selected.position} onCloseClick={() => setSelected(null)}>
              <div><h3>{selected.name}</h3><p>{selected.address}</p></div>
            </InfoWindow>
          )}
        </Map>
      </div>
    </APIProvider>
  );
}
```

--------------------------------------------------------------------------------

## 3. Vanilla JavaScript / TypeScript (`@googlemaps/js-api-loader` v2.0+, Client Key)

Install `@googlemaps/js-api-loader` + bundle (or §1.1 importmap; never inline
`<script>`). Use `setOptions` + `importLibrary` (never `new Loader().load()`)
and `PinElement` directly with `glyphText`/`glyphSrc` (never deprecated
`PinElement.element`/`glyph`, `CF7`):

```ts
import { setOptions, importLibrary } from '@googlemaps/js-api-loader';

export async function initGoogleMap(el: HTMLElement, apiKey: string, center = { lat: 37.7749, lng: -122.4194 }, mapId = 'DEMO_MAP_ID') {
  setOptions({ key: apiKey, v: 'weekly' });
  const { Map } = (await importLibrary('maps')) as google.maps.MapsLibrary;
  const { AdvancedMarkerElement, PinElement } = (await importLibrary('marker')) as google.maps.MarkerLibrary;
  if (!el.style.height) el.style.height = '500px';
  const map = new Map(el, { center, zoom: 13, mapId, internalUsageAttributionIds: ['gmp_git_agentskills_v1'] });
  const pin = new PinElement({ background: '#1a73e8', borderColor: '#0d47a1', glyphColor: '#ffffff', glyphText: 'A' });
  const marker = new AdvancedMarkerElement({ map, position: center, title: 'Center Marker', content: pin });
  return { map, marker };
}
```

--------------------------------------------------------------------------------

## 4. Backend Server-Side Proxy & React Handoff (Server Key)

Never call Web Service REST or OAuth-only (`routeoptimization.googleapis.com`)
APIs from browser `fetch` (`CF1`). Write **narrow, fixed-purpose** Express
routes in plain ESM `server.js` (never uncompiled `server.ts`) that hardcode
upstream URLs, bound inputs (`radius` ≤ 50,000 m, validated `placeId`), read
`process.env.GOOGLE_MAPS_API_KEY`, and set minimal `X-Goog-FieldMask` (never an
open pass-through proxy).

On Vite-only scaffolds needing Places, autocomplete, geocoding, or routing, you
**MUST** create `server.js`, add `"express"`,
`"server": "node server.js --port=3001"`, and `"start": "node server.js"` to
`./package.json`, add `server: { proxy: { '/api': 'http://127.0.0.1:3001' } }`
in `vite.config.ts`, and unlock the Starter Tier Server Key IP in the same pass
([starter_tier_demo_keys.md](starter_tier_demo_keys.md) Step 2).

### 4.1 Express Proxy (`server.js`): Places, Autocomplete, Details, Routes & REST APIs

```js
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import express from 'express';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
try { process.loadEnvFile?.(path.join(__dirname, '.env')); }
catch (err) { if (err?.code !== 'ENOENT') throw err; }

const app = express();
app.use(express.json({ limit: '10kb' }));

const TRAVEL_MODES = new Set(['DRIVE', 'WALK', 'BICYCLE', 'TRANSIT', 'TWO_WHEELER']);
const MODE_ALIAS = { DRIVING: 'DRIVE', WALKING: 'WALK', BICYCLING: 'BICYCLE' };
const PLACE_ID_RE = /^[A-Za-z0-9_-]{1,256}$/;
const LEGACY_STATUS = { INVALID_REQUEST: 400, REQUEST_DENIED: 403, NOT_FOUND: 404, DATA_NOT_AVAILABLE: 404, OVER_DAILY_LIMIT: 429, OVER_QUERY_LIMIT: 429 };

const toLatLng = (c) => {
  const latitude = c?.latitude ?? c?.lat, longitude = c?.longitude ?? c?.lng;
  return Number.isFinite(latitude) && Math.abs(latitude) <= 90 && Number.isFinite(longitude) && Math.abs(longitude) <= 180 ? { latitude, longitude } : null;
};
const toWaypoint = (w) => {
  if (typeof w === 'string' && w.trim() && w.length <= 300) return { address: w.trim() };
  const placeId = typeof w?.placeId === 'string' ? w.placeId.replace(/^places\//, '') : '';
  if (PLACE_ID_RE.test(placeId)) return { placeId };
  const latLng = toLatLng(w);
  return latLng ? { location: { latLng } } : null;
};

async function forwardMaps(res, { url, fieldMask, body }) {
  const apiKey = process.env.GOOGLE_MAPS_API_KEY;
  if (!apiKey) return res.status(500).json({ error: 'Missing GOOGLE_MAPS_API_KEY on server.' });
  try {
    const u = new URL(url);
    const isLegacy = u.hostname === 'maps.googleapis.com' && u.pathname.startsWith('/maps/api/');
    if (isLegacy) u.searchParams.set('key', apiKey);
    const resp = await fetch(u, {
      method: body ? 'POST' : 'GET',
      headers: { ...(!isLegacy ? { 'X-Goog-Api-Key': apiKey } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}), ...(fieldMask ? { 'X-Goog-FieldMask': fieldMask } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) return res.status(resp.status).json({ error: data?.error?.message ?? data?.error_message ?? 'Maps API error.' });
    if (isLegacy && typeof data?.status === 'string' && data.status !== 'OK' && data.status !== 'ZERO_RESULTS') {
      return res.status(LEGACY_STATUS[data.status] ?? 502).json({ error: data.error_message || `Maps API error (${data.status}).` });
    }
    return res.status(200).json(data);
  } catch { return res.status(502).json({ error: 'Failed to reach Google Maps API.' }); }
}

// Same forwardMaps pattern for Geocoding v4, Weather, Solar, Air Quality, Address Validation, and legacy ?key= APIs (Elevation).
app.get('/api/geocode', (req, res) => {
  const address = typeof req.query?.address === 'string' ? req.query.address.trim() : '';
  if (!address || address.length > 300) return res.status(400).json({ error: 'address (1-300 chars) required.' });
  const u = new URL('https://geocode.googleapis.com/v4/geocode/address');
  u.searchParams.set('address.addressLines', address);
  return forwardMaps(res, { url: u.toString(), fieldMask: 'results.placeId,results.formattedAddress,results.location,results.viewport' });
});

app.post('/api/places/search', (req, res) => {
  const textQuery = typeof req.body?.query === 'string' ? req.body.query.trim() : '';
  if (!textQuery || textQuery.length > 200) return res.status(400).json({ error: 'query (1-200 chars) required.' });
  const radius = Math.min(Math.max(Number(req.body?.radiusMeters) || 5000, 1), 50000);
  const center = toLatLng(req.body?.center);
  return forwardMaps(res, {
    url: 'https://places.googleapis.com/v1/places:searchText',
    fieldMask: 'places.id,places.displayName,places.formattedAddress,places.location',
    body: { textQuery, pageSize: 10, ...(center ? { locationBias: { circle: { center, radius } } } : {}) },
  });
});

app.post('/api/places/autocomplete', (req, res) => {
  const input = typeof req.body?.input === 'string' ? req.body.input.trim() : '';
  if (input.length < 2 || input.length > 200) return res.status(400).json({ error: 'input (2-200 chars) required.' });
  const sessionToken = typeof req.body?.sessionToken === 'string' && req.body.sessionToken.length <= 128 ? req.body.sessionToken : undefined;
  return forwardMaps(res, {
    url: 'https://places.googleapis.com/v1/places:autocomplete',
    fieldMask: 'suggestions.placePrediction.placeId,suggestions.placePrediction.text.text',
    body: { input, ...(sessionToken ? { sessionToken } : {}) },
  });
});

app.get('/api/places/:placeId', (req, res) => {
  const placeId = String(req.params.placeId).replace(/^places\//, '');
  if (!PLACE_ID_RE.test(placeId)) return res.status(400).json({ error: 'Invalid placeId.' });
  const u = new URL(`https://places.googleapis.com/v1/places/${encodeURIComponent(placeId)}`);
  if (typeof req.query.sessionToken === 'string' && req.query.sessionToken.length <= 128) u.searchParams.set('sessionToken', req.query.sessionToken);
  return forwardMaps(res, { url: u.toString(), fieldMask: 'id,displayName,formattedAddress,location,viewport' });
});

app.post('/api/routes', (req, res) => {
  const origin = toWaypoint(req.body?.origin), destination = toWaypoint(req.body?.destination);
  const raw = req.body?.travelMode === undefined ? 'DRIVE' : typeof req.body.travelMode === 'string' ? req.body.travelMode.toUpperCase() : '';
  const travelMode = MODE_ALIAS[raw] ?? raw;
  if (!origin || !destination || !TRAVEL_MODES.has(travelMode)) return res.status(400).json({ error: 'Valid origin, destination, and travelMode required.' });
  return forwardMaps(res, {
    url: 'https://routes.googleapis.com/directions/v2:computeRoutes',
    fieldMask: 'routes.distanceMeters,routes.duration,routes.polyline.encodedPolyline',
    body: { origin, destination, travelMode },
  });
});

const distDir = path.join(__dirname, 'dist');
app.use(express.static(distDir));
app.use((req, res, next) => req.method !== 'GET' || req.path.startsWith('/api/') ? next() : res.sendFile(path.join(distDir, 'index.html'), (err) => err && next()));

const portArg = process.argv.find((a) => a.startsWith('--port='))?.split('=')[1];
const port = Number(process.env.PORT || portArg) || 8080;
const host = process.env.K_SERVICE ? '0.0.0.0' : '127.0.0.1';
app.listen(port, host, () => console.log(`Listening on http://${host}:${port}`));
```

### 4.2 React Handoff: Proxied Places, Autocomplete Sessions & Encoded Polylines

Call relative `/api/...` from React (reuse `crypto.randomUUID()` `sessionToken`
across `/api/places/autocomplete` and `/api/places/:placeId`, resetting after
selection) and show `!resp.ok` `data.error` / network errors in `role="alert"`
(**never** fall back in `catch` to browser `useMapsLibrary('places'|'routes')`).
REST Places returns `displayName: { text }` (never render `place.displayName`
directly in React), `location: { latitude, longitude }` → `{ lat, lng }`, and
`viewport: { low, high }` → `{ south, west, north, east }` for `map.fitBounds`.
Decode `routes[0].polyline.encodedPolyline` via `useMapsLibrary('geometry')`:

```tsx
async function searchPlaces(query: string, center?: { lat: number; lng: number }): Promise<LocationItem[]> {
  const resp = await fetch('/api/places/search', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query, center }),
  });
  const data = await resp.json().catch(() => null);
  if (!resp.ok) throw new Error(data?.error || `Places error (${resp.status})`);
  return (data?.places ?? []).flatMap((p: { id: string; displayName?: { text?: string }; formattedAddress?: string; location?: { latitude: number; longitude: number } }) =>
    p.location ? [{ id: p.id, name: p.displayName?.text ?? 'Unnamed Place', address: p.formattedAddress ?? '', position: { lat: p.location.latitude, lng: p.location.longitude } }] : []
  );
}

// Autocomplete: reuse sessionTokenRef.current ??= crypto.randomUUID() across POST /api/places/autocomplete and GET /api/places/${id}?sessionToken=${token}, then set null.

const map = useMap();
const geometryLib = useMapsLibrary('geometry');
useEffect(() => {
  if (!map || !geometryLib || !encodedPolyline) return;
  const polyline = new google.maps.Polyline({ path: geometryLib.encoding.decodePath(encodedPolyline), map, strokeColor: '#1a73e8', strokeWeight: 5 });
  return () => polyline.setMap(null);
}, [map, geometryLib, encodedPolyline]);
```

### 4.3 OAuth 2.0 / ADC Backend Proxy (Route Optimization)

OAuth-only APIs reject `X-Goog-Api-Key` (`401`). Use `google-auth-library`:

```js
import express from 'express';
import { GoogleAuth } from 'google-auth-library';

const router = express.Router();
const auth = new GoogleAuth({ scopes: ['https://www.googleapis.com/auth/cloud-platform'] });

router.post('/api/optimize-tours', async (req, res) => {
  const projectId = process.env.GOOGLE_CLOUD_PROJECT;
  if (!projectId) return res.status(500).json({ error: 'Missing GOOGLE_CLOUD_PROJECT on server.' });
  const { token } = await (await auth.getClient()).getAccessToken();
  const r = await fetch(`https://routeoptimization.googleapis.com/v1/projects/${encodeURIComponent(projectId)}:optimizeTours`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}`, 'X-Goog-User-Project': projectId },
    body: JSON.stringify(req.body),
  });
  return res.status(r.status).json(await r.json());
});
```

--------------------------------------------------------------------------------

## 5. Single-Key Browser SDK Wrappers (Standalone Snippets or Explicit `[BYOP Mode]` Opt-In Only)

> **NEVER use in Starter Tier or default workspace apps (`./package.json`) — NOT
> EVEN IN `catch`:** Starter Tier Client Keys block Places, Routes, and
> Geocoding (`placewidgets.googleapis.com` covers Places UI Kit only); always
> use §4 `server.js`. Use below **only** for standalone snippets (no
> `./package.json`) or explicit single-key `[BYOP Mode]`. Always pass explicit
> non-empty `fields` (never legacy `Autocomplete`, `PlacesService`,
> `DirectionsService`, `DirectionsRenderer`):

```tsx
const placesLib = useMapsLibrary('places'); // inside <APIProvider>
const routesLib = useMapsLibrary('routes');
const map = useMap();
if (!placesLib || !routesLib || !map) return;

// 1. Places (New) Autocomplete + Details:
sessionTokenRef.current ??= new placesLib.AutocompleteSessionToken();
const { suggestions } = await placesLib.AutocompleteSuggestion.fetchAutocompleteSuggestions({ input: query.trim(), sessionToken: sessionTokenRef.current });
const place = suggestions[0]?.placePrediction?.toPlace();
if (place) {
  await place.fetchFields({ fields: ['displayName', 'formattedAddress', 'location', 'viewport'] });
  sessionTokenRef.current = new placesLib.AutocompleteSessionToken();
}
// (Or mount PlaceAutocompleteElement via useRef/useEffect on 'gmp-select' -> toPlace() -> fetchFields.)

// 2. Places (New) Text / Nearby Search (radius <= 50_000 m):
const clampedRadius = Math.min(Math.max(radiusMeters, 1), 50000);
const { places } = await placesLib.Place.searchByText({
  textQuery: query, fields: ['id', 'displayName', 'formattedAddress', 'location'],
  locationBias: { center, radius: clampedRadius }, isOpenNow: true, maxResultCount: 10,
});
const { places: nearby } = await placesLib.Place.searchNearby({
  fields: ['id', 'displayName', 'formattedAddress', 'location', 'regularOpeningHours'],
  locationRestriction: { center, radius: clampedRadius },
  includedTypes: ['cafe', 'restaurant'], // No isOpenNow on searchNearby; filter regularOpeningHours or use searchByText
  maxResultCount: 10,
});

// 3. Routes API (explicit fields + createPolylines, cleaned up in useEffect):
const { routes = [] } = await routesLib.Route.computeRoutes({
  origin, destination, travelMode: 'DRIVING', fields: ['path', 'distanceMeters', 'durationMillis', 'viewport'],
});
const polylines = routes[0]?.createPolylines() ?? [];
polylines.forEach((l) => l.setMap(map));
if (routes[0]?.viewport) map.fitBounds(routes[0].viewport);
// Cleanup: () => polylines.forEach((l) => l.setMap(null));
```
