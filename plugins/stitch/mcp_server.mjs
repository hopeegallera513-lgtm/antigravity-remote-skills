/**
 * Native SEP-1865 MCP App stdio bridge for the Stitch Antigravity plugin.
 *
 * Proxies `/mcp/v2` tools and the `ui://stitch.googleapis.com/project-viewer`
 * MCP App resource from `https://stitch.googleapis.com/mcp/v2` while adding
 * Antigravity's `_meta["com.google.antigravity/ui"]`:
 * - inline-only `project_preview` (no `aux_pane`/`global` entrypoints) for
 *   chromeless inline Focus Mode previews (1-8 canvas nodes) in chat,
 * - `aux_pane` + `global` entrypoints on `project_open` (plus one-shot
 *   inline-to-side-pane handoff for `toggle-aux-pane`), and
 * - a `file` entrypoint (`extensions: [".stitch"]`) on app-only
 *   `project_open_file` so `.stitch` Artifact files render as Artifact Cards
 *   in chat, open in Antigravity's Artifacts UI with separate tabs per project,
 *   and attach context pills via `ui/update-model-context` ("Add to Chat").
 *
 * Upstream calls authenticate with `X-Goog-Api-Key` (`STITCH_API_KEY`, injected
 * from `auth.json` via the plugin Accounts tab) or an optional
 * `STITCH_ACCESS_TOKEN` Bearer token fallback.
 */
import {existsSync, readFileSync, statSync} from 'node:fs';
import {createInterface} from 'node:readline';

import {createContextProviderHandlers} from './scripts/context-provider.mjs';

import {
  extractHttpOrigin,
  isResolvedCredential,
  isTrustedStitchApiUrl,
  resolveSyncFilePath,
  sanitizeResourceSegment,
  stripProjectsPrefix,
  stripScreenOrNodePrefix,
} from './scripts/stitch-cli-shared.mjs';

