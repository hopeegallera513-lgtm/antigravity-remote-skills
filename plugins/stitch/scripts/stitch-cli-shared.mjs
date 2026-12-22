/**
 * Shared zero-dependency Stitch CLI flag tables, `@google/stitch` verb-first
 * argument parser, safe URL/credential helpers, and `cli_sync_state.json`
 * path/update helpers used across `stitch-cli.mjs` and `mcp_server.mjs`.
 */

import {
  existsSync,
  mkdirSync,
  readFileSync,
  renameSync,
  unlinkSync,
  writeFileSync,
} from 'node:fs';
import {homedir} from 'node:os';
import {dirname, join} from 'node:path';

export const MAX_TRACKED_PROJECTS = 32;

/**
 * Value-taking flags for `@google/stitch` (v0.13.0+).
 * Note: `--json` is dual-mode in `@google/stitch` (a boolean output flag OR a
 * JSON payload flag when followed by a `{...}`/`[...]` literal), so it is
 * handled explicitly in `parseStitchCliArgs` rather than listed here.
 */
export const VALUE_FLAGS = new Set([
  '--api-key',
  '--access-token',
  '--base-url',
  '--endpoint',
  '--api-url',
  '--format',
  '--color',
  '--fields',
  '--limit',
  '--id',
  '--workspace',
  '-w',
  '--cwd',
  '--project',
  '--project-id',
  '-p',
  '--new-project',
  '--screen',
  '--screen-id',
  '-s',
  '--design-system',
  '--design-system-id',
  '--title',
  '--name',
  '--description',
  '--prompt',
  '--device',
  '--device-type',
  '--deviceType',
  '-d',
  '--model',
  '--count',
  '--variants',
  '--variant-count',
  '--creative-range',
  '--aspects',
  '--output',
  '-o',
  '--out',
  '--input',
  '-i',
  '--file',
  '-f',
  '--dir',
  '--directory',
  '--viewport',
  '--width',
  '--height',
  '--wait',
  '--wait-for',
  '--wait-until',
  '--network-idle-time',
  '--settle-timeout',
  '--timeout',
  '--prepare',
  '--storage',
  '--auth',
  '--origin',
  '--host',
  '--url',
  '--port',
  '--page',
  '--screenshot',
  '--header',
  '--cookie',
  '--route',
  '--routes',
  '--page-size',
  '--page-token',
  '--filter',
  '--order-by',
]);

export const KNOWN_VERBS = new Set([
  'find',
  'get',
  'create',
  'edit',
  'generate',
  'delete',
  'upload',
  'capture',
  'download',
  'url',
  'help',
]);

export const KNOWN_NOUNS = new Set([
  'project',
  'projects',
  'screen',
  'screens',
  'design-system',
  'design-systems',
  'design',
  'variant',
  'variants',
  'workspace',
  'workspaces',
  'loop',
  'loops',
  'context',
  'contexts',
  'file',
  'files',
  'skill',
  'skills',
  'webhook',
  'webhooks',
  'connection',
  'connections',
  'status',
  'routes',
  'browser',
  'port',
]);

export const MUTATING_VERBS = new Set([
  'create',
  'edit',
  'generate',
  'upload',
  'delete',
]);

export const DESTRUCTIVE_VERBS = new Set(['delete']);

const FORBIDDEN_RESOURCE_SEGMENTS = new Set([
  '.',
  '..',
  '__proto__',
  'constructor',
  'prototype',
]);

