/**
 * Antigravity ContextProviderService (`@stitch:` mention menu + pasted Stitch
 * URL pills + API key auth probe). Speaks ProtoJSON over the persistent
 * newline-delimited JSON-RPC 2.0 stdio transport.
 */
import {readFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

import {
  extractHttpOrigin,
  sanitizeResourceSegment,
  stripProjectsPrefix,
  stripScreenOrNodePrefix,
} from './stitch-cli-shared.mjs';

const CONTEXT_PROVIDER_CONTRACT_VERSION = 1;
const CONTEXT_PROVIDER_SEARCH_TIMEOUT_MS = 15_000;
const CONTEXT_PROVIDER_RESOLVE_TIMEOUT_MS = 10_000;
const CONTEXT_PROVIDER_NODE_LOOKUP_TIMEOUT_MS = 4_000;
const CONTEXT_PROVIDER_LIST_CACHE_TTL_MS = 30_000;
const CONTEXT_PROVIDER_PROJECT_CACHE_TTL_MS = 60_000;
const CONTEXT_PROVIDER_MAX_PROJECT_CACHE_ENTRIES = 64;
const CONTEXT_PROVIDER_MAX_PAGE_ITEMS = 25;
const CONTEXT_PROVIDER_OWNED_PAGE_SIZE = 100;
const CONTEXT_PROVIDER_SHARED_PAGE_SIZE = 50;
const DEFAULT_STITCH_WEB_ORIGIN = 'https://stitch.google.com';
const CONTEXT_LABEL_MAX_LENGTH = 80;

const STITCH_CONTEXT_URI_HOSTS = new Set([
  'stitch.withgoogle.com',
  'beta.stitch.withgoogle.com',
  'stitch-beta.withgoogle.com',
  'stitch.google.com',
  'beta.stitch.google.com',
  'stitch-beta.google.com',
]);

const CONTEXT_DATE_FORMATTER = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
  timeZone: 'UTC',
});

let cachedContextProviderIconDataUri;