const PROTOCOL_VERSION = '2025-06-18';
const PROJECT_VIEWER_URI = 'ui://stitch.googleapis.com/project-viewer';
const STITCH_PROJECT_FILE_URI_RE =
  /^stitch:\/\/projects\/(?!\.\.?\/)[^/?#]+\/files\/.+$/;
const V1_DOWNLOAD_FILE_NAME_RE =
  /^projects\/(?!\.\.?\/)[A-Za-z0-9._-]+\/files\/(?!\.\.?$)[A-Za-z0-9._-]+$/;
const V1_PROJECT_ID_RE = /^(?:projects\/)?(?!\.\.?$)[A-Za-z0-9._-]+$/;
const MCP_APP_MIME_TYPE = 'text/html;profile=mcp-app';
const DEFAULT_STITCH_MCP_URL = 'https://stitch.googleapis.com/mcp/v2';
const UPSTREAM_TIMEOUT_MS = 290_000;
const DEFAULT_TURN_POLL_INTERVAL_MS = 3_000;
// Leave 60s headroom below mcp_config.json's timeoutSeconds (900) so the
// recovery message ("Do not resend") is emitted before Antigravity cancels CallTool.
const DEFAULT_TURN_POLL_TIMEOUT_MS = 840_000;
const TURN_POLL_RPC_TIMEOUT_MS = 30_000;
const MAX_CONSECUTIVE_TURN_POLL_ERRORS = 5;
const MAX_IDLE_MESSAGE_GRACE_POLLS = 2;
const MAX_STDIO_FRAME_BYTES = 15_500_000;
const MAX_FOCUS_NODE_IDS = 8;
const DEFAULT_AUX_PANE_HANDOFF_TTL_MS = 5_000;
const STITCH_WEB_ORIGIN = 'https://stitch.google.com';

function resolvePositiveIntEnv(name, fallback) {
  const raw = Number.parseInt(String(process.env[name] || ''), 10);
  return Number.isFinite(raw) && raw > 0 ? raw : fallback;
}

const API_KEY_UNAVAILABLE_CODE = -32001;

/**
 * Only send Stitch credentials to `https://stitch.googleapis.com`, never to
 * arbitrary or plaintext origins.
 */
function isTrustedStitchMcpUrl(rawUrl) {
  return isTrustedStitchApiUrl(rawUrl);
}

function resolveStitchMcpUrl(env = process.env) {
  return String(env.STITCH_MCP_URL || '').trim() || DEFAULT_STITCH_MCP_URL;
}

function resolveUpstreamAuthHeaders(env = process.env) {
  const apiKey = String(env.STITCH_API_KEY || '').trim();
  if (isResolvedCredential(apiKey)) {
    return {'X-Goog-Api-Key': apiKey};
  }
  const accessToken = String(env.STITCH_ACCESS_TOKEN || '').trim();
  if (isResolvedCredential(accessToken)) {
    return {'Authorization': `Bearer ${accessToken}`};
  }
  return null;
}

function buildApiKeyUnavailableError() {
  return {
    code: API_KEY_UNAVAILABLE_CODE,
    message:
      'Stitch API key is not configured. Open the Stitch plugin Accounts tab in Antigravity and enter your Stitch API key (or set the STITCH_API_KEY environment variable). You can create a key at https://stitch.google.com/settings.',
    data: {reason: 'API_KEY_UNAVAILABLE'},
  };
}

let upstreamSeq = 1;

function isJsonRpcResponseObject(obj) {
  return (
    Boolean(obj) &&
    typeof obj === 'object' &&
    !Array.isArray(obj) &&
    ('result' in obj || 'error' in obj)
  );
}

function buildRequestAbortSignal(timeoutMs, externalSignal) {
  const timeoutSignal = AbortSignal.timeout(timeoutMs);
  return externalSignal
    ? AbortSignal.any([timeoutSignal, externalSignal])
    : timeoutSignal;
}

async function postUpstream(
  method,
  params,
  {mcpUrl, authHeaders},
  timeoutMs = UPSTREAM_TIMEOUT_MS,
  externalSignal = null,
) {
  const headers = {
    'Content-Type': 'application/json',
    'Accept': 'application/json, text/event-stream',
    ...authHeaders,
  };

  const reqId = upstreamSeq++;
  const signal = buildRequestAbortSignal(timeoutMs, externalSignal);
  const resp = await fetch(mcpUrl, {
    method: 'POST',
    headers,
    redirect: 'manual',
    body: JSON.stringify({
      jsonrpc: '2.0',
      id: reqId,
      method,
      params: params ?? {},
    }),
    signal,
  });

  if (
    resp.type === 'opaqueredirect' ||
    (resp.status >= 300 && resp.status < 400)
  ) {
    return {
      httpStatus: resp.status,
      error: {
        code: -32000,
        message: `Stitch MCP refused HTTP ${resp.status} redirect to prevent credential leakage.`,
      },
    };
  }

  const text = await resp.text();
  if (!resp.ok) {
    return {
      httpStatus: resp.status,
      error: {
        code: -32000,
        message: `Stitch MCP HTTP ${resp.status}: ${text.slice(0, 500) || resp.statusText}`,
      },
    };
  }

  let parsed = null;
  const trimmed = text.trim();
  if (trimmed.startsWith('{')) {
    try {
      const obj = JSON.parse(trimmed);
      if (isJsonRpcResponseObject(obj)) {
        parsed = obj;
      }
    } catch {
      parsed = null;
    }
  } else {
    for (const line of trimmed.split(/\r?\n/)) {
      if (!line.startsWith('data:')) continue;
      const dataStr = line.slice(5).trim();
      if (!dataStr.startsWith('{')) continue;
      try {
        const obj = JSON.parse(dataStr);
        // Ignore SSE JSON-RPC notifications (`notifications/...`) that carry
        // neither `result` nor `error`, and prefer matching `reqId`.
        if (isJsonRpcResponseObject(obj)) {
          parsed = obj;
          if (obj.id === reqId) {
            break;
          }
        }
      } catch {
        // Ignore malformed SSE lines and continue scanning remaining frames.
      }
    }
  }

  if (!isJsonRpcResponseObject(parsed)) {
    return {
      error: {
        code: -32603,
        message: 'Stitch MCP returned an empty or non-JSON-RPC response.',
      },
    };
  }
  if (parsed.error) {
    return {error: parsed.error};
  }
  return {result: parsed.result};
}

async function callUpstreamMcp(
  method,
  params,
  timeoutMs = UPSTREAM_TIMEOUT_MS,
  signal = null,
  mcpUrlOverride = '',
) {
  const mcpUrl = mcpUrlOverride || resolveStitchMcpUrl(process.env);
  if (!isTrustedStitchMcpUrl(mcpUrl)) {
    return {
      error: {
        code: API_KEY_UNAVAILABLE_CODE,
        message: `Refusing to send Stitch credentials to untrusted STITCH_MCP_URL origin ${extractHttpOrigin(mcpUrl) || '(invalid)'}. Use https://stitch.googleapis.com/mcp/v2.`,
        data: {reason: 'UNTRUSTED_MCP_URL'},
      },
    };
  }
  const authHeaders = resolveUpstreamAuthHeaders(process.env);
  if (!authHeaders) {
    return {error: buildApiKeyUnavailableError()};
  }
  try {
    return await postUpstream(
      method,
      params,
      {mcpUrl, authHeaders},
      timeoutMs,
      signal,
    );
  } catch (err) {
    return {
      error: {
        code: -32603,
        message: `Stitch MCP request failed (${method}): ${err?.message || err}`,
      },
    };
  }
}

const PROJECT_PREVIEW_TOOL = {
  name: 'project_preview',
  title: 'Stitch Preview',
  description:
    'Renders an interactive inline Stitch Focus Mode preview (1-8 canvas nodes via node_ids or node_id) or inline project canvas directly in the chat stream without opening the side-pane artifact viewer. Includes an inline Open button to expand into the side pane.',
  inputSchema: {
    type: 'object',
    properties: {
      project_id: {
        type: 'string',
        description:
          'Stitch project ID or resource name (e.g. "17170591354845730623" or "projects/17170591354845730623").',
      },
      node_ids: {
        type: 'array',
        items: {type: 'string'},
        maxItems: MAX_FOCUS_NODE_IDS,
        description:
          'Optional list of 1-8 canvas node IDs or resource names to focus side-by-side in inline Focus Mode. Omit to preview the full project canvas.',
      },
      node_id: {
        type: 'string',
        description:
          'Optional single canvas node ID, resource name, or comma-separated list of node IDs to focus in inline Focus Mode.',
      },
      screen_id: {
        type: 'string',
        description: 'Deprecated alias for node_id.',
      },
    },
    required: ['project_id'],
    additionalProperties: false,
  },
  annotations: {
    readOnlyHint: true,
    destructiveHint: false,
    idempotentHint: true,
    openWorldHint: false,
  },
  _meta: {
    ui: {
      resourceUri: PROJECT_VIEWER_URI,
      visibility: ['model', 'app'],
    },
  },
};

const PROJECT_OPEN_HOST_NOTE =
  ' Omit project_id to show the project picker. Prefer project_preview for inline Focus Mode previews in chat, reserve project_open for explicit side-pane or project-picker requests, and use .stitch artifacts when a side-pane artifact card is requested.';

const FALLBACK_PROJECT_OPEN_TOOL = {
  name: 'project_open',
  title: 'Stitch',
  description:
    'Opens the interactive Stitch side-pane viewer for a Stitch project (and optionally focuses 1-8 canvas nodes via node_ids or node_id), or shows the project picker when project_id is omitted. Prefer project_preview for inline Focus Mode previews in chat, reserve project_open for explicit side-pane or project-picker requests, and use .stitch artifacts when a side-pane artifact card is requested.',
  inputSchema: {
    type: 'object',
    properties: {
      project_id: {
        type: 'string',
        description:
          'Optional Stitch project ID or resource name (e.g. "17170591354845730623" or "projects/17170591354845730623"). Omit to show the project picker.',
      },
      node_ids: {
        type: 'array',
        items: {type: 'string'},
        maxItems: MAX_FOCUS_NODE_IDS,
        description:
          'Optional list of 1-8 canvas node IDs or resource names to focus side-by-side on the canvas.',
      },
      node_id: {
        type: 'string',
        description:
          'Optional single canvas node ID, resource name, or comma-separated list of node IDs to focus on the canvas.',
      },
      screen_id: {
        type: 'string',
        description: 'Deprecated alias for node_id.',
      },
    },
    additionalProperties: false,
  },
  annotations: {
    readOnlyHint: true,
    destructiveHint: false,
    idempotentHint: true,
    openWorldHint: false,
  },
  _meta: {
    ui: {
      resourceUri: PROJECT_VIEWER_URI,
      visibility: ['model', 'app'],
    },
    'com.google.antigravity/ui': {
      entrypoints: [
        {type: 'aux_pane', title: 'Stitch'},
        {type: 'global', title: 'Stitch'},
      ],
    },
  },
};

function patchProjectOpenTool(upstreamTool) {
  if (!upstreamTool || typeof upstreamTool !== 'object') {
    return FALLBACK_PROJECT_OPEN_TOOL;
  }
  const existingMeta =
    upstreamTool._meta && typeof upstreamTool._meta === 'object'
      ? {...upstreamTool._meta}
      : {};
  delete existingMeta['ui/resourceUri'];
  const existingUi =
    existingMeta.ui && typeof existingMeta.ui === 'object'
      ? {...existingMeta.ui}
      : {};

  let inputSchema = FALLBACK_PROJECT_OPEN_TOOL.inputSchema;
  if (
    upstreamTool.inputSchema &&
    typeof upstreamTool.inputSchema === 'object'
  ) {
    inputSchema = {...upstreamTool.inputSchema};
    if (Array.isArray(inputSchema.required)) {
      const nextRequired = inputSchema.required.filter(
        (key) => key !== 'project_id' && key !== 'projectId',
      );
      if (nextRequired.length > 0) {
        inputSchema.required = nextRequired;
      } else {
        delete inputSchema.required;
      }
    }
  }

  const baseDesc =
    typeof upstreamTool.description === 'string'
      ? upstreamTool.description.trim()
      : '';
  const description = baseDesc
    ? baseDesc.includes('project_preview')
      ? baseDesc
      : `${baseDesc}${PROJECT_OPEN_HOST_NOTE}`
    : FALLBACK_PROJECT_OPEN_TOOL.description;

  return {
    ...upstreamTool,
    name: 'project_open',
    title: FALLBACK_PROJECT_OPEN_TOOL.title,
    description,
    inputSchema,
    annotations:
      upstreamTool.annotations && typeof upstreamTool.annotations === 'object'
        ? upstreamTool.annotations
        : FALLBACK_PROJECT_OPEN_TOOL.annotations,
    _meta: {
      ...existingMeta,
      ui: {
        ...existingUi,
        resourceUri: PROJECT_VIEWER_URI,
        visibility: ['model', 'app'],
      },
      'com.google.antigravity/ui':
        FALLBACK_PROJECT_OPEN_TOOL._meta['com.google.antigravity/ui'],
    },
  };
}

// Hosts never offer tools with a `file` entrypoint to the model (only the host
// can mint the opaque file URI), so `.stitch` files get their own app-only tool
// instead of sharing `project_open`.
const PROJECT_OPEN_FILE_TOOL = {
  name: 'project_open_file',
  title: 'Stitch',
  description:
    'Opens a `.stitch` file in the Stitch viewer. Called by the host with an opaque file URI that the viewer reads via `resources/read`.',
  inputSchema: {
    type: 'object',
    properties: {
      file: {
        type: 'object',
        properties: {
          name: {type: 'string'},
          resourceUri: {type: 'string'},
        },
        required: ['name', 'resourceUri'],
      },
    },
    required: ['file'],
  },
  annotations: {
    readOnlyHint: true,
    destructiveHint: false,
    idempotentHint: true,
    openWorldHint: false,
  },
  _meta: {
    ui: {
      resourceUri: PROJECT_VIEWER_URI,
      visibility: ['app'],
    },
    'com.google.antigravity/ui': {
      entrypoints: [
        {type: 'file', title: 'Stitch', extensions: ['.stitch']},
      ],
    },
  },
};

const CANVAS_PUNCTUAL_POLL_TOOL = {
  name: 'canvas_punctual_poll',
  title: 'Poll Stitch Canvas Real-Time Events',
  description:
    'App-only real-time event buffer for an open Stitch viewer. Streams incremental DATA_CHANGE events into RealTimeCanvasTransport without exposing credentials to the iframe.',
  inputSchema: {
    type: 'object',
    properties: {
      project_id: {
        type: 'string',
        description: 'Stitch project ID or resource name.',
      },
      since_seq: {
        type: 'number',
        description: 'Last Punctual event sequence number observed by the viewer.',
      },
      hidden: {
        type: 'boolean',
        description: 'Whether the viewer tab or pane is currently hidden.',
      },
    },
    required: ['project_id'],
    additionalProperties: false,
  },
  annotations: {
    readOnlyHint: true,
    destructiveHint: false,
    idempotentHint: true,
    openWorldHint: false,
  },
  _meta: {
    ui: {
      visibility: ['app'],
    },
  },
};

const V1_READ_BRIDGE_TOOLS = [
  {
    name: 'download_file',
    title: 'Download Stitch Project File (V1 Bridge)',
    description:
      'App-only bridge routing legacy V1 project thumbnail downloads to the sibling /mcp/v1 endpoint when /mcp/v2 omits download_file.',
    inputSchema: {
      type: 'object',
      properties: {
        name: {
          type: 'string',
          description:
            'File resource name (projects/<id>/files/<id>) returned by Stitch project metadata.',
        },
      },
      required: ['name'],
      additionalProperties: false,
    },
    annotations: {
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: false,
    },
    _meta: {
      ui: {
        visibility: ['app'],
      },
    },
  },
  {
    name: 'list_screens',
    title: 'List Stitch Screens (V1 Bridge)',
    description:
      'App-only read-only bridge routing legacy V1 screen listing to the sibling /mcp/v1 endpoint when /mcp/v2 omits list_screens.',
    inputSchema: {
      type: 'object',
      properties: {
        project_id: {
          type: 'string',
          description: 'Bare project ID or projects/<id> resource name.',
        },
      },
      required: ['project_id'],
      additionalProperties: false,
    },
    annotations: {
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: false,
    },
    _meta: {
      ui: {
        visibility: ['app'],
      },
    },
  },
  {
    name: 'list_design_systems',
    title: 'List Stitch Design Systems (V1 Bridge)',
    description:
      'App-only read-only bridge routing legacy V1 design system listing to the sibling /mcp/v1 endpoint when /mcp/v2 omits list_design_systems.',
    inputSchema: {
      type: 'object',
      properties: {
        project_id: {
          type: 'string',
          description: 'Bare project ID or projects/<id> resource name.',
        },
      },
      required: ['project_id'],
      additionalProperties: false,
    },
    annotations: {
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: false,
    },
    _meta: {
      ui: {
        visibility: ['app'],
      },
    },
  },
];

const V1_READ_BRIDGE_TOOL_NAMES = new Set(
  V1_READ_BRIDGE_TOOLS.map((tool) => tool.name),
);

// Destructive tools strictly scoped to `['model']` regardless of upstream
// metadata so only the model (with user confirmation) can invoke them, never the
// embedded iframe.
const MODEL_ONLY_TOOLS = new Set(['project_delete']);

// Temporary N-1 rollout bridge until the upstream MCP server adds `"app"`
// visibility for `project_create` in prod (for the project picker's "New
// project" button). Remove once the upstream config rollout is in prod.
const FORCE_APP_VISIBLE_TOOLS = new Set(['project_create']);

function parseUpstreamVisibility(tool) {
  const raw = tool?._meta?.ui?.visibility;
  if (!Array.isArray(raw) || raw.length === 0) return null;
  const hasModel = raw.includes('model');
  const hasApp = raw.includes('app');
  if (!hasModel && !hasApp) return null;
  if (hasModel && hasApp) return ['model', 'app'];
  return hasApp ? ['app'] : ['model'];
}

function resolveUpstreamToolVisibility(tool) {
  if (MODEL_ONLY_TOOLS.has(tool.name)) {
    return ['model'];
  }
  const upstream = parseUpstreamVisibility(tool) ?? ['model'];
  if (FORCE_APP_VISIBLE_TOOLS.has(tool.name) && !upstream.includes('app')) {
    return upstream.includes('model') ? ['model', 'app'] : ['app'];
  }
  return upstream;
}

function extractProjectId(obj) {
  if (!obj || typeof obj !== 'object') return '';
  const candidate =
    obj.project_id ?? obj.projectId ?? obj.parent ?? obj.project ?? '';
  if (typeof candidate === 'string' && candidate.trim()) {
    return stripProjectsPrefix(candidate);
  }
  const resourceNames = [
    obj.name,
    obj.canvasNode?.name,
    obj.canvas_node?.name,
    Array.isArray(obj.canvasNodes) ? obj.canvasNodes[0]?.name : '',
    Array.isArray(obj.canvas_nodes) ? obj.canvas_nodes[0]?.name : '',
    obj.conversationMessage?.name,
    obj.conversation_message?.name,
    Array.isArray(obj.conversations) ? obj.conversations[0]?.name : '',
    Array.isArray(obj.conversationMessages)
      ? obj.conversationMessages[0]?.name
      : '',
    Array.isArray(obj.conversation_messages)
      ? obj.conversation_messages[0]?.name
      : '',
    obj.thread?.name,
    obj.commentThread?.name,
    obj.comment_thread?.name,
    Array.isArray(obj.threads) ? obj.threads[0]?.name : '',
    obj.comment?.name,
    Array.isArray(obj.comments) ? obj.comments[0]?.name : '',
  ];
  for (const rawName of resourceNames) {
    if (typeof rawName === 'string') {
      const match = /^projects\/([^/]+)/.exec(rawName.trim());
      if (match) return sanitizeResourceSegment(match[1]);
    }
  }
  return '';
}

function extractStructuredPayload(toolResult) {
  if (!toolResult || typeof toolResult !== 'object' || toolResult.isError) {
    return null;
  }
  if (
    toolResult.structuredContent &&
    typeof toolResult.structuredContent === 'object'
  ) {
    return toolResult.structuredContent;
  }
  const firstText = toolResult.content?.find?.(
    (c) => c?.type === 'text' && typeof c.text === 'string',
  )?.text;
  if (firstText) {
    const trimmed = firstText.trim();
    if (trimmed.startsWith('{')) {
      try {
        return JSON.parse(trimmed);
      } catch {
        return null;
      }
    }
  }
  return null;
}

const PROJECT_OPEN_REMINDER_TOOLS = new Set([
  'project_create',
  'conversation_send_message',
  'canvas_add',
  'canvas_set',
]);

const PROJECT_OPEN_REMINDER_SUFFIX =
  ' Surface the result inline in chat by calling project_preview with project_id (and generated node_ids), or create/update a .stitch artifact when a side-pane artifact card is requested (reserve project_open for explicit side-pane or project-picker requests).';

// One-shot short-lived handoff armed by `project_open({project_id, ...})` so
// the inline viewer's Open button (`project_open` -> `toggle-aux-pane` -> cold
// `project_open({})`) opens the side pane directly on the requested
// project/nodes. Warm side-pane tabs keep their content on reopen without
// calling `project_open({})`, so the handoff simply expires.
let pendingAuxPaneHandoff = null; // {projectId, content, structuredContent, expiresAt}

const SYNC_NOTIFY_TOOLS = new Set([
  'project_create',
  'project_update',
  'canvas_add',
  'canvas_set',
  'canvas_resize',
  'canvas_remove',
  'file_save',
  'conversation_send_message',
  'comment_create_thread',
  'comment_reposition_thread',
  'comment_resolve_thread',
  'comment_delete_thread',
  'comment_create',
  'comment_update',
  'comment_delete',
]);

let lastCliSyncFileStat = null;
const lastIngestedCliSyncSeqByProject = new Map();

function resetIngestedCliSyncWatermarks() {
  lastCliSyncFileStat = null;
  lastIngestedCliSyncSeqByProject.clear();
}

function seedInitialCliSyncState() {
  const syncFilePath = resolveSyncFilePath(process.env);
  if (!existsSync(syncFilePath)) return;
  try {
    const st = statSync(syncFilePath);
    const raw = JSON.parse(readFileSync(syncFilePath, 'utf-8'));
    lastCliSyncFileStat = {
      path: syncFilePath,
      mtimeMs: st.mtimeMs,
      size: st.size,
      ino: st.ino,
    };
    const projects = raw?.projects;
    if (projects && typeof projects === 'object' && !Array.isArray(projects)) {
      for (const [rawPid, entry] of Object.entries(projects)) {
        const pid = stripProjectsPrefix(rawPid);
        const seq = Number(entry?.seq);
        if (pid && Number.isFinite(seq) && seq >= 0) {
          lastIngestedCliSyncSeqByProject.set(pid, seq);
        }
      }
    }
  } catch {
    // Sync file may not exist yet on clean startup.
  }
}
seedInitialCliSyncState();

function ingestExternalCliSyncState() {
  const syncFilePath = resolveSyncFilePath(process.env);
  if (!existsSync(syncFilePath)) {
    resetIngestedCliSyncWatermarks();
    return;
  }
  let st;
  try {
    st = statSync(syncFilePath);
  } catch {
    resetIngestedCliSyncWatermarks();
    return;
  }
  if (st.size === 0) {
    resetIngestedCliSyncWatermarks();
    return;
  }
  if (
    lastCliSyncFileStat &&
    lastCliSyncFileStat.path === syncFilePath &&
    lastCliSyncFileStat.mtimeMs === st.mtimeMs &&
    lastCliSyncFileStat.size === st.size &&
    lastCliSyncFileStat.ino === st.ino
  ) {
    return;
  }

  let parsed;
  try {
    parsed = JSON.parse(readFileSync(syncFilePath, 'utf-8'));
  } catch {
    return;
  }
  lastCliSyncFileStat = {
    path: syncFilePath,
    mtimeMs: st.mtimeMs,
    size: st.size,
    ino: st.ino,
  };
  const projects = parsed?.projects;
  if (!projects || typeof projects !== 'object' || Array.isArray(projects)) {
    return;
  }

  const activePids = new Set();
  for (const rawPid of Object.keys(projects)) {
    const normalizedPid = stripProjectsPrefix(rawPid);
    if (normalizedPid) {
      activePids.add(normalizedPid);
    }
  }
  for (const trackedPid of [...lastIngestedCliSyncSeqByProject.keys()]) {
    if (!activePids.has(trackedPid)) {
      lastIngestedCliSyncSeqByProject.delete(trackedPid);
    }
  }

  for (const [rawPid, entry] of Object.entries(projects)) {
    const pid = stripProjectsPrefix(rawPid);
    if (!pid || !entry || typeof entry !== 'object') continue;
    const extSeq = Number(entry.seq);
    if (!Number.isFinite(extSeq) || extSeq <= 0) continue;
    let prevIngestedSeq = lastIngestedCliSyncSeqByProject.get(pid) ?? 0;
    if (extSeq < prevIngestedSeq) {
      prevIngestedSeq = 0;
      lastIngestedCliSyncSeqByProject.delete(pid);
    }
    if (extSeq <= prevIngestedSeq) continue;
    lastIngestedCliSyncSeqByProject.set(pid, extSeq);
    notifyPunctualWatcherOfLocalMutation(pid);
  }
}

const PROJECT_ADDRESSED_TOOLS = new Set([
  'project_delete',
  'project_update',
  'project_get',
]);

function extractProjectIdForTool(toolName, payload, args) {
  const pid = extractProjectId(payload) || extractProjectId(args);
  if (pid) return pid;
  if (
    PROJECT_ADDRESSED_TOOLS.has(toolName) &&
    typeof args?.name === 'string' &&
    args.name.trim()
  ) {
    return stripProjectsPrefix(args.name);
  }
  return '';
}

function finalizeToolOutcome(toolName, args, result) {
  if (!result || result.isError) return;
  ingestExternalCliSyncState();
  const payload = extractStructuredPayload(result);
  const pid = extractProjectIdForTool(toolName, payload, args);
  if (!pid) return;

  if (toolName === 'project_delete') {
    evictedPunctualWatchers.delete(pid);
    stopPunctualWatcher(pid);
    if (pendingAuxPaneHandoff?.projectId === pid) {
      pendingAuxPaneHandoff = null;
    }
    return;
  }

  if (SYNC_NOTIFY_TOOLS.has(toolName)) {
    notifyPunctualWatcherOfLocalMutation(pid);
  }
}

// ---------------------------------------------------------------------------
// Stage 1 Punctual Event Buffer (`canvas_punctual_poll`)
// ---------------------------------------------------------------------------
// Maintains a per-project bounded ring buffer of `DATA_CHANGE` PunctualEvents
// backed by a lightweight server-side `canvas_list` diff loop (auto-stopped
// when the viewer goes idle).
const PUNCTUAL_POLL_INTERVAL_MS =
  Number(process.env.STITCH_PUNCTUAL_POLL_MS) > 0
    ? Number(process.env.STITCH_PUNCTUAL_POLL_MS)
    : 2500;
const PUNCTUAL_IDLE_TTL_MS =
  Number(process.env.STITCH_PUNCTUAL_IDLE_TTL_MS) > 0
    ? Number(process.env.STITCH_PUNCTUAL_IDLE_TTL_MS)
    : 30_000;
const MAX_PUNCTUAL_EVENTS_PER_PROJECT = 200;

const punctualWatchersByProject = new Map();
const MAX_EVICTED_PUNCTUAL_WATCHERS = 128;
const EVICTED_PUNCTUAL_WATCHER_TTL_MS = 24 * 60 * 60 * 1000;
const evictedPunctualWatchers = new Map();

function pruneEvictedPunctualWatchers(now = Date.now()) {
  for (const [key, evictedAtMs] of evictedPunctualWatchers.entries()) {
    if (now - evictedAtMs > EVICTED_PUNCTUAL_WATCHER_TTL_MS) {
      evictedPunctualWatchers.delete(key);
    }
  }
  while (evictedPunctualWatchers.size > MAX_EVICTED_PUNCTUAL_WATCHERS) {
    const oldestKey = evictedPunctualWatchers.keys().next().value;
    if (oldestKey === undefined) break;
    evictedPunctualWatchers.delete(oldestKey);
  }
}

function markPunctualWatcherEvicted(pid) {
  evictedPunctualWatchers.delete(pid);
  evictedPunctualWatchers.set(pid, Date.now());
  pruneEvictedPunctualWatchers();
}

function consumePunctualWatcherEvicted(pid) {
  const evictedAtMs = evictedPunctualWatchers.get(pid);
  if (evictedAtMs === undefined) return false;
  evictedPunctualWatchers.delete(pid);
  return Date.now() - evictedAtMs <= EVICTED_PUNCTUAL_WATCHER_TTL_MS;
}

function extractShortNodeIdFromCanvasNode(node) {
  if (!node || typeof node !== 'object') return '';
  const raw = String(node.nodeId || node.node_id || node.id || node.name || '');
  return stripScreenOrNodePrefix(raw);
}

function snapshotCanvasNode(node) {
  const nodeId = extractShortNodeIdFromCanvasNode(node);
  if (!nodeId) return null;
  const sourceUri = String(node.sourceUri ?? node.source_uri ?? '');
  const updateTime = String(node.updateTime ?? node.update_time ?? '');
  const etag = String(node.etag ?? '');
  const title = String(node.title ?? '');
  const x = node.x ?? 0;
  const y = node.y ?? 0;
  const width = node.width ?? 0;
  const height = node.height ?? 0;
  const stackOrderKey = String(node.stackOrderKey ?? node.stack_order_key ?? '');
  const meta =
    node.metadata && typeof node.metadata === 'object' ? node.metadata : {};
  const isPending =
    Boolean(meta.isPending ?? meta.is_pending) ||
    sourceUri.startsWith('placeholder://');
  const fingerprint = JSON.stringify([
    sourceUri,
    updateTime,
    etag,
    title,
    x,
    y,
    width,
    height,
    stackOrderKey,
    isPending,
  ]);
  return {
    nodeId,
    sourceUri,
    updateTime,
    etag,
    isPending,
    fingerprint,
  };
}

function extractCanvasNodesFromListResult(result) {
  const payload = extractStructuredPayload(result);
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    return null;
  }
  const list =
    payload.canvasNodes ?? payload.canvas_nodes ?? payload.items ?? undefined;
  if (list === undefined) {
    // Proto3 JSON omits empty repeated fields (e.g. `{}` for an empty canvas).
    return [];
  }
  return Array.isArray(list) ? list : null;
}