export function sanitizeResourceSegment(raw) {
  if (!raw || typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  if (!trimmed || /^[<{$]/.test(trimmed)) return '';
  if (FORBIDDEN_RESOURCE_SEGMENTS.has(trimmed.toLowerCase())) return '';
  return /^[A-Za-z0-9._-]+$/.test(trimmed) ? trimmed : '';
}

export function stripProjectsPrefix(raw) {
  if (!raw || typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  const urlMatch = /\/projects\/([^/?#\s]+)/.exec(trimmed);
  if (urlMatch) return sanitizeResourceSegment(urlMatch[1]);
  const match = /^projects\/([^/\s]+)/.exec(trimmed);
  return sanitizeResourceSegment(match ? match[1] : trimmed);
}

export function stripScreenOrNodePrefix(raw) {
  if (!raw || typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  const fullMatch = /\/(?:screens|canvasNodes)\/([^/?#\s]+)$/.exec(trimmed);
  if (fullMatch) return sanitizeResourceSegment(fullMatch[1]);
  const shortMatch = /^(?:screens|canvasNodes)\/([^/?#\s]+)$/.exec(trimmed);
  if (shortMatch) return sanitizeResourceSegment(shortMatch[1]);
  return sanitizeResourceSegment(trimmed);
}

/**
 * Resolves the target `{projectId, screenId}` for a mutating `@google/stitch`
 * CLI invocation from parsed args, command output IDs, and environment.
 */
export function resolveCliMutationTargetIds(
  parsed,
  outputIds = {},
  env = process.env,
) {
  const isCreateProject =
    parsed?.verb === 'create' && parsed?.noun === 'project';
  const isProjectScopedPositional =
    parsed?.noun === 'project' || (parsed?.verb === 'delete' && !parsed?.noun);
  const positionalPid = isProjectScopedPositional
    ? stripProjectsPrefix(parsed?.idFlag || parsed?.restArgs?.[0] || '')
    : '';
  const envPid = stripProjectsPrefix(env?.STITCH_PROJECT_ID || '');
  const projectId = isCreateProject
    ? outputIds?.projectId || parsed?.projectId || envPid
    : outputIds?.projectId ||
      parsed?.projectFlag ||
      positionalPid ||
      parsed?.projectId ||
      envPid;

  const isScreenScopedPositional =
    parsed?.noun === 'screen' || parsed?.noun === 'variant';
  const positionalSid = isScreenScopedPositional
    ? stripScreenOrNodePrefix(parsed?.idFlag || parsed?.restArgs?.[0] || '')
    : '';
  const screenId =
    outputIds?.screenId || parsed?.screenFlag || positionalSid || '';

  return {projectId, screenId};
}

export function resolveHomeDir(env = process.env) {
  const fromEnv = (env.HOME || env.USERPROFILE || '').trim();
  if (fromEnv) return fromEnv;
  try {
    return homedir();
  } catch {
    return '';
  }
}

export function resolveConfigDir(
  env = process.env,
  homeDir = resolveHomeDir(env),
) {
  const explicit = (
    env.ANTIGRAVITY_CONFIG_DIR ||
    env.GEMINI_CONFIG_DIR ||
    ''
  ).trim();
  if (explicit) return explicit;
  if (homeDir) return join(homeDir, '.gemini', 'config');
  const appData = (env.APPDATA || env.LOCALAPPDATA || '').trim();
  return appData ? join(appData, 'Antigravity') : '';
}

/**
 * Resolves the canonical CLI sync state file path shared between the MCP server
 * and CLI launcher on macOS, Linux, and Windows. Prefers explicit
 * `STITCH_CLI_SYNC_FILE`, then `PLUGIN_DATA`, then
 * `<ANTIGRAVITY_APP_DATA_DIR>/plugin_data/stitch/cli_sync_state.json`, then
 * the config directory fallback.
 */
export function resolveSyncFilePath(env = process.env) {
  const explicit = (env.STITCH_CLI_SYNC_FILE || '').trim();
  if (explicit) return explicit;
  const pluginData = (env.PLUGIN_DATA || '').trim();
  if (pluginData) return join(pluginData, 'cli_sync_state.json');
  const appDataDir = (env.ANTIGRAVITY_APP_DATA_DIR || '').trim();
  if (appDataDir) {
    return join(appDataDir, 'plugin_data', 'stitch', 'cli_sync_state.json');
  }
  const configDir =
    resolveConfigDir(env) || join(homedir(), '.gemini', 'config');
  return join(configDir, 'stitch-data', 'cli_sync_state.json');
}

export function isResolvedCredential(val) {
  if (!val || typeof val !== 'string') return false;
  const trimmed = val.trim();
  if (!trimmed) return false;
  if (trimmed.includes('\r') || trimmed.includes('\n')) return false;
  if (trimmed.includes('${') || /^<[^>]+>$/.test(trimmed)) return false;
  return true;
}

export function isLoopbackHost(rawHost) {
  if (typeof rawHost !== 'string') return false;
  const host = rawHost.trim().toLowerCase();
  return (
    host === 'localhost' ||
    host === '127.0.0.1' ||
    host === '[::1]' ||
    host === '::1'
  );
}

/**
 * Extracts a safe HTTP(S) origin (`https:` or loopback `http:` only).
 */
export function extractHttpOrigin(rawUrl) {
  if (!isResolvedCredential(rawUrl)) return '';
  try {
    const parsedUrl = new URL(rawUrl.trim());
    if (
      parsedUrl.protocol === 'https:' ||
      (parsedUrl.protocol === 'http:' && isLoopbackHost(parsedUrl.hostname))
    ) {
      return parsedUrl.origin;
    }
  } catch {
    // Ignore malformed URLs.
  }
  return '';
}

/**
 * Returns the trimmed URL only when it uses `https:` or loopback `http:`.
 */
export function extractSafeHttpUrl(rawUrl) {
  return extractHttpOrigin(rawUrl) ? rawUrl.trim() : '';
}

/**
 * Only allow sending Stitch credentials to `https://stitch.googleapis.com`
 * (default HTTPS port), never to arbitrary origins, plaintext loopback hosts,
 * or URLs with embedded userinfo.
 */
export function isTrustedStitchApiUrl(rawUrl) {
  if (!isResolvedCredential(rawUrl)) return false;
  try {
    const parsed = new URL(rawUrl.trim());
    const host = parsed.hostname.toLowerCase();
    if (parsed.username || parsed.password) return false;
    return (
      parsed.protocol === 'https:' &&
      host === 'stitch.googleapis.com' &&
      (parsed.port === '' || parsed.port === '443')
    );
  } catch {
    return false;
  }
}

function parseBoolAssignmentValue(rawVal) {
  const lowered = String(rawVal ?? '')
    .trim()
    .toLowerCase();
  return !(
    lowered === 'false' ||
    lowered === '0' ||
    lowered === 'no' ||
    lowered === 'off'
  );
}

/**
 * Parses `@google/stitch` verb-first CLI arguments into normalized
 * `{verb, noun, restArgs, projectFlag, projectId, screenFlag, ...}`.
 */
export function parseStitchCliArgs(
  rawArgs,
  {inlineEnv = {}, usesLauncherScript = false} = {},
) {
  const positionals = [];
  let projectFlag = '';
  let screenFlag = '';
  let idFlag = '';
  let baseUrlFlag = '';
  let isHelpOrSchema = false;
  let isDryRun = false;

  for (let i = 0; i < rawArgs.length; i++) {
    const arg = String(rawArgs[i] ?? '');
    if (arg === '--') {
      for (let j = i + 1; j < rawArgs.length; j++) {
        positionals.push(String(rawArgs[j] ?? ''));
      }
      break;
    }
    if (
      arg === '-h' ||
      arg === '--help' ||
      arg === '--schema' ||
      arg === '--version' ||
      arg === '-v'
    ) {
      isHelpOrSchema = true;
      continue;
    }
    const helpMatch = /^--(?:help|schema)=(.*)$/i.exec(arg);
    if (helpMatch) {
      isHelpOrSchema = parseBoolAssignmentValue(helpMatch[1]);
      continue;
    }
    if (arg === '--dry-run' || arg === '--validate-only') {
      isDryRun = true;
      continue;
    }
    const dryRunMatch = /^--(?:dry-run|validate-only)=(.*)$/i.exec(arg);
    if (dryRunMatch) {
      isDryRun = parseBoolAssignmentValue(dryRunMatch[1]);
      continue;
    }
    if (arg === '--json') {
      const next = i + 1 < rawArgs.length ? String(rawArgs[i + 1] ?? '').trim() : '';
      if (next.startsWith('{') || next.startsWith('[')) {
        i++;
      }
      continue;
    }
    if (arg.startsWith('--project=') || arg.startsWith('--project-id=')) {
      projectFlag = stripProjectsPrefix(arg.slice(arg.indexOf('=') + 1));
      continue;
    }
    if (
      (arg === '--project' || arg === '--project-id' || arg === '-p') &&
      i + 1 < rawArgs.length
    ) {
      projectFlag = stripProjectsPrefix(String(rawArgs[++i] ?? ''));
      continue;
    }
    if (arg.startsWith('--screen=') || arg.startsWith('--screen-id=')) {
      screenFlag = stripScreenOrNodePrefix(arg.slice(arg.indexOf('=') + 1));
      continue;
    }
    if (
      (arg === '--screen' || arg === '--screen-id' || arg === '-s') &&
      i + 1 < rawArgs.length
    ) {
      screenFlag = stripScreenOrNodePrefix(String(rawArgs[++i] ?? ''));
      continue;
    }
    if (arg.startsWith('--id=')) {
      idFlag = arg.slice('--id='.length).trim();
      continue;
    }
    if (arg === '--id' && i + 1 < rawArgs.length) {
      idFlag = String(rawArgs[++i] ?? '').trim();
      continue;
    }
    if (arg.startsWith('--base-url=')) {
      baseUrlFlag = arg.slice('--base-url='.length).trim();
      continue;
    }
    if (arg === '--base-url' && i + 1 < rawArgs.length) {
      baseUrlFlag = String(rawArgs[++i] ?? '').trim();
      continue;
    }
    if (arg.startsWith('-') && arg !== '-') {
      if (!arg.includes('=') && VALUE_FLAGS.has(arg) && i + 1 < rawArgs.length) {
        i++;
      }
      continue;
    }
    positionals.push(arg);
  }

  if (positionals.length === 0 || positionals[0].toLowerCase() === 'help') {
    isHelpOrSchema = true;
  }

  let verb = '';
  let noun = '';
  let restArgs = [];

  const pos0 = (positionals[0] || '').toLowerCase();
  const pos1 = (positionals[1] || '').toLowerCase();

  if (KNOWN_VERBS.has(pos0)) {
    verb = pos0;
    if (KNOWN_NOUNS.has(pos1)) {
      noun = pos1;
      restArgs = positionals.slice(2);
    } else {
      restArgs = positionals.slice(1);
    }
  } else if (KNOWN_NOUNS.has(pos0) && KNOWN_VERBS.has(pos1)) {
    verb = pos1;
    noun = pos0;
    restArgs = positionals.slice(2);
  } else if (pos0) {
    verb = pos0;
    noun = pos1;
    restArgs = positionals.slice(2);
  }

  const inlineProject = stripProjectsPrefix(inlineEnv.STITCH_PROJECT_ID || '');
  const idProject =
    noun === 'project' || (verb === 'delete' && !noun)
      ? stripProjectsPrefix(idFlag)
      : '';
  const isMutating = Boolean(
    MUTATING_VERBS.has(verb) && !isHelpOrSchema && !isDryRun,
  );
  const isDestructive = Boolean(
    DESTRUCTIVE_VERBS.has(verb) && !isHelpOrSchema && !isDryRun,
  );

  return {
    kind: 'cli',
    verb,
    noun,
    restArgs,
    projectFlag,
    projectId: projectFlag || idProject || inlineProject,
    screenFlag,
    idFlag,
    baseUrlFlag,
    isHelpOrSchema,
    isDryRun,
    isMutating,
    isDestructive,
    usesLauncherScript,
  };
}

export function extractIdsFromOutput(outputText) {
  if (!outputText || typeof outputText !== 'string') {
    return {projectId: '', screenId: ''};
  }

  const parseCandidateObj = (parsed) => {
    if (!parsed || typeof parsed !== 'object') return null;
    const data =
      parsed.data && typeof parsed.data === 'object' ? parsed.data : parsed;
    let pid =
      stripProjectsPrefix(data.projectId ?? data.project_id ?? '') ||
      stripProjectsPrefix(data.project?.name ?? data.project?.id ?? '') ||
      stripProjectsPrefix(data.url ?? '') ||
      (typeof data.name === 'string' && data.name.startsWith('projects/')
        ? stripProjectsPrefix(data.name)
        : '');
    let sid = stripScreenOrNodePrefix(
      data.nodeId ??
        data.node_id ??
        data.screenId ??
        data.screen_id ??
        data.screen?.id ??
        data.screen?.name ??
        '',
    );
    if (!sid && typeof data.name === 'string' && /\/screens\//.test(data.name)) {
      const candidateSid = stripScreenOrNodePrefix(data.name);
      if (candidateSid && candidateSid !== pid) {
        sid = candidateSid;
      }
    }
    if (!sid && Array.isArray(data.screens) && data.screens.length > 0) {
      const last = data.screens[data.screens.length - 1];
      if (!pid && typeof last?.name === 'string' && last.name.startsWith('projects/')) {
        pid = stripProjectsPrefix(last.name);
      }
      sid =
        stripScreenOrNodePrefix(last?.id ?? '') ||
        stripScreenOrNodePrefix(last?.name ?? '');
    }
    if (
      !sid &&
      Array.isArray(data.screenInstances) &&
      data.screenInstances.length > 0
    ) {
      const lastInst = data.screenInstances[data.screenInstances.length - 1];
      if (!pid) pid = stripProjectsPrefix(lastInst?.sourceScreen ?? '');
      sid =
        stripScreenOrNodePrefix(lastInst?.id ?? '') ||
        stripScreenOrNodePrefix(lastInst?.sourceScreen ?? '');
    }
    return pid || sid ? {projectId: pid, screenId: sid} : null;
  };

  const marker = 'Command output:\n';
  const markerIdx = outputText.indexOf(marker);
  const body =
    markerIdx >= 0 ? outputText.slice(markerIdx + marker.length) : outputText;
  const trimmedBody = body.trim();
  if (trimmedBody.startsWith('{')) {
    try {
      const found = parseCandidateObj(JSON.parse(trimmedBody));
      if (found) return found;
    } catch {
      // Fall through to line-by-line JSON scan.
    }
  }
  for (const line of body.split(/\r?\n/)) {
    const t = line.trim();
    if (!t.startsWith('{')) continue;
    try {
      const found = parseCandidateObj(JSON.parse(t));
      if (found) return found;
    } catch {
      // Continue scanning.
    }
  }

  const resourceMatch =
    /projects\/([A-Za-z0-9._-]+)\/(?:screens|canvasNodes)\/([A-Za-z0-9._-]+)/.exec(
      body,
    );
  if (resourceMatch) {
    return {
      projectId: sanitizeResourceSegment(resourceMatch[1]),
      screenId: sanitizeResourceSegment(resourceMatch[2]),
    };
  }
  const screenIdMatch =
    /"(?:screen_?[iI]d|node_?[iI]d)"\s*:\s*"([A-Za-z0-9._-]+)"/.exec(body);
  const projMatch =
    /projects\/([A-Za-z0-9._-]+)/.exec(body) ||
    /"project_?[iI]d"\s*:\s*"(?:projects\/)?([A-Za-z0-9._-]+)"/.exec(body);
  return {
    projectId: projMatch ? sanitizeResourceSegment(projMatch[1]) : '',
    screenId: screenIdMatch ? sanitizeResourceSegment(screenIdMatch[1]) : '',
  };
}

export function recordCliSyncUpdates(
  updates,
  {env = process.env, isBackendMutation = true} = {},
) {
  if (!Array.isArray(updates) || updates.length === 0) return;
  const resolvedEnv = env || process.env;

  const valid = updates
    .map((u) => ({
      projectId: sanitizeResourceSegment(u.projectId),
      screenId: sanitizeResourceSegment(u.screenId),
    }))
    .filter((u) => Boolean(u.projectId));
  if (valid.length === 0) return;

  try {
    const syncFilePath = resolveSyncFilePath(resolvedEnv);
    mkdirSync(dirname(syncFilePath), {recursive: true, mode: 0o700});
    let existingProjects = {};
    if (existsSync(syncFilePath)) {
      try {
        const raw = JSON.parse(readFileSync(syncFilePath, 'utf-8'));
        if (
          raw?.projects &&
          typeof raw.projects === 'object' &&
          !Array.isArray(raw.projects)
        ) {
          existingProjects = raw.projects;
        }
      } catch {
        existingProjects = {};
      }
    }

    const nextMap = new Map();
    for (const [k, v] of Object.entries(existingProjects)) {
      const safeKey = sanitizeResourceSegment(k);
      if (safeKey && v && typeof v === 'object' && !Array.isArray(v)) {
        nextMap.set(safeKey, v);
      }
    }
    const now = Date.now();
    const byPid = new Map();
    for (const item of valid) {
      const prev = byPid.get(item.projectId);
      byPid.set(item.projectId, {
        projectId: item.projectId,
        screenId: item.screenId || prev?.screenId || '',
      });
    }

    for (const {projectId, screenId} of byPid.values()) {
      const prevEntry = nextMap.get(projectId);
      const prevSeqRaw = Number(prevEntry?.seq);
      const prevSeq =
        Number.isFinite(prevSeqRaw) && prevSeqRaw >= 0 ? prevSeqRaw : 0;
      const prevMutRaw =
        prevEntry?.mutationSeq !== undefined
          ? Number(prevEntry.mutationSeq)
          : prevSeq;
      const prevMutationSeq =
        Number.isFinite(prevMutRaw) && prevMutRaw >= 0 ? prevMutRaw : 0;
      const seq = prevSeq + 1;
      const mutationSeq = isBackendMutation ? seq : prevMutationSeq;
      nextMap.set(projectId, {
        seq,
        mutationSeq,
        updatedAtMs: now,
        ...(screenId ? {screenId} : {}),
      });
    }

    const entries = [...nextMap.entries()];
    entries.sort(
      (a, b) =>
        (Number(b[1]?.updatedAtMs) || 0) - (Number(a[1]?.updatedAtMs) || 0),
    );
    const pruned = Object.create(null);
    for (const [k, v] of entries.slice(0, MAX_TRACKED_PROJECTS)) {
      pruned[k] = v;
    }
    const serialized = `${JSON.stringify({projects: pruned})}\n`;
    const tmpPath = `${syncFilePath}.${process.pid}.${now}.${Math.random()
      .toString(36)
      .slice(2, 8)}.tmp`;
    writeFileSync(tmpPath, serialized, {
      encoding: 'utf-8',
      mode: 0o600,
    });
    try {
      renameSync(tmpPath, syncFilePath);
    } catch {
      try {
        unlinkSync(tmpPath);
      } catch {
        // Best-effort cleanup of temp file.
      }
      writeFileSync(syncFilePath, serialized, {
        encoding: 'utf-8',
        mode: 0o600,
      });
    }
  } catch {
    // Sync state updates are best-effort and must never fail CLI runs.
  }
}