function getContextProviderIconDataUri() {
  if (cachedContextProviderIconDataUri !== undefined) {
    return cachedContextProviderIconDataUri;
  }
  try {
    const logoPath = join(
      dirname(fileURLToPath(import.meta.url)),
      '..',
      'assets',
      'logo.svg',
    );
    const svg = readFileSync(logoPath, 'utf-8').trim();
    cachedContextProviderIconDataUri = svg
      ? `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
      : '';
  } catch {
    cachedContextProviderIconDataUri = '';
  }
  return cachedContextProviderIconDataUri;
}

function sanitizeContextLabel(value, maxLength = CONTEXT_LABEL_MAX_LENGTH) {
  if (value === null || value === undefined) return '';
  const cleaned = String(value)
    .replace(/[\u061C\u200B\u200E\u200F\u202A-\u202E\u2066-\u2069\uFEFF]+/g, '')
    .replace(/[\r\n\t\x00-\x1f\x7f-\x9f\u2028\u2029]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
  if (!cleaned) return '';
  if (cleaned.length <= maxLength) return cleaned;
  return cleaned.slice(0, maxLength).replace(/[\uD800-\uDBFF]$/, '').trimEnd();
}

function parseStitchContextUri(rawUri) {
  const trimmed = String(rawUri || '').trim();
  if (!trimmed || /[\s\x00-\x1f\x7f]/.test(trimmed)) return null;
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    return null;
  }
  if (parsed.protocol !== 'https:') return null;
  if (parsed.username || parsed.password) return null;
  if (parsed.port && parsed.port !== '443') return null;
  const host = parsed.hostname.toLowerCase();
  if (!STITCH_CONTEXT_URI_HOSTS.has(host)) return null;

  const normalizedPath = parsed.pathname.replace(/^\/u\/\d+(?=\/)/, '');
  const pathMatch =
    /^\/(projects|preview)\/([A-Za-z0-9._-]+)(?:\/nodes\/([A-Za-z0-9._,%-]+))?\/?$/.exec(
      normalizedPath,
    );
  if (!pathMatch) return null;

  const routeKind = pathMatch[1] === 'preview' ? 'preview' : 'project';
  const projectId = sanitizeResourceSegment(pathMatch[2]);
  if (!projectId) return null;

  const nodeIds = [];
  const seenNodes = new Set();
  const pushNodeId = (rawNode) => {
    const cleaned = stripScreenOrNodePrefix(String(rawNode || '').trim());
    if (!cleaned || seenNodes.has(cleaned)) return;
    seenNodes.add(cleaned);
    nodeIds.push(cleaned);
  };

  if (pathMatch[3]) {
    let decodedNodes = pathMatch[3];
    try {
      decodedNodes = decodeURIComponent(pathMatch[3]);
    } catch {
      // Keep raw segment if percent-encoding is malformed.
    }
    for (const seg of decodedNodes.split(',')) {
      pushNodeId(seg);
    }
  }

  for (const key of [
    'node-id',
    'nodeId',
    'node_id',
    'screenId',
    'screen-id',
  ]) {
    const val = parsed.searchParams.get(key);
    if (val) {
      for (const seg of val.split(',')) {
        pushNodeId(seg);
      }
    }
  }

  let threadId = '';
  for (const key of ['threadId', 'thread-id', 'thread_id']) {
    const val = sanitizeResourceSegment(
      String(parsed.searchParams.get(key) || '').trim(),
    );
    if (val) {
      threadId = val;
      break;
    }
  }

  return {
    uri: parsed.href,
    host,
    kind: routeKind,
    projectId,
    nodeIds,
    threadId,
  };
}

function extractOutcomeErrorMessage(outcome) {
  if (outcome?.error?.message) return String(outcome.error.message);
  if (outcome?.result?.isError) {
    const text = outcome.result.content?.find?.(
      (c) => c?.type === 'text' && typeof c.text === 'string',
    )?.text;
    if (text) return text.trim();
  }
  return 'Stitch request failed.';
}

function formatContextDeviceType(raw) {
  const upper = String(raw || '').trim().toUpperCase();
  if (upper === 'DESKTOP') return 'Desktop';
  if (upper === 'MOBILE') return 'Mobile';
  if (upper === 'TABLET') return 'Tablet';
  if (upper === 'AGNOSTIC') return 'Responsive';
  return '';
}

function formatContextNodeKind(rawType) {
  const upper = String(rawType || '').trim().toUpperCase();
  if (upper.includes('DESIGN_SYSTEM')) return 'Design system';
  if (upper.includes('SCREEN')) return 'Screen';
  if (upper.includes('HTML')) return 'HTML card';
  if (upper.includes('DOCUMENT') || upper.includes('DOC')) return 'Doc';
  if (upper.includes('IMAGE')) return 'Image';
  return 'Canvas node';
}

function parseDirectProjectQuery(rawQuery) {
  const trimmed = String(rawQuery || '').trim();
  if (!trimmed) return '';
  const prefixed = /^projects\/([A-Za-z0-9._-]+)$/i.exec(trimmed);
  if (prefixed) {
    return sanitizeResourceSegment(prefixed[1]);
  }
  if (/^\d{5,}$/.test(trimmed)) {
    return trimmed;
  }
  return '';
}

function parseContextPageOffset(rawPageToken) {
  const trimmed = String(rawPageToken || '').trim();
  if (!trimmed) return 0;
  const match = /^offset:(\d+)$/.exec(trimmed);
  if (!match) return 0;
  const parsed = Number.parseInt(match[1], 10);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : 0;
}

function awaitWithAbort(promise, signal) {
  if (!signal) return promise;
  if (signal.aborted) return Promise.resolve({aborted: true});
  return new Promise((resolvePromise, rejectPromise) => {
    const onAbort = () => resolvePromise({aborted: true});
    signal.addEventListener('abort', onAbort, {once: true});
    promise.then(
      (val) => {
        signal.removeEventListener('abort', onAbort);
        resolvePromise(val);
      },
      (err) => {
        signal.removeEventListener('abort', onAbort);
        rejectPromise(err);
      },
    );
  });
}

export function createContextProviderHandlers({
  callUpstreamMcp,
  extractStructuredPayload,
  resolveStitchMcpUrl,
  isTrustedStitchMcpUrl,
  resolveUpstreamAuthHeaders,
  apiKeyUnavailableCode,
  parseTimestampMs,
}) {
  let contextProjectListCache = null; // {fetchedAtMs, mcpUrl, entries}
  let pendingContextProjectListFetch = null; // {mcpUrl, promise}
  const contextProjectMetaCache = new Map(); // cacheKey -> {fetchedAtMs, project}

  function formatContextDate(rawIso) {
    const ms = parseTimestampMs(rawIso);
    if (!ms) return '';
    try {
      return CONTEXT_DATE_FORMATTER.format(new Date(ms));
    } catch {
      return '';
    }
  }

  function classifyContextFailure(outcome) {
    const errorMessage = extractOutcomeErrorMessage(outcome);
    const code = outcome?.error?.code;
    const httpStatus = outcome?.httpStatus;
    const isUntrustedUrl =
      outcome?.error?.data?.reason === 'UNTRUSTED_MCP_URL';
    const isAuth =
      !isUntrustedUrl &&
      (code === apiKeyUnavailableCode ||
        outcome?.error?.data?.reason === 'API_KEY_UNAVAILABLE' ||
        httpStatus === 401 ||
        /UNAUTHENTICATED|API.?KEY|invalid authentication credentials/i.test(
          errorMessage,
        ));
    if (isAuth) {
      return {
        errorMessage,
        failureKind: 'CONTEXT_FAILURE_KIND_UNAUTHENTICATED',
        userHelp:
          'Open the Stitch plugin Accounts tab and enter your Stitch API key (https://stitch.google.com/settings).',
      };
    }
    const isRateLimited =
      httpStatus === 429 ||
      /RESOURCE_EXHAUSTED|rate.?limit|quota exceeded/i.test(errorMessage);
    if (isRateLimited) {
      return {
        errorMessage,
        failureKind: 'CONTEXT_FAILURE_KIND_RATE_LIMITED',
        userHelp: 'Stitch is rate-limited right now. Try again in a moment.',
      };
    }
    const isNotFoundOrDenied =
      httpStatus === 404 ||
      /\bNOT_FOUND\b|project .* not found|\bPERMISSION_DENIED\b/i.test(
        errorMessage,
      );
    if (isNotFoundOrDenied) {
      return {
        errorMessage,
        failureKind: 'CONTEXT_FAILURE_KIND_UNSPECIFIED',
      };
    }
    return {
      errorMessage,
      failureKind: 'CONTEXT_FAILURE_KIND_UNAVAILABLE',
      userHelp:
        'Ensure Stitch is reachable and your Stitch API key is valid, then retry.',
    };
  }

  function buildContextProjectItem(
    proj,
    {webOrigin = DEFAULT_STITCH_WEB_ORIGIN, shared = false} = {},
  ) {
    const projectId = stripProjectsPrefix(
      proj?.name || proj?.projectId || proj?.project_id || '',
    );
    if (!projectId) return null;
    const title = sanitizeContextLabel(proj?.title) || `Project ${projectId}`;
    const deviceLabel = formatContextDeviceType(
      proj?.deviceType ?? proj?.device_type,
    );
    const updatedDate = formatContextDate(
      proj?.updateTime ?? proj?.update_time,
    );
    const parts = [];
    if (deviceLabel) parts.push(deviceLabel);
    if (shared) parts.push('Shared');
    if (updatedDate) parts.push(`Updated ${updatedDate}`);
    parts.push(`projects/${projectId}`);
    const iconUri = getContextProviderIconDataUri();
    return {
      uri: `${webOrigin}/projects/${encodeURIComponent(projectId)}`,
      label: title,
      description: parts.join(' · '),
      ...(iconUri ? {iconUri} : {}),
    };
  }

  function normalizeContextProjectRecord(proj, {shared = false} = {}) {
    if (!proj || typeof proj !== 'object') return null;
    const projectId = stripProjectsPrefix(
      proj.name || proj.projectId || proj.project_id || '',
    );
    if (!projectId) return null;
    const title = String(proj.title || '').trim();
    const deviceType = proj.deviceType ?? proj.device_type ?? '';
    const updateTime = proj.updateTime ?? proj.update_time ?? '';
    const updateMs = parseTimestampMs(updateTime);
    const searchText = [
      title,
      projectId,
      `projects/${projectId}`,
      formatContextDeviceType(deviceType),
      shared ? 'shared' : '',
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase();
    return {
      projectId,
      shared,
      updateMs,
      searchText,
      project: {
        name: `projects/${projectId}`,
        title,
        deviceType,
        updateTime,
      },
    };
  }

  async function fetchContextProjectEntries({signal} = {}) {
    if (signal?.aborted) {
      return {aborted: true};
    }
    const mcpUrl = resolveStitchMcpUrl(process.env);
    const now = Date.now();
    if (
      contextProjectListCache &&
      contextProjectListCache.mcpUrl === mcpUrl &&
      now - contextProjectListCache.fetchedAtMs <
        CONTEXT_PROVIDER_LIST_CACHE_TTL_MS
    ) {
      return {ok: true, entries: contextProjectListCache.entries};
    }

    let inFlight =
      pendingContextProjectListFetch &&
      pendingContextProjectListFetch.mcpUrl === mcpUrl
        ? pendingContextProjectListFetch
        : null;
    if (!inFlight) {
      const fetchPromise = (async () => {
        try {
          const [ownedOutcome, sharedOutcome] = await Promise.all([
            callUpstreamMcp(
              'tools/call',
              {
                name: 'project_list',
                arguments: {page_size: CONTEXT_PROVIDER_OWNED_PAGE_SIZE},
              },
              CONTEXT_PROVIDER_SEARCH_TIMEOUT_MS,
            ),
            callUpstreamMcp(
              'tools/call',
              {
                name: 'project_list',
                arguments: {
                  filter: 'view=shared',
                  page_size: CONTEXT_PROVIDER_SHARED_PAGE_SIZE,
                },
              },
              CONTEXT_PROVIDER_SEARCH_TIMEOUT_MS,
            ).catch(() => null),
          ]);

          if (ownedOutcome?.error || ownedOutcome?.result?.isError) {
            return {ok: false, failure: classifyContextFailure(ownedOutcome)};
          }

          const ownedPayload = extractStructuredPayload(ownedOutcome?.result);
          const sharedPayload =
            sharedOutcome &&
            !sharedOutcome.error &&
            !sharedOutcome.result?.isError
              ? extractStructuredPayload(sharedOutcome.result)
              : null;

          const byId = new Map();
          const ownedList = Array.isArray(ownedPayload?.projects)
            ? ownedPayload.projects
            : [];
          for (const proj of ownedList) {
            const entry = normalizeContextProjectRecord(proj, {shared: false});
            if (entry && !byId.has(entry.projectId)) {
              byId.set(entry.projectId, entry);
            }
          }
          const sharedList = Array.isArray(sharedPayload?.projects)
            ? sharedPayload.projects
            : [];
          for (const proj of sharedList) {
            const entry = normalizeContextProjectRecord(proj, {shared: true});
            if (entry && !byId.has(entry.projectId)) {
              byId.set(entry.projectId, entry);
            }
          }

          const entries = [...byId.values()].sort(
            (a, b) => b.updateMs - a.updateMs,
          );
          contextProjectListCache = {fetchedAtMs: Date.now(), mcpUrl, entries};
          return {ok: true, entries};
        } catch (err) {
          return {
            ok: false,
            failure: {
              errorMessage: err?.message || String(err),
              failureKind: 'CONTEXT_FAILURE_KIND_UNAVAILABLE',
              userHelp:
                'Ensure Stitch is reachable and your Stitch API key is valid, then retry.',
            },
          };
        }
      })();
      inFlight = {mcpUrl, promise: fetchPromise};
      pendingContextProjectListFetch = inFlight;
      fetchPromise.finally(() => {
        if (pendingContextProjectListFetch === inFlight) {
          pendingContextProjectListFetch = null;
        }
      });
    }

    const result = await awaitWithAbort(inFlight.promise, signal);
    if (signal?.aborted) {
      return {aborted: true};
    }
    return result;
  }

  async function fetchContextProjectMetadata(
    projectId,
    {timeoutMs = CONTEXT_PROVIDER_RESOLVE_TIMEOUT_MS, signal} = {},
  ) {
    const effectiveMcpUrl = resolveStitchMcpUrl(process.env);
    const cacheKey = `${effectiveMcpUrl}::${projectId}`;
    const cached = contextProjectMetaCache.get(cacheKey);
    if (
      cached &&
      Date.now() - cached.fetchedAtMs < CONTEXT_PROVIDER_PROJECT_CACHE_TTL_MS
    ) {
      return {ok: true, project: cached.project};
    }

    const outcome = await callUpstreamMcp(
      'tools/call',
      {
        name: 'project_get',
        arguments: {name: `projects/${projectId}`},
      },
      timeoutMs,
      signal,
    );
    if (signal?.aborted) {
      return {aborted: true};
    }
    if (outcome?.error || outcome?.result?.isError) {
      return {ok: false, failure: classifyContextFailure(outcome)};
    }
    const payload = extractStructuredPayload(outcome?.result);
    if (!payload || typeof payload !== 'object') {
      return {
        ok: false,
        failure: {
          errorMessage: `Stitch project projects/${projectId} returned an empty response.`,
          failureKind: 'CONTEXT_FAILURE_KIND_UNAVAILABLE',
        },
      };
    }
    const project =
      payload.project && typeof payload.project === 'object'
        ? payload.project
        : payload;
    if (
      contextProjectMetaCache.size >= CONTEXT_PROVIDER_MAX_PROJECT_CACHE_ENTRIES
    ) {
      const oldestKey = contextProjectMetaCache.keys().next().value;
      if (oldestKey !== undefined) contextProjectMetaCache.delete(oldestKey);
    }
    contextProjectMetaCache.set(cacheKey, {fetchedAtMs: Date.now(), project});
    return {ok: true, project};
  }

  async function handleProbe(params = {}) {
    const minVer = Number(
      params?.minVersion ?? CONTEXT_PROVIDER_CONTRACT_VERSION,
    );
    const maxVer = Number(
      params?.maxVersion ?? CONTEXT_PROVIDER_CONTRACT_VERSION,
    );
    if (
      Number.isFinite(minVer) &&
      CONTEXT_PROVIDER_CONTRACT_VERSION < minVer
    ) {
      return {
        contractVersion: CONTEXT_PROVIDER_CONTRACT_VERSION,
        status: 'PROBE_STATUS_PLUGIN_VERSION_TOO_LOW',
        statusMessage: 'Please update the Stitch plugin.',
      };
    }
    if (
      Number.isFinite(maxVer) &&
      maxVer > 0 &&
      CONTEXT_PROVIDER_CONTRACT_VERSION > maxVer
    ) {
      return {
        contractVersion: CONTEXT_PROVIDER_CONTRACT_VERSION,
        status: 'PROBE_STATUS_APPLICATION_VERSION_TOO_LOW',
        statusMessage: 'Please update Antigravity.',
      };
    }
    const mcpUrl = resolveStitchMcpUrl(process.env);
    if (!isTrustedStitchMcpUrl(mcpUrl)) {
      return {
        contractVersion: CONTEXT_PROVIDER_CONTRACT_VERSION,
        status: 'PROBE_STATUS_ERROR',
        statusMessage: `Untrusted STITCH_MCP_URL origin ${extractHttpOrigin(mcpUrl) || '(invalid)'}.`,
      };
    }
    if (!resolveUpstreamAuthHeaders(process.env)) {
      return {
        contractVersion: CONTEXT_PROVIDER_CONTRACT_VERSION,
        status: 'PROBE_STATUS_UNAUTHENTICATED',
        statusMessage: 'Stitch API key is not configured.',
        userHelp:
          'Open the Stitch plugin Accounts tab and enter your Stitch API key (https://stitch.google.com/settings).',
      };
    }
    return {
      contractVersion: CONTEXT_PROVIDER_CONTRACT_VERSION,
      status: 'PROBE_STATUS_OK',
    };
  }

  async function handleSearch(params = {}, {signal} = {}) {
    const rawQuery = typeof params?.query === 'string' ? params.query.trim() : '';
    const pageOffset = parseContextPageOffset(params?.pageToken);
    const tokens = rawQuery
      .toLowerCase()
      .split(/\s+/)
      .filter(Boolean);

    const listResult = await fetchContextProjectEntries({signal});
    if (listResult.aborted || signal?.aborted) {
      return {aborted: true};
    }
    if (!listResult.ok) {
      return {
        ok: false,
        ...listResult.failure,
      };
    }

    let matched = listResult.entries;
    if (tokens.length > 0) {
      matched = listResult.entries.filter((entry) =>
        tokens.every((tok) => entry.searchText.includes(tok)),
      );
    }

    const directProjectId = parseDirectProjectQuery(rawQuery);
    if (
      directProjectId &&
      pageOffset === 0 &&
      !matched.some((entry) => entry.projectId === directProjectId)
    ) {
      const directRes = await fetchContextProjectMetadata(directProjectId, {
        timeoutMs: CONTEXT_PROVIDER_RESOLVE_TIMEOUT_MS,
        signal,
      });
      if (directRes.aborted || signal?.aborted) {
        return {aborted: true};
      }
      if (directRes.ok) {
        const directEntry = normalizeContextProjectRecord(directRes.project, {
          shared: false,
        });
        if (directEntry) {
          matched = [directEntry, ...matched];
        }
      } else if (
        matched.length === 0 &&
        directRes.failure?.failureKind &&
        directRes.failure.failureKind !== 'CONTEXT_FAILURE_KIND_UNSPECIFIED'
      ) {
        return {
          ok: false,
          ...directRes.failure,
        };
      }
    }

    const pageEntries = matched.slice(
      pageOffset,
      pageOffset + CONTEXT_PROVIDER_MAX_PAGE_ITEMS,
    );
    const items = pageEntries
      .map((entry) =>
        buildContextProjectItem(entry.project, {
          webOrigin: DEFAULT_STITCH_WEB_ORIGIN,
          shared: entry.shared,
        }),
      )
      .filter(Boolean);
    const hasMore =
      pageOffset + CONTEXT_PROVIDER_MAX_PAGE_ITEMS < matched.length;
    return {
      ok: true,
      items,
      cacheTtlSeconds: 30,
      ...(hasMore
        ? {
            nextPageToken: `offset:${pageOffset + CONTEXT_PROVIDER_MAX_PAGE_ITEMS}`,
          }
        : {}),
    };
  }

  async function handleResolveUri(params = {}, {signal} = {}) {
    const rawUri = typeof params?.uri === 'string' ? params.uri.trim() : '';
    const parsed = parseStitchContextUri(rawUri);
    if (!parsed) {
      return {
        ok: false,
        errorMessage: `Unsupported Stitch URL: ${rawUri}`,
        failureKind: 'CONTEXT_FAILURE_KIND_UNSPECIFIED',
      };
    }

    const projPromise = fetchContextProjectMetadata(parsed.projectId, {
      timeoutMs: CONTEXT_PROVIDER_RESOLVE_TIMEOUT_MS,
      signal,
    });
    const nodePromise =
      parsed.nodeIds.length === 1
        ? callUpstreamMcp(
            'tools/call',
            {
              name: 'canvas_show',
              arguments: {
                project_id: `projects/${parsed.projectId}`,
                node_id: parsed.nodeIds[0],
              },
            },
            CONTEXT_PROVIDER_NODE_LOOKUP_TIMEOUT_MS,
            signal,
          ).catch(() => null)
        : Promise.resolve(null);

    const projRes = await projPromise;
    if (projRes.aborted || signal?.aborted) {
      return {aborted: true};
    }
    if (!projRes.ok) {
      return {
        ok: false,
        ...projRes.failure,
      };
    }

    const project = projRes.project;
    const projectTitle =
      sanitizeContextLabel(project?.title) || `Project ${parsed.projectId}`;
    const deviceLabel = formatContextDeviceType(
      project?.deviceType ?? project?.device_type,
    );
    const updatedDate = formatContextDate(
      project?.updateTime ?? project?.update_time,
    );

    let nodeTitle = '';
    let nodeKind = '';
    if (parsed.nodeIds.length === 1) {
      try {
        const nodeOutcome = await nodePromise;
        if (signal?.aborted) {
          return {aborted: true};
        }
        if (
          nodeOutcome &&
          !nodeOutcome.error &&
          !nodeOutcome.result?.isError
        ) {
          const nodePayload = extractStructuredPayload(nodeOutcome.result);
          const node =
            nodePayload?.canvasNode ?? nodePayload?.canvas_node ?? nodePayload;
          if (node && typeof node === 'object') {
            nodeTitle = sanitizeContextLabel(
              node.title || node.metadata?.title || node.displayName || '',
            );
            nodeKind = formatContextNodeKind(
              node.sourceType ?? node.source_type ?? node.type,
            );
          }
        }
      } catch {
        // Best-effort node lookup; fall back to project metadata if slow or unavailable.
      }
    }

    let label = projectTitle;
    const descParts = [];
    if (parsed.nodeIds.length === 1) {
      label = `${projectTitle} / ${nodeTitle || parsed.nodeIds[0]}`;
      descParts.push(nodeKind || 'Canvas node');
      descParts.push(projectTitle);
    } else if (parsed.nodeIds.length > 1) {
      label = `${projectTitle} (${parsed.nodeIds.length} nodes)`;
      descParts.push(`${parsed.nodeIds.length} focused nodes`);
      if (deviceLabel) descParts.push(deviceLabel);
    } else {
      if (parsed.kind === 'preview') descParts.push('Preview');
      if (deviceLabel) descParts.push(deviceLabel);
      if (updatedDate) descParts.push(`Updated ${updatedDate}`);
    }
    if (parsed.threadId) {
      descParts.push('Comment thread');
    }
    descParts.push(`projects/${parsed.projectId}`);
    const iconUri = getContextProviderIconDataUri();

    return {
      ok: true,
      item: {
        uri: parsed.uri,
        label,
        description: descParts.join(' · '),
        ...(iconUri ? {iconUri} : {}),
      },
    };
  }

  return {handleProbe, handleSearch, handleResolveUri};
}