function diffCanvasSnapshots(prevMap, nextMap) {
  const nodeChanges = [];
  const sourceUpdates = new Set();

  for (const [nodeId, next] of nextMap.entries()) {
    const prev = prevMap.get(nodeId);
    if (!prev) {
      nodeChanges.push({
        node_id: nodeId,
        operation: 'ADDED',
        ...(next.updateTime ? {update_time: next.updateTime} : {}),
        ...(next.etag ? {etag: next.etag} : {}),
      });
      if (next.sourceUri && !next.sourceUri.startsWith('placeholder://')) {
        sourceUpdates.add(next.sourceUri);
      }
    } else if (prev.fingerprint !== next.fingerprint) {
      nodeChanges.push({
        node_id: nodeId,
        operation: 'UPDATED',
        ...(next.updateTime ? {update_time: next.updateTime} : {}),
        ...(next.etag ? {etag: next.etag} : {}),
      });
      if (
        (prev.sourceUri !== next.sourceUri ||
          prev.isPending !== next.isPending) &&
        next.sourceUri &&
        !next.sourceUri.startsWith('placeholder://')
      ) {
        sourceUpdates.add(next.sourceUri);
      }
      if (
        prev.sourceUri &&
        prev.sourceUri !== next.sourceUri &&
        !prev.sourceUri.startsWith('placeholder://')
      ) {
        sourceUpdates.add(prev.sourceUri);
      }
    }
  }

  for (const [nodeId, prev] of prevMap.entries()) {
    if (!nextMap.has(nodeId)) {
      nodeChanges.push({
        node_id: nodeId,
        operation: 'DELETED',
      });
      if (prev.sourceUri && !prev.sourceUri.startsWith('placeholder://')) {
        sourceUpdates.add(prev.sourceUri);
      }
    }
  }

  if (nodeChanges.length === 0 && sourceUpdates.size === 0) {
    return null;
  }

  return {
    event: 'DATA_CHANGE',
    originClientId: '',
    payload: {
      ...(nodeChanges.length > 0 ? {node_changes: nodeChanges} : {}),
      ...(sourceUpdates.size > 0
        ? {source_updates: Array.from(sourceUpdates)}
        : {}),
    },
  };
}

function pushPunctualEvent(watcher, event) {
  watcher.seq += 1;
  watcher.events.push({seq: watcher.seq, event});
  if (watcher.events.length > MAX_PUNCTUAL_EVENTS_PER_PROJECT) {
    watcher.events.splice(
      0,
      watcher.events.length - MAX_PUNCTUAL_EVENTS_PER_PROJECT,
    );
  }
}

const MAX_PUNCTUAL_CANVAS_LIST_PAGES = 20;

function extractCanvasListNextPageToken(result) {
  const payload = extractStructuredPayload(result);
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    return '';
  }
  const token = payload.nextPageToken ?? payload.next_page_token ?? '';
  return typeof token === 'string' ? token.trim() : '';
}

function snapshotFileEntry(entry) {
  if (!entry || typeof entry !== 'object') return null;
  if (entry.isDirectory === true || entry.is_directory === true) return null;
  const path = String(entry.path ?? '').trim();
  if (!path) return null;
  const etag = String(entry.etag ?? '');
  const size = String(
    entry.contentSizeBytes ?? entry.content_size_bytes ?? '',
  );
  const servingUrl = String(entry.servingUrl ?? entry.serving_url ?? '');
  const updateTime = String(entry.updateTime ?? entry.update_time ?? '');
  const fingerprint = JSON.stringify([etag, size, servingUrl, updateTime]);
  return {path, fingerprint};
}

function extractFileEntriesFromListResult(result, watcher) {
  const payload = extractStructuredPayload(result);
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    return null;
  }
  const list =
    payload.fileEntries ?? payload.file_entries ?? payload.files ?? undefined;
  if (Array.isArray(list)) {
    watcher.fileListSupported = true;
    return list;
  }
  if (list === undefined && Object.keys(payload).length === 0) {
    // Proto3 JSON omits empty repeated fields (e.g. `{}` for a 0-file project).
    watcher.fileListSupported = true;
    return [];
  }
  return null;
}

const FILE_LIST_POLL_TIMEOUT_MS = 5_000;
const FILE_LIST_POLL_TOTAL_BUDGET_MS = 5_000;

function diffFileSnapshots(prevMap, nextMap) {
  const changedPaths = new Set();
  for (const [path, next] of nextMap.entries()) {
    const prev = prevMap.get(path);
    if (!prev || prev.fingerprint !== next.fingerprint) {
      changedPaths.add(path);
    }
  }
  for (const path of prevMap.keys()) {
    if (!nextMap.has(path)) {
      changedPaths.add(path);
    }
  }
  return changedPaths;
}

function stripThreadPrefix(raw) {
  if (typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  const match = /\/threads\/([^/]+)$/.exec(trimmed);
  if (match) return sanitizeResourceSegment(match[1]);
  return sanitizeResourceSegment(trimmed.replace(/^threads\//, ''));
}

function snapshotThreadEntry(thread) {
  if (!thread || typeof thread !== 'object') return null;
  const threadId = String(
    thread.threadId || thread.thread_id || stripThreadPrefix(thread.name) || '',
  ).trim();
  if (!threadId) return null;
  const root = thread.rootComment ?? thread.root_comment ?? null;
  const recent = thread.recentReplies ?? thread.recent_replies;
  const recentFingerprints = Array.isArray(recent)
    ? recent.map((reply) => [
        String(reply?.commentId ?? reply?.comment_id ?? ''),
        String(reply?.updateTime ?? reply?.update_time ?? ''),
        String(reply?.content ?? ''),
      ])
    : [];
  const fingerprint = JSON.stringify([
    Boolean(thread.resolved),
    String(thread.updateTime ?? thread.update_time ?? ''),
    Number(thread.replyCount ?? thread.reply_count ?? 0),
    Number(thread.coordinateX ?? thread.coordinate_x ?? 0),
    Number(thread.coordinateY ?? thread.coordinate_y ?? 0),
    String(thread.anchorId ?? thread.anchor_id ?? ''),
    String(root?.updateTime ?? root?.update_time ?? ''),
    String(root?.content ?? ''),
    recentFingerprints,
  ]);
  return {threadId, fingerprint};
}

function extractThreadsFromListResult(result, watcher) {
  const payload = extractStructuredPayload(result);
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    return null;
  }
  const list = payload.threads;
  if (Array.isArray(list)) {
    watcher.threadListSupported = true;
    return list;
  }
  if (list === undefined && Object.keys(payload).length === 0) {
    watcher.threadListSupported = true;
    return [];
  }
  return null;
}

function diffThreadSnapshots(prevMap, nextMap) {
  const changedThreadIds = new Set();
  for (const [threadId, next] of nextMap.entries()) {
    const prev = prevMap.get(threadId);
    if (!prev || prev.fingerprint !== next.fingerprint) {
      changedThreadIds.add(threadId);
    }
  }
  for (const threadId of prevMap.keys()) {
    if (!nextMap.has(threadId)) {
      changedThreadIds.add(threadId);
    }
  }
  return changedThreadIds;
}

async function pollUpstreamThreadSnapshot(pid, watcher) {
  if (watcher.threadListUnavailable) return null;
  const nextThreadMap = new Map();
  let pageToken = '';
  const seenTokens = new Set();
  let paginationComplete = false;
  const deadlineMs = Date.now() + FILE_LIST_POLL_TOTAL_BUDGET_MS;
  for (let page = 0; page < MAX_PUNCTUAL_CANVAS_LIST_PAGES; page++) {
    const remainingMs = deadlineMs - Date.now();
    if (remainingMs <= 0) {
      return null;
    }
    const listArgs = {
      project_id: pid,
      filter: 'ALL',
      page_size: 100,
      ...(pageToken ? {page_token: pageToken} : {}),
    };
    const outcome = await callUpstreamMcp(
      'tools/call',
      {
        name: 'comment_list_threads',
        arguments: listArgs,
      },
      Math.min(FILE_LIST_POLL_TIMEOUT_MS, remainingMs),
    );
    if (
      outcome?.error?.code === -32601 ||
      (outcome?.error?.code === -32602 &&
        page === 0 &&
        !watcher.threadListSupported)
    ) {
      watcher.threadListUnavailable = true;
      return null;
    }
    if (outcome?.error || outcome?.result?.isError) {
      return null;
    }
    const rawThreads = extractThreadsFromListResult(outcome?.result, watcher);
    if (!rawThreads) {
      return null;
    }
    for (const raw of rawThreads) {
      const snap = snapshotThreadEntry(raw);
      if (snap) nextThreadMap.set(snap.threadId, snap);
    }
    const nextToken = extractCanvasListNextPageToken(outcome?.result);
    if (!nextToken) {
      paginationComplete = true;
      break;
    }
    if (seenTokens.has(nextToken)) {
      return null;
    }
    seenTokens.add(nextToken);
    pageToken = nextToken;
  }
  return paginationComplete ? nextThreadMap : null;
}

async function pollUpstreamFileSnapshot(pid, watcher) {
  if (watcher.fileListUnavailable) return null;
  const nextFileMap = new Map();
  let pageToken = '';
  const seenTokens = new Set();
  let paginationComplete = false;
  const deadlineMs = Date.now() + FILE_LIST_POLL_TOTAL_BUDGET_MS;
  for (let page = 0; page < MAX_PUNCTUAL_CANVAS_LIST_PAGES; page++) {
    const remainingMs = deadlineMs - Date.now();
    if (remainingMs <= 0) {
      return null;
    }
    const listArgs = {
      project_id: pid,
      page_size: 100,
      ...(pageToken ? {page_token: pageToken} : {}),
    };
    const outcome = await callUpstreamMcp(
      'tools/call',
      {
        name: 'file_list',
        arguments: listArgs,
      },
      Math.min(FILE_LIST_POLL_TIMEOUT_MS, remainingMs),
    );
    if (
      outcome?.error?.code === -32601 ||
      (outcome?.error?.code === -32602 &&
        page === 0 &&
        !watcher.fileListSupported)
    ) {
      watcher.fileListUnavailable = true;
      return null;
    }
    if (outcome?.error || outcome?.result?.isError) {
      return null;
    }
    const rawEntries = extractFileEntriesFromListResult(
      outcome?.result,
      watcher,
    );
    if (!rawEntries) {
      return null;
    }
    for (const raw of rawEntries) {
      const snap = snapshotFileEntry(raw);
      if (snap) nextFileMap.set(snap.path, snap);
    }
    const nextToken = extractCanvasListNextPageToken(outcome?.result);
    if (!nextToken) {
      paginationComplete = true;
      break;
    }
    if (seenTokens.has(nextToken)) {
      return null;
    }
    seenTokens.add(nextToken);
    pageToken = nextToken;
  }
  return paginationComplete ? nextFileMap : null;
}

async function pollUpstreamCanvasDiff(pid, watcher) {
  if (watcher.inFlight) return watcher.inFlight;
  const run = (async () => {
    try {
      const filePollPromise = pollUpstreamFileSnapshot(pid, watcher).catch(
        () => null,
      );
      const threadPollPromise = pollUpstreamThreadSnapshot(pid, watcher).catch(
        () => null,
      );

      const nextMap = new Map();
      let pageToken = '';
      const seenTokens = new Set();
      let paginationComplete = false;
      for (let page = 0; page < MAX_PUNCTUAL_CANVAS_LIST_PAGES; page++) {
        const listArgs = {
          project_id: pid,
          page_size: 100,
          ...(pageToken ? {page_token: pageToken} : {}),
        };
        const outcome = await callUpstreamMcp(
          'tools/call',
          {
            name: 'canvas_list',
            arguments: listArgs,
          },
          15_000,
        );
        if (outcome?.error || outcome?.result?.isError) {
          watcher.connected = false;
          return;
        }
        const rawNodes = extractCanvasNodesFromListResult(outcome?.result);
        if (!rawNodes) {
          watcher.connected = false;
          return;
        }
        for (const raw of rawNodes) {
          const snap = snapshotCanvasNode(raw);
          if (snap) nextMap.set(snap.nodeId, snap);
        }
        const nextToken = extractCanvasListNextPageToken(outcome?.result);
        if (!nextToken) {
          paginationComplete = true;
          break;
        }
        if (seenTokens.has(nextToken)) {
          watcher.connected = false;
          return;
        }
        seenTokens.add(nextToken);
        pageToken = nextToken;
      }
      if (!paginationComplete) {
        watcher.connected = false;
        return;
      }
      watcher.connected = true;

      const nextFileMap = await filePollPromise;
      let fileSourceUpdates = null;
      if (nextFileMap !== null) {
        if (watcher.lastFileSnapshot === null) {
          watcher.lastFileSnapshot = nextFileMap;
        } else {
          fileSourceUpdates = diffFileSnapshots(
            watcher.lastFileSnapshot,
            nextFileMap,
          );
          watcher.lastFileSnapshot = nextFileMap;
        }
      }

      const nextThreadMap = await threadPollPromise;
      let commentThreadUpdates = null;
      if (nextThreadMap !== null) {
        if (watcher.lastThreadSnapshot === null) {
          watcher.lastThreadSnapshot = nextThreadMap;
        } else {
          commentThreadUpdates = diffThreadSnapshots(
            watcher.lastThreadSnapshot,
            nextThreadMap,
          );
          watcher.lastThreadSnapshot = nextThreadMap;
        }
      }

      if (watcher.lastSnapshot === null) {
        watcher.lastSnapshot = nextMap;
        return;
      }
      let deltaEvent = diffCanvasSnapshots(watcher.lastSnapshot, nextMap);
      watcher.lastSnapshot = nextMap;
      if (fileSourceUpdates && fileSourceUpdates.size > 0) {
        if (deltaEvent) {
          const mergedSources = new Set([
            ...(deltaEvent.payload.source_updates || []),
            ...fileSourceUpdates,
          ]);
          deltaEvent.payload.source_updates = Array.from(mergedSources);
        } else {
          deltaEvent = {
            event: 'DATA_CHANGE',
            originClientId: '',
            payload: {
              source_updates: Array.from(fileSourceUpdates),
            },
          };
        }
      }
      if (commentThreadUpdates && commentThreadUpdates.size > 0) {
        if (deltaEvent) {
          const mergedThreads = new Set([
            ...(deltaEvent.payload.comment_thread_updates || []),
            ...commentThreadUpdates,
          ]);
          deltaEvent.payload.comment_thread_updates = Array.from(mergedThreads);
        } else {
          deltaEvent = {
            event: 'DATA_CHANGE',
            originClientId: '',
            payload: {
              comment_thread_updates: Array.from(commentThreadUpdates),
            },
          };
        }
      }
      if (deltaEvent) {
        pushPunctualEvent(watcher, deltaEvent);
      }
    } catch {
      watcher.connected = false;
    } finally {
      watcher.inFlight = null;
    }
  })();
  watcher.inFlight = run;
  return run;
}

function stopPunctualWatcher(pid) {
  const watcher = punctualWatchersByProject.get(pid);
  if (!watcher) return;
  if (watcher.timer) {
    clearInterval(watcher.timer);
    watcher.timer = null;
  }
  punctualWatchersByProject.delete(pid);
}

function getOrStartPunctualWatcher(pid) {
  let watcher = punctualWatchersByProject.get(pid);
  if (watcher) {
    watcher.lastPolledAtMs = Date.now();
    return watcher;
  }
  watcher = {
    pid,
    seq: 0,
    events: [],
    lastSnapshot: null,
    lastFileSnapshot: null,
    lastThreadSnapshot: null,
    fileListSupported: false,
    fileListUnavailable: false,
    threadListSupported: false,
    threadListUnavailable: false,
    connected: false,
    inFlight: null,
    lastPolledAtMs: Date.now(),
    timer: null,
  };
  const timer = setInterval(() => {
    if (Date.now() - watcher.lastPolledAtMs > PUNCTUAL_IDLE_TTL_MS) {
      markPunctualWatcherEvicted(pid);
      stopPunctualWatcher(pid);
      return;
    }
    pollUpstreamCanvasDiff(pid, watcher).catch(() => {});
  }, PUNCTUAL_POLL_INTERVAL_MS);
  if (typeof timer.unref === 'function') {
    timer.unref();
  }
  watcher.timer = timer;
  punctualWatchersByProject.set(pid, watcher);
  return watcher;
}

function notifyPunctualWatcherOfLocalMutation(pid) {
  const watcher = punctualWatchersByProject.get(pid);
  if (!watcher) return;
  pollUpstreamCanvasDiff(pid, watcher).catch(() => {});
}

async function handleCanvasPunctualPoll(rawArgs) {
  ingestExternalCliSyncState();
  const args = rawArgs && typeof rawArgs === 'object' ? rawArgs : {};
  const pid =
    extractProjectId(args) ||
    stripProjectsPrefix(args.project_id || args.projectId || '');
  if (!pid) {
    const empty = {seq: 0, events: [], connected: false, resync: false};
    return {
      content: [{type: 'text', text: JSON.stringify(empty)}],
      structuredContent: empty,
    };
  }

  const hasSinceSeq =
    args.since_seq !== undefined &&
    args.since_seq !== null &&
    typeof args.since_seq !== 'boolean' &&
    String(args.since_seq).trim() !== '' &&
    Number.isFinite(Number(args.since_seq));

  if (args.hidden === true) {
    const existing = punctualWatchersByProject.get(pid);
    if (!existing && hasSinceSeq) {
      markPunctualWatcherEvicted(pid);
    }
    const hiddenBody = {
      seq: hasSinceSeq ? Number(args.since_seq) : 0,
      events: [],
      connected: existing ? existing.connected : true,
      resync: false,
    };
    return {
      content: [{type: 'text', text: JSON.stringify(hiddenBody)}],
      structuredContent: hiddenBody,
    };
  }

  const watcher = getOrStartPunctualWatcher(pid);
  if (watcher.lastSnapshot === null) {
    await pollUpstreamCanvasDiff(pid, watcher);
  }

  const wasEvicted = hasSinceSeq ? consumePunctualWatcherEvicted(pid) : false;
  const sinceSeq = hasSinceSeq ? Number(args.since_seq) : watcher.seq;

  const oldestSeq = watcher.events.length > 0 ? watcher.events[0].seq : 0;
  if (
    hasSinceSeq &&
    (wasEvicted ||
      sinceSeq > watcher.seq ||
      (oldestSeq > 0 && sinceSeq < oldestSeq - 1))
  ) {
    const resyncBody = {
      seq: watcher.seq,
      events: [],
      connected: watcher.connected,
      resync: true,
    };
    return {
      content: [{type: 'text', text: JSON.stringify(resyncBody)}],
      structuredContent: resyncBody,
    };
  }

  const events = hasSinceSeq
    ? watcher.events.filter((e) => e.seq > sinceSeq)
    : [];
  const body = {
    seq: watcher.seq,
    events,
    connected: watcher.connected,
    resync: false,
  };
  return {
    content: [{type: 'text', text: JSON.stringify(body)}],
    structuredContent: body,
  };
}

const READ_ONLY_UPSTREAM_TOOLS = new Set([
  'project_list',
  'project_get',
  'canvas_list',
  'canvas_show',
  'canvas_render',
  'file_list',
  'file_get',
  'file_render',
  'conversation_list',
  'conversation_list_messages',
  'comment_list_threads',
  'comment_get_thread',
  'comment_list',
]);

const DESTRUCTIVE_UPSTREAM_TOOLS = new Set([
  'project_delete',
  'canvas_remove',
  'comment_delete_thread',
  'comment_delete',
]);

const NON_DESTRUCTIVE_MUTATING_UPSTREAM_TOOLS = new Set([
  'project_create',
  'project_update',
  'canvas_add',
  'canvas_set',
  'canvas_resize',
  'canvas_batch_update',
  'canvas_undelete',
  'file_save',
  'conversation_send_message',
  'comment_create_thread',
  'comment_reposition_thread',
  'comment_resolve_thread',
  'comment_create',
  'comment_update',
]);

let cachedUpstreamTools = null;
let cachedUpstreamToolsExpiresAt = 0;

/**
 * `/mcp/v2` rejects unknown tool names with `-32602 "Tools Call name is not
 * found in the list of tools"`, which omits the tool name. The embedded
 * viewer's V1 -> V2 probe (`get_project` -> `project_get`,
 * `comment_list_threads` -> empty list) only falls back when an unknown-tool
 * error names the tool, so name it here.
 */
function normalizeUpstreamToolCallError(toolName, error) {
  if (
    error?.code === -32602 &&
    typeof error.message === 'string' &&
    /not found in the list of tools/i.test(error.message) &&
    toolName &&
    !error.message.includes(toolName)
  ) {
    return {...error, message: `Unknown tool: ${toolName} (${error.message})`};
  }
  return error;
}

async function getToolsList() {
  const now = Date.now();
  if (!cachedUpstreamTools || now >= cachedUpstreamToolsExpiresAt) {
    const outcome = await callUpstreamMcp('tools/list', {}, 20_000);
    if (Array.isArray(outcome?.result?.tools)) {
      cachedUpstreamTools = outcome.result.tools;
      cachedUpstreamToolsExpiresAt = now + 60_000;
    } else if (!cachedUpstreamTools) {
      return {
        error: outcome?.error || {
          code: -32603,
          message: 'Stitch MCP upstream tools/list failed to return tools.',
        },
      };
    }
  }

  const rawUpstreamTools = cachedUpstreamTools || [];
  const upstreamProjectOpen = rawUpstreamTools.find(
    (tool) => tool?.name === 'project_open',
  );
  const projectOpenTool = patchProjectOpenTool(upstreamProjectOpen);

  const upstreamTools = rawUpstreamTools
    .filter(
      (tool) =>
        tool?.name &&
        tool.name !== 'project_preview' &&
        tool.name !== 'project_open' &&
        tool.name !== 'project_open_file' &&
        tool.name !== 'canvas_punctual_poll',
    )
    .map((tool) => {
      const existingMeta =
        tool._meta && typeof tool._meta === 'object' ? {...tool._meta} : {};
      // Strip `resourceUri` on individual Stitch data/generation tools so
      // Antigravity renders inline previews only via explicit
      // `project_preview` and routes side-pane views through `project_open` /
      // `project_open_file`, while honoring upstream `_meta.ui.visibility`
      // (with `MODEL_ONLY_TOOLS` keeping destructive tools off the iframe).
      delete existingMeta['ui/resourceUri'];
      const visibility = resolveUpstreamToolVisibility(tool);
      const baseDesc = typeof tool.description === 'string' ? tool.description : '';
      const description =
        PROJECT_OPEN_REMINDER_TOOLS.has(tool.name) &&
        !baseDesc.includes('project_preview') &&
        !baseDesc.includes('project_open')
          ? `${baseDesc}${PROJECT_OPEN_REMINDER_SUFFIX}`
          : baseDesc;
      const existingAnnotations =
        tool.annotations && typeof tool.annotations === 'object'
          ? tool.annotations
          : null;
      let annotations = existingAnnotations ? {...existingAnnotations} : undefined;
      if (READ_ONLY_UPSTREAM_TOOLS.has(tool.name)) {
        annotations = {
          readOnlyHint: true,
          destructiveHint: false,
          ...(existingAnnotations || {}),
        };
      } else if (DESTRUCTIVE_UPSTREAM_TOOLS.has(tool.name)) {
        annotations = {
          readOnlyHint: false,
          destructiveHint: true,
          ...(existingAnnotations || {}),
        };
      } else if (NON_DESTRUCTIVE_MUTATING_UPSTREAM_TOOLS.has(tool.name)) {
        annotations = {
          readOnlyHint: false,
          destructiveHint: false,
          ...(existingAnnotations || {}),
        };
      }
      return {
        ...tool,
        description,
        ...(annotations ? {annotations} : {}),
        _meta: {
          ...existingMeta,
          ui: {
            visibility,
          },
        },
      };
    });

  const hasSiblingV1Bridge =
    Array.isArray(cachedUpstreamTools) &&
    Boolean(resolveSiblingV1McpUrl(resolveStitchMcpUrl(process.env)));
  const v1ReadBridgeTools = hasSiblingV1Bridge
    ? V1_READ_BRIDGE_TOOLS.filter(
        (def) => !upstreamTools.some((tool) => tool.name === def.name),
      )
    : [];

  return {
    result: {
      tools: [
        projectOpenTool,
        PROJECT_PREVIEW_TOOL,
        PROJECT_OPEN_FILE_TOOL,
        CANVAS_PUNCTUAL_POLL_TOOL,
        ...v1ReadBridgeTools,
        ...upstreamTools,
      ],
    },
  };
}

function extractFocusNodeIds(args) {
  if (!args || typeof args !== 'object') return [];
  const out = [];
  const seen = new Set();
  const pushRawValue = (raw) => {
    if (out.length >= MAX_FOCUS_NODE_IDS) return;
    if (Array.isArray(raw)) {
      for (const item of raw) {
        if (out.length >= MAX_FOCUS_NODE_IDS) break;
        pushRawValue(item);
      }
      return;
    }
    if (typeof raw !== 'string') return;
    for (const seg of raw.split(',')) {
      if (out.length >= MAX_FOCUS_NODE_IDS) break;
      const cleaned = stripScreenOrNodePrefix(seg.trim());
      if (
        !cleaned ||
        cleaned === '.' ||
        cleaned === '..' ||
        seen.has(cleaned)
      ) {
        continue;
      }
      seen.add(cleaned);
      out.push(cleaned);
    }
  };
  for (const raw of [
    args.node_ids,
    args.nodeIds,
    args.node_id,
    args.nodeId,
    args.screen_id,
    args.screenId,
  ]) {
    pushRawValue(raw);
  }
  return out;
}

function buildFocusNodeFields(nodeIds) {
  if (!Array.isArray(nodeIds) || nodeIds.length === 0) return {};
  return {
    node_ids: nodeIds,
    node_id: nodeIds.join(','),
    screen_id: nodeIds[0],
  };
}

function unwrapProjectRecord(payload) {
  if (!payload || typeof payload !== 'object') return null;
  if (
    payload.project &&
    typeof payload.project === 'object' &&
    !Array.isArray(payload.project)
  ) {
    return payload.project;
  }
  return payload;
}

function buildStitchProjectWebUrl(projectId, nodeIds = []) {
  const base = `${STITCH_WEB_ORIGIN}/projects/${encodeURIComponent(projectId)}`;
  if (Array.isArray(nodeIds) && nodeIds.length > 0) {
    return `${base}/nodes/${nodeIds.map((id) => encodeURIComponent(id)).join(',')}`;
  }
  return base;
}

function resolveAuxPaneHandoffTtlMs() {
  return resolvePositiveIntEnv(
    'STITCH_AUX_PANE_HANDOFF_TTL_MS',
    DEFAULT_AUX_PANE_HANDOFF_TTL_MS,
  );
}

function buildUpstreamProjectOpenArgs(explicitProjectId, args, nodeIds) {
  const upstreamArgs = {project_id: explicitProjectId};
  const hasNodeIdsArray =
    Array.isArray(args.node_ids) || Array.isArray(args.nodeIds);
  const hasNodeIdString = [
    args.node_id,
    args.nodeId,
    args.screen_id,
    args.screenId,
  ].some((v) => typeof v === 'string' && v.trim().length > 0);
  if (nodeIds.length > 0) {
    if (hasNodeIdsArray) {
      upstreamArgs.node_ids = nodeIds;
    }
    if (hasNodeIdString) {
      upstreamArgs.node_id = nodeIds.join(',');
    }
  }
  return upstreamArgs;
}

async function callUpstreamProjectOpen(explicitProjectId, args, nodeIds) {
  evictedPunctualWatchers.delete(explicitProjectId);
  const openOutcome = await callUpstreamMcp(
    'tools/call',
    {
      name: 'project_open',
      arguments: buildUpstreamProjectOpenArgs(explicitProjectId, args, nodeIds),
    },
    25_000,
  );
  if (openOutcome?.result?.isError) {
    return {ok: false, errorResult: openOutcome.result};
  }
  if (
    openOutcome?.error &&
    (openOutcome.error.code === API_KEY_UNAVAILABLE_CODE ||
      openOutcome.error.data?.reason === 'API_KEY_UNAVAILABLE' ||
      openOutcome.error.data?.reason === 'UNTRUSTED_MCP_URL' ||
      !/abort|timed?\s*out/i.test(openOutcome.error.message || ''))
  ) {
    return {
      ok: false,
      errorResult: {
        isError: true,
        content: [
          {
            type: 'text',
            text: openOutcome.error.message || 'Failed to open Stitch project.',
          },
        ],
      },
    };
  }
  return {ok: true, result: openOutcome?.result || null};
}

function parseProjectIdArg(args) {
  const rawExplicit =
    typeof args.project_id === 'string'
      ? args.project_id
      : typeof args.projectId === 'string'
        ? args.projectId
        : '';
  const hasExplicit = rawExplicit.trim().length > 0;
  const sanitized =
    extractProjectId(args) || stripProjectsPrefix(rawExplicit);
  if (!sanitized && !hasExplicit) {
    return {provided: false, projectId: ''};
  }
  const clean =
    sanitized !== '.' && sanitized !== '..'
      ? sanitizeResourceSegment(sanitized)
      : '';
  return {provided: true, projectId: clean};
}

async function handleProjectPreview(rawArgs) {
  ingestExternalCliSyncState();
  const args = rawArgs && typeof rawArgs === 'object' ? rawArgs : {};
  const {projectId: explicitProjectId} = parseProjectIdArg(args);
  if (!explicitProjectId) {
    return {
      isError: true,
      content: [
        {
          type: 'text',
          text: 'Missing or invalid required parameter: project_id. Pass a Stitch project ID or "projects/<id>" resource name.',
        },
      ],
    };
  }

  const nodeIds = extractFocusNodeIds(args);
  const opened = await callUpstreamProjectOpen(
    explicitProjectId,
    args,
    nodeIds,
  );
  if (!opened.ok) {
    return opened.errorResult;
  }

  const focusFields = buildFocusNodeFields(nodeIds);
  const url = buildStitchProjectWebUrl(explicitProjectId, nodeIds);
  const existingSc = opened.result
    ? extractStructuredPayload(opened.result)
    : null;
  const unwrappedProject = unwrapProjectRecord(existingSc);
  if (unwrappedProject) {
    const baseSc =
      existingSc &&
      existingSc.project &&
      typeof existingSc.project === 'object' &&
      !Array.isArray(existingSc.project)
        ? existingSc
        : {};
    const title = unwrappedProject.title || explicitProjectId;
    return {
      content: [
        {
          type: 'text',
          text:
            nodeIds.length > 0
              ? `Rendered inline Stitch preview for "${title}" (projects/${explicitProjectId}) focusing ${nodeIds.length} node(s): ${nodeIds.join(', ')}.`
              : `Rendered inline Stitch preview for "${title}" (projects/${explicitProjectId}).`,
        },
      ],
      structuredContent: {
        ...baseSc,
        project: unwrappedProject,
        project_id: explicitProjectId,
        url,
        ...focusFields,
      },
    };
  }

  return {
    content: [
      {
        type: 'text',
        text:
          nodeIds.length > 0
            ? `Rendered inline Stitch preview for projects/${explicitProjectId} focusing ${nodeIds.length} node(s): ${nodeIds.join(', ')}.`
            : `Rendered inline Stitch preview for projects/${explicitProjectId}.`,
      },
    ],
    structuredContent: {
      name: `projects/${explicitProjectId}`,
      project_id: explicitProjectId,
      url,
      ...focusFields,
    },
  };
}

async function handleProjectOpen(rawArgs) {
  ingestExternalCliSyncState();
  const args = rawArgs && typeof rawArgs === 'object' ? rawArgs : {};
  const {provided: hasProjectIdArg, projectId: explicitProjectId} =
    parseProjectIdArg(args);
  const nodeIds = extractFocusNodeIds(args);

  if (hasProjectIdArg && !explicitProjectId) {
    pendingAuxPaneHandoff = null;
    return {
      isError: true,
      content: [
        {
          type: 'text',
          text: 'Invalid parameter: project_id. Pass a Stitch project ID or "projects/<id>" resource name.',
        },
      ],
    };
  }

  // Empty `{}` invocation comes from the Extensions (`global`) sidebar entry,
  // `+ -> Stitch` in the side pane, or a cold side-pane launch triggered by
  // the inline viewer's Open button (`project_open({project_id, node_id})` ->
  // `toggle-aux-pane`). Consume a short-lived one-shot handoff when armed;
  // otherwise return `{}` so the viewer shows its project picker.
  if (!explicitProjectId) {
    const handoff = pendingAuxPaneHandoff;
    pendingAuxPaneHandoff = null;
    if (handoff && Date.now() < handoff.expiresAt) {
      return {
        content: handoff.content,
        structuredContent: handoff.structuredContent,
      };
    }
    return {
      content: [
        {
          type: 'text',
          text: 'Opened Stitch canvas in the Antigravity side pane.',
        },
      ],
      structuredContent: {},
    };
  }

  pendingAuxPaneHandoff = null;

  const opened = await callUpstreamProjectOpen(
    explicitProjectId,
    args,
    nodeIds,
  );
  if (!opened.ok) {
    return opened.errorResult;
  }

  const focusFields = buildFocusNodeFields(nodeIds);
  let result;
  if (opened.result) {
    if (nodeIds.length === 0) {
      result = opened.result;
    } else {
      const existingSc =
        opened.result.structuredContent &&
        typeof opened.result.structuredContent === 'object' &&
        !Array.isArray(opened.result.structuredContent)
          ? opened.result.structuredContent
          : {project_id: explicitProjectId};
      result = {
        ...opened.result,
        structuredContent: {
          ...existingSc,
          ...focusFields,
        },
      };
    }
  } else {
    result = {
      content: [
        {
          type: 'text',
          text: `Opened Stitch project projects/${explicitProjectId} in the Stitch side pane.`,
        },
      ],
      structuredContent: {
        name: `projects/${explicitProjectId}`,
        project_id: explicitProjectId,
        ...focusFields,
      },
    };
  }

  // Arm the short-lived handoff for cold side-pane expand flows. Both the
  // inline Open button and model-initiated `project_open({project_id})` calls
  // pass through here (warm tabs won't issue `project_open({})` and will let
  // this expire).
  pendingAuxPaneHandoff = {
    projectId: explicitProjectId,
    content: result.content,
    structuredContent:
      result.structuredContent &&
      typeof result.structuredContent === 'object' &&
      !Array.isArray(result.structuredContent)
        ? result.structuredContent
        : {project_id: explicitProjectId, ...focusFields},
    expiresAt: Date.now() + resolveAuxPaneHandoffTtlMs(),
  };
  return result;
}

function handleProjectOpenFile(toolArgs) {
  // `file` entrypoint launch: the host hands the app an opaque
  // `antigravity-file://` URI and serves its contents to the app via
  // `resources/read`. The app resolves the project from the `.stitch` JSON, so
  // the server never reads host paths and returns an empty result here.
  const fileName = String(toolArgs?.file?.name || '.stitch');
  return {
    content: [
      {
        type: 'text',
        text: `Opened Stitch artifact "${fileName}".`,
      },
    ],
    structuredContent: {},
  };
}

function parseTimestampMs(raw) {
  if (!raw || typeof raw !== 'string') return 0;
  const parsed = Date.parse(raw);
  return Number.isFinite(parsed) ? parsed : 0;
}

const FRAME_ENVELOPE_RESERVE_BYTES = 4096;

function jsonByteLength(value) {
  return Buffer.byteLength(JSON.stringify(value), 'utf-8');
}

function fitResultWithinByteBudget(
  result,
  maxBytes = MAX_STDIO_FRAME_BYTES - FRAME_ENVELOPE_RESERVE_BYTES,
) {
  if (!result || typeof result !== 'object') return result;
  if (jsonByteLength(result) <= maxBytes) return result;

  const structured =
    result.structuredContent && typeof result.structuredContent === 'object'
      ? result.structuredContent
      : null;

  // Deduplicate twin `content[0].text` + `structuredContent` copies so
  // payloads whose single-copy JSON fits under `maxBytes` pass intact.
  if (structured && !result.isError) {
    const deduped = {
      ...result,
      content: [{type: 'text', text: JSON.stringify(structured)}],
    };
    delete deduped.structuredContent;
    if (jsonByteLength(deduped) <= maxBytes) return deduped;
  }

  return {
    isError: true,
    content: [
      {
        type: 'text',
        text: `Stitch MCP tool result exceeded the ${maxBytes}-byte stdio frame limit and was omitted to keep the MCP session connected. Use file_get or canvas_show to inspect individual assets.`,
      },
    ],
  };
}

// Legacy multi-tenant wildcards and non-origin frameDomains tokens served by
// older upstream Stitch MCP releases. Strip/upgrade them defensively so
// forwarding `resources/read` upstream never regresses CSP or `clipboardWrite`
// during N-1 rollouts or backend rollbacks.
const LEGACY_WILDCARD_ORIGINS = new Set([
  'https://*.googleusercontent.com',
  'https://*.usercontent.google.com',
]);
const LEGACY_FRAME_TOKENS_TO_STRIP = new Set([
  "'self'",
  'blob:',
  'data:',
  'https://lh3.googleusercontent.com',
  'https://contribution.usercontent.google.com',
  ...LEGACY_WILDCARD_ORIGINS,
]);
const EXPLICIT_FIFE_AND_CONTRIB_ORIGINS = [
  'https://lh3.googleusercontent.com',
  'https://lh4.googleusercontent.com',
  'https://lh5.googleusercontent.com',
  'https://lh6.googleusercontent.com',
  'https://ci3.googleusercontent.com',
  'https://ci4.googleusercontent.com',
  'https://ci5.googleusercontent.com',
  'https://ci6.googleusercontent.com',
  'https://lh3.google.com',
  'https://lh4.google.com',
  'https://lh5.google.com',
  'https://lh6.google.com',
  'https://lh3.ggpht.com',
  'https://lh4.ggpht.com',
  'https://lh5.ggpht.com',
  'https://lh6.ggpht.com',
  'https://contribution.usercontent.google.com',
  'https://contribution-rt.usercontent.google.com',
  'https://contribution-qw.usercontent.google.com',
];
const FIFE_AUTH_REDIRECT_ORIGIN = 'https://*.fife.usercontent.google.com';

function replaceLegacyWildcards(domains, replacements) {
  if (!Array.isArray(domains)) return domains;
  if (!domains.some((d) => LEGACY_WILDCARD_ORIGINS.has(d))) {
    return domains;
  }
  const merged = [];
  const appendUnique = (origin) => {
    if (!merged.includes(origin)) merged.push(origin);
  };
  let inserted = false;
  for (const domain of domains) {
    if (LEGACY_WILDCARD_ORIGINS.has(domain)) {
      if (!inserted) {
        for (const replacement of replacements) appendUnique(replacement);
        inserted = true;
      }
      continue;
    }
    appendUnique(domain);
  }
  return merged;
}

function normalizeViewerUiMeta(meta) {
  const nextMeta = meta && typeof meta === 'object' ? {...meta} : {};
  const nextUi =
    nextMeta.ui && typeof nextMeta.ui === 'object' && !Array.isArray(nextMeta.ui)
      ? {...nextMeta.ui}
      : {};
  const nextCsp =
    nextUi.csp && typeof nextUi.csp === 'object' && !Array.isArray(nextUi.csp)
      ? {...nextUi.csp}
      : null;
  if (nextCsp) {
    if (Array.isArray(nextCsp.resourceDomains)) {
      nextCsp.resourceDomains = replaceLegacyWildcards(
        nextCsp.resourceDomains,
        EXPLICIT_FIFE_AND_CONTRIB_ORIGINS,
      );
    }
    if (Array.isArray(nextCsp.connectDomains)) {
      nextCsp.connectDomains = replaceLegacyWildcards(
        nextCsp.connectDomains,
        [...EXPLICIT_FIFE_AND_CONTRIB_ORIGINS, FIFE_AUTH_REDIRECT_ORIGIN],
      );
    }
    if (Array.isArray(nextCsp.frameDomains)) {
      nextCsp.frameDomains = nextCsp.frameDomains.filter(
        (d) => !LEGACY_FRAME_TOKENS_TO_STRIP.has(d),
      );
    }
    nextUi.csp = nextCsp;
  }
  const nextPermissions =
    nextUi.permissions &&
    typeof nextUi.permissions === 'object' &&
    !Array.isArray(nextUi.permissions)
      ? {...nextUi.permissions}
      : {};
  if (nextPermissions.clipboardWrite == null) {
    nextPermissions.clipboardWrite = {};
  }
  nextUi.permissions = nextPermissions;
  return {
    ...nextMeta,
    ui: nextUi,
  };
}

function patchViewerResourceMeta(result) {
  if (!result || typeof result !== 'object') return result;
  const next = {...result};
  let patchedAnyContentMeta = false;
  if (Array.isArray(next.contents)) {
    next.contents = next.contents.map((entry) => {
      if (!entry || typeof entry !== 'object') return entry;
      if (
        !entry._meta ||
        typeof entry._meta !== 'object' ||
        Array.isArray(entry._meta) ||
        !entry._meta.ui ||
        typeof entry._meta.ui !== 'object' ||
        Array.isArray(entry._meta.ui)
      ) {
        return entry;
      }
      patchedAnyContentMeta = true;
      return {
        ...entry,
        _meta: normalizeViewerUiMeta(entry._meta),
      };
    });
  }
  const topLevelMeta =
    next._meta &&
    typeof next._meta === 'object' &&
    !Array.isArray(next._meta)
      ? next._meta
      : null;
  const hasTopLevelUi = Boolean(
    topLevelMeta?.ui &&
      typeof topLevelMeta.ui === 'object' &&
      !Array.isArray(topLevelMeta.ui),
  );
  if (hasTopLevelUi) {
    next._meta = normalizeViewerUiMeta(topLevelMeta);
  } else if (patchedAnyContentMeta) {
    const contentMeta = next.contents.find(
      (entry) =>
        entry?._meta?.ui &&
        typeof entry._meta.ui === 'object' &&
        !Array.isArray(entry._meta.ui),
    )?._meta;
    next._meta = topLevelMeta
      ? {...topLevelMeta, ...contentMeta}
      : contentMeta;
  } else {
    next._meta = normalizeViewerUiMeta(topLevelMeta);
  }
  return next;
}

/**
 * Maps `/mcp` or `/mcp/v2` (with optional trailing slash) to the sibling
 * `/mcp/v1` endpoint. Returns `''` for URLs already ending in `/mcp/v1` or any
 * other path so only V2 (or post-flip `/mcp`) endpoints bridge to V1.
 */
function resolveSiblingV1McpUrl(mcpUrl) {
  const trimmed = String(mcpUrl || '').trim();
  if (!/\/mcp(?:\/v2)?\/?$/.test(trimmed)) return '';
  return trimmed.replace(/\/mcp(?:\/v2)?\/?$/, '/mcp/v1');
}

/**
 * Returns the sibling V1 `/mcp/v1` endpoint when the MCP App viewer calls a
 * read-only legacy V1 tool (`download_file`, `list_screens`, or
 * `list_design_systems`) against a `/mcp/v2` (or post-flip `/mcp`) endpoint
 * that does not expose it natively. Registered in `getToolsList()` with
 * `_meta.ui.visibility: ['app']` so Antigravity allows iframe calls while
 * keeping these tools hidden from models.
 */
function resolveV1ReadBridgeUrl(toolName, toolArgs, env = process.env) {
  if (!V1_READ_BRIDGE_TOOL_NAMES.has(toolName)) return '';
  const hasUpstreamTool =
    Array.isArray(cachedUpstreamTools) &&
    cachedUpstreamTools.some((t) => t?.name === toolName);
  if (hasUpstreamTool) return '';
  if (toolName === 'download_file') {
    const fileName =
      typeof toolArgs?.name === 'string' ? toolArgs.name.trim() : '';
    if (!V1_DOWNLOAD_FILE_NAME_RE.test(fileName)) return '';
  } else {
    if (
      typeof toolArgs?.project_id !== 'string' ||
      !V1_PROJECT_ID_RE.test(toolArgs.project_id)
    ) {
      return '';
    }
  }
  return resolveSiblingV1McpUrl(resolveStitchMcpUrl(env));
}

async function handleResourcesTemplatesList() {
  const outcome = await callUpstreamMcp('resources/templates/list', {}, 15_000);
  if (
    !outcome?.error &&
    Array.isArray(outcome?.result?.resourceTemplates)
  ) {
    return {resourceTemplates: outcome.result.resourceTemplates};
  }
  return {resourceTemplates: []};
}

async function handleResourcesRead(params) {
  const uri = String(params?.uri || '').trim();
  const isViewer = uri === PROJECT_VIEWER_URI;
  if (!isViewer && !STITCH_PROJECT_FILE_URI_RE.test(uri)) {
    return {
      error: {
        code: -32602,
        message: `Unknown MCP UI resource URI: ${uri}`,
      },
    };
  }

  const outcome = await callUpstreamMcp('resources/read', {uri}, 25_000);
  if (outcome?.error) {
    return {error: outcome.error};
  }
  if (
    !outcome?.result ||
    !Array.isArray(outcome.result.contents) ||
    outcome.result.contents.length === 0
  ) {
    return {
      error: {
        code: -32603,
        message: 'Stitch MCP upstream resources/read returned an empty resource.',
      },
    };
  }
  return {
    result: isViewer ? patchViewerResourceMeta(outcome.result) : outcome.result,
  };
}

function sendJsonRpc(message) {
  const line = `${JSON.stringify(message)}\n`;
  if (Buffer.byteLength(line, 'utf-8') <= MAX_STDIO_FRAME_BYTES) {
    process.stdout.write(line);
    return;
  }

  if (
    message &&
    typeof message === 'object' &&
    message.error &&
    typeof message.error === 'object'
  ) {
    const bounded = {
      jsonrpc: '2.0',
      id: message.id,
      error: {
        code: message.error.code ?? -32603,
        message: String(message.error.message || 'Unknown error').slice(
          0,
          4096,
        ),
      },
    };
    const boundedLine = `${JSON.stringify(bounded)}\n`;
    if (Buffer.byteLength(boundedLine, 'utf-8') <= MAX_STDIO_FRAME_BYTES) {
      process.stdout.write(boundedLine);
      return;
    }
  }

  const fallback = {
    jsonrpc: '2.0',
    id: message?.id ?? null,
    error: {
      code: -32603,
      message: `Stitch MCP response exceeded ${MAX_STDIO_FRAME_BYTES} bytes and was omitted to keep the stdio transport connected.`,
    },
  };
  process.stdout.write(`${JSON.stringify(fallback)}\n`);
}

const inFlightRequestAbortControllers = new Map();

function sendProgressNotification(progressToken, progress, total, message) {
  if (
    progressToken === undefined ||
    progressToken === null ||
    progressToken === ''
  ) {
    return;
  }
  sendJsonRpc({
    jsonrpc: '2.0',
    method: 'notifications/progress',
    params: {
      progressToken,
      progress,
      ...(Number.isFinite(total) ? {total} : {}),
      ...(message ? {message} : {}),
    },
  });
}

function sleepWithAbort(ms, signal) {
  if (ms <= 0 || signal?.aborted) {
    return Promise.resolve();
  }
  return new Promise((resolve) => {
    const onAbort = () => {
      clearTimeout(timer);
      resolve();
    };
    const timer = setTimeout(() => {
      signal?.removeEventListener('abort', onAbort);
      resolve();
    }, ms);
    if (typeof timer.unref === 'function') {
      timer.unref();
    }
    signal?.addEventListener('abort', onAbort, {once: true});
  });
}

function getExplicitWaitForCompletion(args) {
  if (!args || typeof args !== 'object') return undefined;
  if (typeof args.wait_for_completion === 'boolean') {
    return args.wait_for_completion;
  }
  if (typeof args.waitForCompletion === 'boolean') {
    return args.waitForCompletion;
  }
  return undefined;
}

function extractOutcomeErrorText(outcome) {
  if (typeof outcome?.error?.message === 'string' && outcome.error.message) {
    return outcome.error.message;
  }
  if (outcome?.result?.isError && Array.isArray(outcome.result.content)) {
    const firstText = outcome.result.content.find(
      (c) => c?.type === 'text' && typeof c.text === 'string',
    )?.text;
    if (firstText) return firstText;
  }
  return '';
}

function isFatalTurnPollError(outcome) {
  if (!outcome) return false;
  if (outcome.error?.code === API_KEY_UNAVAILABLE_CODE) return true;
  if (
    outcome.error?.data?.reason === 'API_KEY_UNAVAILABLE' ||
    outcome.error?.data?.reason === 'UNTRUSTED_MCP_URL'
  ) {
    return true;
  }
  if (
    outcome.httpStatus === 401 ||
    outcome.httpStatus === 403 ||
    outcome.httpStatus === 404
  ) {
    return true;
  }
  const errText = extractOutcomeErrorText(outcome);
  return /NOT_FOUND|PERMISSION_DENIED|UNAUTHENTICATED/i.test(errText);
}

function extractConversationId(raw) {
  if (typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  if (!trimmed) return '';
  const fullMatch = /^projects\/[^/]+\/conversations\/([^/]+)/.exec(trimmed);
  if (fullMatch) return fullMatch[1];
  const shortMatch = /^conversations\/([^/]+)/.exec(trimmed);
  if (shortMatch) return shortMatch[1];
  return trimmed;
}

function parseConversationMessageName(name) {
  if (typeof name !== 'string') {
    return {projectId: '', conversationId: '', messageId: ''};
  }
  const m =
    /^projects\/([^/]+)\/conversations\/([^/]+)\/messages\/([^/]+)$/.exec(
      name.trim(),
    );
  if (!m) {
    return {projectId: '', conversationId: '', messageId: ''};
  }
  return {projectId: m[1], conversationId: m[2], messageId: m[3]};
}

function resolveTurnMessageOutcome(
  messages,
  userMessageId,
  {projectId, conversationId},
) {
  if (!userMessageId) {
    return {done: false};
  }
  const relevant = [];
  for (const msg of messages) {
    if (!msg || typeof msg !== 'object') continue;
    if (msg.sender === 'USER') continue;
    const msgUserId = String(
      msg.userMessageId ?? msg.user_message_id ?? '',
    ).trim();
    if (msgUserId !== userMessageId) continue;
    relevant.push(msg);
  }

  for (const msg of relevant) {
    if (msg.sender !== 'AGENT') continue;
    const payload =
      msg.payload && typeof msg.payload === 'object' ? msg.payload : {};
    if (payload.cancelled === true) {
      return {
        done: true,
        errorText: `Stitch generation was cancelled in conversation ${conversationId} (projects/${projectId}).`,
      };
    }
    if (
      payload.type === 'function_call' &&
      typeof payload.name === 'string' &&
      payload.name.trim()
    ) {
      return {
        done: true,
        errorText: `Stitch turn in conversation ${conversationId} (projects/${projectId}) paused waiting for client function call "${payload.name.trim()}".`,
      };
    }
    const rawMarkdown = payload.response_markdown ?? payload.text;
    if (
      payload.type === 'message_completed' ||
      typeof rawMarkdown === 'string'
    ) {
      const text = typeof rawMarkdown === 'string' ? rawMarkdown : '';
      const responseText =
        text === 'Message execution completed.' ? '' : text;
      return {done: true, responseText};
    }
  }

  for (const msg of relevant) {
    if (msg.sender !== 'SYSTEM') continue;
    const payload =
      msg.payload && typeof msg.payload === 'object' ? msg.payload : {};
    const errMsg = String(
      payload.message ?? payload.error ?? payload.text ?? 'Agent turn failed.',
    ).trim();
    return {
      done: true,
      errorText: `Stitch generation failed in conversation ${conversationId} (projects/${projectId}): ${errMsg || 'Agent turn failed.'}`,
    };
  }

  return {done: false};
}

function buildCompletedSendMessageResult(
  dispatchPayload,
  responseText,
  {projectId, conversationId},
) {
  const useCamelCase =
    'conversationId' in dispatchPayload ||
    'conversationMessage' in dispatchPayload ||
    'projectId' in dispatchPayload ||
    'responseText' in dispatchPayload;
  const structuredContent = {
    ...dispatchPayload,
    ...(useCamelCase
      ? {
          projectId: dispatchPayload.projectId || projectId,
          conversationId: dispatchPayload.conversationId || conversationId,
          responseText,
        }
      : {
          project_id: dispatchPayload.project_id || projectId,
          conversation_id: dispatchPayload.conversation_id || conversationId,
          response_text: responseText,
        }),
  };
  return {
    content: [{type: 'text', text: JSON.stringify(structuredContent)}],
    structuredContent,
  };
}

async function pollConversationState(
  projectId,
  conversationId,
  signal,
  deadlineMs,
) {
  const remainingMs = deadlineMs - Date.now();
  if (remainingMs <= 0) {
    return {timedOut: true};
  }
  const outcome = await callUpstreamMcp(
    'tools/call',
    {
      name: 'conversation_list',
      arguments: {
        project_id: projectId,
        page_size: 50,
        filter: 'state = ACTIVE',
        order_by: 'update_time desc',
      },
    },
    Math.min(TURN_POLL_RPC_TIMEOUT_MS, remainingMs),
    signal,
  );
  if (signal?.aborted) {
    return {aborted: true};
  }
  if (outcome?.error || outcome?.result?.isError) {
    return {errorOutcome: outcome};
  }
  const payload = extractStructuredPayload(outcome?.result) || {};
  const conversations = Array.isArray(payload.conversations)
    ? payload.conversations
    : [];
  const active = conversations.some((conv) => {
    if (!conv || typeof conv !== 'object') return false;
    const cid = extractConversationId(
      conv.name || conv.conversationId || conv.conversation_id || '',
    );
    return cid === conversationId && conv.state === 'ACTIVE';
  });
  return {active};
}

async function pollTurnMessages(
  projectId,
  conversationId,
  userMessageId,
  signal,
  deadlineMs,
) {
  const remainingMs = deadlineMs - Date.now();
  if (remainingMs <= 0) {
    return {timedOut: true};
  }
  const outcome = await callUpstreamMcp(
    'tools/call',
    {
      name: 'conversation_list_messages',
      arguments: {
        project_id: projectId,
        conversation_id: conversationId,
        page_size: 50,
        order_by: 'create_time desc',
      },
    },
    Math.min(TURN_POLL_RPC_TIMEOUT_MS, remainingMs),
    signal,
  );
  if (signal?.aborted) {
    return {aborted: true};
  }
  if (outcome?.error || outcome?.result?.isError) {
    return {errorOutcome: outcome};
  }
  const payload = extractStructuredPayload(outcome?.result) || {};
  const messages = Array.isArray(payload.conversationMessages)
    ? payload.conversationMessages
    : Array.isArray(payload.conversation_messages)
      ? payload.conversation_messages
      : [];
  return resolveTurnMessageOutcome(messages, userMessageId, {
    projectId,
    conversationId,
  });
}

function buildTurnPollErrorResult(projectId, conversationId, reason) {
  return {
    result: {
      isError: true,
      content: [
        {
          type: 'text',
          text:
            `Failed while polling Stitch turn in conversation ${conversationId} ` +
            `(projects/${projectId}): ${reason}. Do not resend the same prompt; ` +
            `call conversation_list_messages (conversation_id: "${conversationId}") ` +
            'or canvas_list to check whether the turn finished.',
        },
      ],
    },
  };
}

async function handleConversationSendMessage(
  toolArgs,
  {progressToken, signal} = {},
) {
  const args = toolArgs && typeof toolArgs === 'object' ? toolArgs : {};
  if (getExplicitWaitForCompletion(args) === false) {
    return callUpstreamMcp(
      'tools/call',
      {name: 'conversation_send_message', arguments: args},
      UPSTREAM_TIMEOUT_MS,
      signal,
    );
  }

  const asyncArgs = {...args};
  delete asyncArgs.waitForCompletion;
  asyncArgs.wait_for_completion = false;

  const startedAtMs = Date.now();
  const dispatchOutcome = await callUpstreamMcp(
    'tools/call',
    {name: 'conversation_send_message', arguments: asyncArgs},
    UPSTREAM_TIMEOUT_MS,
    signal,
  );
  if (signal?.aborted) {
    return {aborted: true};
  }

  if (
    dispatchOutcome?.error?.code === -32602 &&
    /wait_for_completion/i.test(dispatchOutcome.error.message || '')
  ) {
    const syncArgs = {...args};
    delete syncArgs.wait_for_completion;
    delete syncArgs.waitForCompletion;
    return callUpstreamMcp(
      'tools/call',
      {name: 'conversation_send_message', arguments: syncArgs},
      UPSTREAM_TIMEOUT_MS,
      signal,
    );
  }

  if (dispatchOutcome?.error || dispatchOutcome?.result?.isError) {
    return dispatchOutcome;
  }

  const dispatchPayload = extractStructuredPayload(dispatchOutcome?.result);
  if (!dispatchPayload || typeof dispatchPayload !== 'object') {
    return dispatchOutcome;
  }

  const immediateResponseText =
    typeof dispatchPayload.responseText === 'string'
      ? dispatchPayload.responseText
      : typeof dispatchPayload.response_text === 'string'
        ? dispatchPayload.response_text
        : '';
  if (immediateResponseText.trim() !== '') {
    return dispatchOutcome;
  }

  const convMsg =
    dispatchPayload.conversationMessage ?? dispatchPayload.conversation_message;
  const parsedName = parseConversationMessageName(convMsg?.name);
  const projectId = stripProjectsPrefix(
    String(
      dispatchPayload.projectId ||
        dispatchPayload.project_id ||
        parsedName.projectId ||
        extractProjectId(args) ||
        '',
    ),
  );
  const conversationId = extractConversationId(
    String(
      dispatchPayload.conversationId ||
        dispatchPayload.conversation_id ||
        parsedName.conversationId ||
        args.conversation_id ||
        args.conversationId ||
        '',
    ),
  );
  const userMessageId = String(
    convMsg?.userMessageId ??
      convMsg?.user_message_id ??
      parsedName.messageId ??
      '',
  ).trim();

  if (!projectId || !conversationId || !userMessageId) {
    return dispatchOutcome;
  }

  const pollIntervalMs = resolvePositiveIntEnv(
    'STITCH_TURN_POLL_INTERVAL_MS',
    DEFAULT_TURN_POLL_INTERVAL_MS,
  );
  const pollTimeoutMs = resolvePositiveIntEnv(
    'STITCH_TURN_POLL_TIMEOUT_MS',
    DEFAULT_TURN_POLL_TIMEOUT_MS,
  );
  const deadlineMs = startedAtMs + pollTimeoutMs;
  let totalTicks = Math.max(2, Math.ceil(pollTimeoutMs / pollIntervalMs));
  let progressTick = 0;
  let consecutiveErrors = 0;
  let idleWithoutMessagePolls = 0;

  const handlePollError = (
    errorOutcome,
    fallbackMsg,
    retryLabel,
    elapsedSec,
  ) => {
    const fatal = isFatalTurnPollError(errorOutcome);
    if (Date.now() >= deadlineMs && !fatal) {
      return {action: 'break'};
    }
    const reason = extractOutcomeErrorText(errorOutcome) || fallbackMsg;
    if (fatal) {
      return {
        action: 'return',
        outcome: buildTurnPollErrorResult(projectId, conversationId, reason),
      };
    }
    consecutiveErrors += 1;
    if (consecutiveErrors >= MAX_CONSECUTIVE_TURN_POLL_ERRORS) {
      return {
        action: 'return',
        outcome: buildTurnPollErrorResult(projectId, conversationId, reason),
      };
    }
    sendProgressNotification(
      progressToken,
      progressTick,
      totalTicks,
      `Stitch turn still running (${elapsedSec}s elapsed; retrying ${retryLabel})...`,
    );
    return {action: 'continue'};
  };

  sendProgressNotification(
    progressToken,
    0,
    totalTicks,
    `Stitch generation started (conversation ${conversationId}); waiting for completion...`,
  );

  while (Date.now() < deadlineMs) {
    const remainingBeforeSleepMs = deadlineMs - Date.now();
    if (remainingBeforeSleepMs <= 0) {
      break;
    }
    await sleepWithAbort(
      Math.min(pollIntervalMs, remainingBeforeSleepMs),
      signal,
    );
    if (signal?.aborted) {
      return {aborted: true};
    }
    if (Date.now() >= deadlineMs) {
      break;
    }

    progressTick += 1;
    if (progressTick >= totalTicks) {
      totalTicks = progressTick + 1;
    }
    const elapsedSec = Math.max(
      0,
      Math.round((Date.now() - startedAtMs) / 1000),
    );

    const stateRes = await pollConversationState(
      projectId,
      conversationId,
      signal,
      deadlineMs,
    );
    if (stateRes.aborted || signal?.aborted) {
      return {aborted: true};
    }
    if (stateRes.timedOut) {
      break;
    }
    if (stateRes.errorOutcome) {
      const errAction = handlePollError(
        stateRes.errorOutcome,
        'conversation_list failed',
        'status check',
        elapsedSec,
      );
      if (errAction.action === 'break') break;
      if (errAction.action === 'return') return errAction.outcome;
      continue;
    }

    if (stateRes.active) {
      // Only an ACTIVE status check proves progress here. When the turn is
      // idle, the counter resets after `pollTurnMessages` succeeds below, so
      // repeated message-fetch errors still hit MAX_CONSECUTIVE_TURN_POLL_ERRORS.
      consecutiveErrors = 0;
      sendProgressNotification(
        progressToken,
        progressTick,
        totalTicks,
        `Stitch turn still generating (${elapsedSec}s elapsed)...`,
      );
      continue;
    }

    const msgRes = await pollTurnMessages(
      projectId,
      conversationId,
      userMessageId,
      signal,
      deadlineMs,
    );
    if (msgRes.aborted || signal?.aborted) {
      return {aborted: true};
    }
    if (msgRes.timedOut) {
      break;
    }
    if (msgRes.errorOutcome) {
      const errAction = handlePollError(
        msgRes.errorOutcome,
        'conversation_list_messages failed',
        'message fetch',
        elapsedSec,
      );
      if (errAction.action === 'break') break;
      if (errAction.action === 'return') return errAction.outcome;
      continue;
    }
    consecutiveErrors = 0;

    if (msgRes.done) {
      sendProgressNotification(
        progressToken,
        totalTicks,
        totalTicks,
        msgRes.errorText
          ? 'Stitch turn finished with an error.'
          : 'Stitch turn completed.',
      );
      if (msgRes.errorText) {
        return {
          result: {
            isError: true,
            content: [{type: 'text', text: msgRes.errorText}],
          },
        };
      }
      return {
        result: buildCompletedSendMessageResult(
          dispatchPayload,
          msgRes.responseText,
          {projectId, conversationId},
        ),
      };
    }

    idleWithoutMessagePolls += 1;
    if (idleWithoutMessagePolls > MAX_IDLE_MESSAGE_GRACE_POLLS) {
      sendProgressNotification(
        progressToken,
        totalTicks,
        totalTicks,
        'Stitch turn became idle without a recorded reply.',
      );
      return {
        result: {
          isError: true,
          content: [
            {
              type: 'text',
              text:
                `Stitch conversation ${conversationId} (projects/${projectId}) ` +
                'became idle without a recorded turn reply. Call ' +
                `conversation_list_messages (conversation_id: "${conversationId}") ` +
                'or canvas_list to inspect the project state.',
            },
          ],
        },
      };
    }

    sendProgressNotification(
      progressToken,
      progressTick,
      totalTicks,
      `Stitch turn finalizing (${elapsedSec}s elapsed)...`,
    );
  }

  return {
    result: {
      isError: true,
      content: [
        {
          type: 'text',
          text:
            `Stitch generation in conversation ${conversationId} (projects/${projectId}) ` +
            `is still running after ${Math.round(pollTimeoutMs / 1000)}s. Do not resend ` +
            'the same prompt; call conversation_list / conversation_list_messages ' +
            `(conversation_id: "${conversationId}") or canvas_list to check completion.`,
        },
      ],
    },
  };
}


const {
  handleProbe: handleContextProbe,
  handleSearch: handleContextSearch,
  handleResolveUri: handleContextResolveUri,
} = createContextProviderHandlers({
  callUpstreamMcp,
  extractStructuredPayload,
  resolveStitchMcpUrl,
  isTrustedStitchMcpUrl,
  resolveUpstreamAuthHeaders,
  apiKeyUnavailableCode: API_KEY_UNAVAILABLE_CODE,
  parseTimestampMs,
});

async function handleRequest(msg) {
  const {id, method, params} = msg;

  switch (method) {
    case 'initialize':
      return sendJsonRpc({
        jsonrpc: '2.0',
        id,
        result: {
          protocolVersion:
            typeof params?.protocolVersion === 'string' && params.protocolVersion
              ? params.protocolVersion
              : PROTOCOL_VERSION,
          capabilities: {
            tools: {},
            resources: {},
          },
          serverInfo: {
            name: 'stitch.googleapis.com',
            version: '2.0.0',
          },
        },
      });

    case 'ping':
      return sendJsonRpc({jsonrpc: '2.0', id, result: {}});

    case 'resources/list':
      return sendJsonRpc({
        jsonrpc: '2.0',
        id,
        result: {
          resources: [
            {
              name: 'project_viewer',
              title: 'Stitch Project Viewer',
              description:
                'Interactive UI dashboard for previewing Stitch projects, design themes, and screens.',
              uri: PROJECT_VIEWER_URI,
              mimeType: MCP_APP_MIME_TYPE,
            },
          ],
        },
      });

    case 'resources/templates/list': {
      const result = await handleResourcesTemplatesList();
      return sendJsonRpc({
        jsonrpc: '2.0',
        id,
        result,
      });
    }

    case 'resources/read': {
      const outcome = await handleResourcesRead(params);
      if (outcome.error) {
        return sendJsonRpc({jsonrpc: '2.0', id, error: outcome.error});
      }
      return sendJsonRpc({jsonrpc: '2.0', id, result: outcome.result});
    }

    case 'exa.plugin_context_pb.ContextProviderService/Probe':
    case 'exa.plugin_context_pb.ContextProviderService/Search':
    case 'exa.plugin_context_pb.ContextProviderService/ResolveUri': {
      const controller = new AbortController();
      inFlightRequestAbortControllers.set(id, controller);
      let result;
      try {
        if (method === 'exa.plugin_context_pb.ContextProviderService/Probe') {
          result = await handleContextProbe(params);
        } else if (
          method === 'exa.plugin_context_pb.ContextProviderService/Search'
        ) {
          result = await handleContextSearch(params, {
            signal: controller.signal,
          });
        } else {
          result = await handleContextResolveUri(params, {
            signal: controller.signal,
          });
        }
      } finally {
        inFlightRequestAbortControllers.delete(id);
      }
      if (result?.aborted || controller.signal.aborted) {
        return;
      }
      return sendJsonRpc({jsonrpc: '2.0', id, result});
    }

    case 'tools/list': {
      const outcome = await getToolsList();
      if (outcome.error) {
        return sendJsonRpc({jsonrpc: '2.0', id, error: outcome.error});
      }
      return sendJsonRpc({jsonrpc: '2.0', id, result: outcome.result});
    }

    case 'tools/call': {
      const toolName = String(params?.name || '').trim();
      const toolArgs = params?.arguments ?? {};
      if (toolName === 'project_preview') {
        const result = fitResultWithinByteBudget(
          await handleProjectPreview(toolArgs),
        );
        return sendJsonRpc({jsonrpc: '2.0', id, result});
      }
      if (toolName === 'project_open') {
        const result = fitResultWithinByteBudget(
          await handleProjectOpen(toolArgs),
        );
        return sendJsonRpc({jsonrpc: '2.0', id, result});
      }
      if (toolName === 'project_open_file') {
        const result = fitResultWithinByteBudget(
          handleProjectOpenFile(toolArgs),
        );
        return sendJsonRpc({jsonrpc: '2.0', id, result});
      }
      if (toolName === 'canvas_punctual_poll') {
        const result = fitResultWithinByteBudget(
          await handleCanvasPunctualPoll(toolArgs),
        );
        return sendJsonRpc({jsonrpc: '2.0', id, result});
      }
      let outcome;
      if (toolName === 'conversation_send_message') {
        const controller = new AbortController();
        inFlightRequestAbortControllers.set(id, controller);
        try {
          outcome = await handleConversationSendMessage(toolArgs, {
            progressToken: params?._meta?.progressToken,
            signal: controller.signal,
          });
        } finally {
          inFlightRequestAbortControllers.delete(id);
        }
        if (outcome?.aborted || controller.signal.aborted) {
          return;
        }
      } else {
        const v1ReadBridgeUrl = resolveV1ReadBridgeUrl(toolName, toolArgs);
        outcome = await callUpstreamMcp(
          'tools/call',
          {
            name: toolName,
            arguments: toolArgs,
          },
          UPSTREAM_TIMEOUT_MS,
          null,
          v1ReadBridgeUrl,
        );
      }
      if (outcome.error) {
        return sendJsonRpc({
          jsonrpc: '2.0',
          id,
          error: normalizeUpstreamToolCallError(toolName, outcome.error),
        });
      }
      finalizeToolOutcome(toolName, toolArgs, outcome.result);
      const boundedResult = fitResultWithinByteBudget(outcome.result);
      return sendJsonRpc({jsonrpc: '2.0', id, result: boundedResult});
    }

    default:
      return sendJsonRpc({
        jsonrpc: '2.0',
        id,
        error: {
          code: -32601,
          message: `Method not found: ${method}`,
        },
      });
  }
}

const rl = createInterface({
  input: process.stdin,
  crlfDelay: Infinity,
});

rl.on('line', (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let msg;
  try {
    msg = JSON.parse(trimmed);
  } catch (err) {
    console.error(`[stitch-mcp] invalid JSON-RPC line: ${err?.message || err}`);
    return;
  }
  if (!msg || typeof msg !== 'object') return;
  // stdiorpc cancel frame for persistent ContextProviderService requests:
  // `{"id": N, "cancel": true}` aborts in-flight work without answering.
  if (msg.cancel === true) {
    if (msg.id !== undefined && msg.id !== null) {
      const controller = inFlightRequestAbortControllers.get(msg.id);
      if (controller) {
        controller.abort(new Error('Request cancelled by client'));
        inFlightRequestAbortControllers.delete(msg.id);
      }
    }
    return;
  }
  // Notifications (e.g. `notifications/initialized`, `notifications/cancelled`)
  // have no `id` and expect no response.
  if (msg.id === undefined || msg.id === null) {
    if (
      msg.method === 'notifications/cancelled' &&
      msg.params &&
      msg.params.requestId !== undefined &&
      msg.params.requestId !== null
    ) {
      const controller = inFlightRequestAbortControllers.get(
        msg.params.requestId,
      );
      if (controller) {
        controller.abort(
          new Error(String(msg.params.reason || 'Request cancelled by client')),
        );
      }
    }
    return;
  }
  handleRequest(msg).catch((err) => {
    sendJsonRpc({
      jsonrpc: '2.0',
      id: msg.id,
      error: {
        code: -32603,
        message: err?.message || String(err),
      },
    });
  });
});

process.stdin.on('end', () => {
  for (const controller of inFlightRequestAbortControllers.values()) {
    controller.abort(new Error('stdin closed'));
  }
  inFlightRequestAbortControllers.clear();
  process.exit(0);
});
