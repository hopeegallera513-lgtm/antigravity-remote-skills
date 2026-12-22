#!/usr/bin/env node
/**
 * Cross-platform zero-dependency launcher for the public `@google/stitch` npm
 * CLI (v0.13.0+).
 *
 * 1. Binary resolution (no silent installs, no env binary override):
 *    Resolves an installed `@google/stitch` package under trusted global
 *    install prefixes on `$PATH` (skipping relative/workspace-local/
 *    `node_modules/.bin` paths, `ANTIGRAVITY_PLUGIN_SHIM_DIR`,
 *    `$ANTIGRAVITY_APP_DATA_DIR/bin`, this plugin's own launchers, and
 *    symlinks resolving back to this plugin, and verifying `package.json`
 *    belongs to `@google/stitch`). npm, pnpm (including the pnpm 11+
 *    `"$basedir_abs"/'...js'` shim form and `$PNPM_HOME/global/*` layouts),
 *    bun, Volta, asdf, nodenv, and mise global installs are supported. If
 *    `@google/stitch` is not installed yet, exits with `CLI_NOT_FOUND` so the
 *    agent asks the user before installing it with npm, pnpm, or bun (never
 *    runs silent `npx -y` downloads). If a `stitch` binary is found but cannot
 *    be verified, exits with `CLI_UNVERIFIED` instead of asking to reinstall.
 *    Exits with `NODE_VERSION_UNSUPPORTED` on Node.js older than 22.21 / 24.5.
 * 2. Windows safety: resolves npm `.cmd` shims (`stitch.cmd`) to their
 *    underlying `.js`/`.mjs`/`.cjs` entrypoint and invokes `process.execPath`
 *    directly with `shell: false`. If a non-Node `.cmd`/`.bat` wrapper must be
 *    invoked, runs `%SystemRoot%\System32\cmd.exe /d /s /c` with `shell: false`,
 *    `windowsVerbatimArguments: true`, strict quoting, and fail-closed
 *    rejection of cmd.exe metacharacters.
 * 3. Credential, endpoint & sandbox proxy safety: validates `--base-url` /
 *    `--endpoint` / `--api-url` / `--host` flags, case-insensitive `STITCH_*`
 *    endpoint env vars (`STITCH_BASE_URL`, `STITCH_MCP_URL`, `STITCH_API_URL`,
 *    `STITCH_DESIGN_API_URL`, `STITCH_HOST`), and `.stitch.json` /
 *    `~/.stitch.json` endpoint settings against `https://stitch.googleapis.com`
 *    (failing closed on oversized/unparseable configs), strips
 *    `STITCH_CLI_BIN` / `STITCH_DESIGN_BIN`, pins unset `STITCH_*` endpoint env
 *    vars to production defaults, and sets `NODE_USE_ENV_PROXY=1` when
 *    `HTTPS_PROXY`/`https_proxy` is present.
 * 4. Live Canvas Sync: on exit 0 for mutating CLI invocations (`create`,
 *    `edit`, `generate`, `upload`, `delete`), records best-effort sync updates
 *    into `PLUGIN_DATA/cli_sync_state.json` (or the Stitch config dir fallback)
 *    when writable so open `.stitch` MCP App canvases live-refresh cleanly.
 */

import {spawn} from 'node:child_process';
import {
  accessSync,
  constants,
  existsSync,
  lstatSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  realpathSync,
  statSync,
  writeFileSync,
} from 'node:fs';
import {
  basename,
  delimiter,
  dirname,
  isAbsolute,
  join,
  normalize,
  relative,
  resolve,
  sep,
  win32 as win32Path,
} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';

import {
  isTrustedStitchApiUrl,
  parseStitchCliArgs,
  recordCliSyncUpdates,
  resolveCliMutationTargetIds,
  resolveHomeDir,
  VALUE_FLAGS,
} from './stitch-cli-shared.mjs';

const MAX_SHIM_INSPECT_BYTES = 32 * 1024;
const MAX_CONFIG_INSPECT_BYTES = 64 * 1024;
const DEFAULT_STITCH_BASE_URL = 'https://stitch.googleapis.com';
const DEFAULT_STITCH_MCP_URL = 'https://stitch.googleapis.com/mcp';
const DEFAULT_STITCH_HOST = 'stitch.googleapis.com';
const SELF_SCRIPT_PATH = resolve(fileURLToPath(import.meta.url));
const PLUGIN_ROOT_DIR = resolve(dirname(SELF_SCRIPT_PATH), '..');
const UNSAFE_WINDOWS_BATCH_CHARS = /["%!&|<>^()\r\n\0]/;
const UNSAFE_WINDOWS_SHIM_PATH_CHARS = /["%!&|<>^\r\n\0]/;

const TRUSTED_URL_ENV_KEYS = new Set([
  'STITCH_BASE_URL',
  'STITCH_MCP_URL',
  'STITCH_API_URL',
  'STITCH_DESIGN_API_URL',
  'STITCH_HOST',
]);

const TRUSTED_URL_FLAGS = new Set([
  '--base-url',
  '--endpoint',
  '--api-url',
  '--host',
]);

const CAPTURE_TRUSTED_URL_FLAGS = new Set([
  '--base-url',
  '--endpoint',
  '--api-url',
]);

const CONFIG_DIR_FLAGS = new Set(['--cwd', '--workspace', '-w']);

const CONFIG_URL_FIELDS = [
  'baseUrl',
  'base_url',
  'apiUrl',
  'api_url',
  'endpoint',
  'mcpUrl',
  'mcp_url',
  'host',
];

const STRIPPED_DELEGATE_ENV_KEYS = new Set([
  'STITCH_CLI_BIN',
  'STITCH_DESIGN_BIN',
  'STITCH_LAUNCHER_FALLBACK_NODE',
]);

function safeRealpath(filePath) {
  if (!filePath) return '';
  try {
    return realpathSync(filePath);
  } catch {
    const trimmed = String(filePath).trim();
    if (/^[A-Za-z]:[\\/]/.test(trimmed)) {
      return win32Path.normalize(trimmed);
    }
    return resolve(trimmed);
  }
}

const REAL_SELF_SCRIPT_PATH = safeRealpath(SELF_SCRIPT_PATH);
const REAL_PLUGIN_ROOT_DIR = safeRealpath(PLUGIN_ROOT_DIR);

function normalizePathForCompare(rawPath, isWindows) {
  if (!rawPath) return '';
  const raw = String(rawPath).trim();
  if (isWindows && /^[A-Za-z]:[\\/]/.test(raw)) {
    const winNorm = win32Path.normalize(raw).replace(/\\/g, '/');
    const cleaned =
      winNorm.length > 3 ? winNorm.replace(/\/+$/, '') : winNorm;
    return cleaned.toLowerCase();
  }
  const resolved = normalize(resolve(raw));
  const cleaned =
    resolved.length > 1 ? resolved.replace(/[\\/]+$/, '') : resolved;
  return isWindows ? cleaned.toLowerCase() : cleaned;
}

function isPathWithinDir(candidatePath, dirPath, isWindows) {
  const normCand = normalizePathForCompare(candidatePath, isWindows);
  const normDir = normalizePathForCompare(dirPath, isWindows);
  if (!normCand || !normDir) return false;
  if (normDir === '/' || (isWindows && /^[a-z]:\/$/.test(normDir))) {
    return normCand.startsWith(normDir);
  }
  return (
    normCand === normDir ||
    normCand.startsWith(`${normDir}${sep}`) ||
    normCand.startsWith(`${normDir}/`)
  );
}

function isExecutableFile(filePath, isWindows) {
  if (!filePath) return false;
  try {
    const st = statSync(filePath);
    if (!st.isFile()) return false;
    if (isWindows) return true;
    accessSync(filePath, constants.X_OK);
    return true;
  } catch {
    return false;
  }
}

function isJsScriptPath(filePath) {
  return /\.[cm]?js$/i.test(String(filePath || ''));
}

function isWindowsBatchFile(filePath, isWindows) {
  return isWindows && /\.(?:cmd|bat)$/i.test(String(filePath || ''));
}

function listCandidateBinaryNames(baseName, env, isWindows) {
  if (!isWindows) return [baseName];
  const rawExts = String(env.PATHEXT || '.COM;.EXE;.BAT;.CMD')
    .split(';')
    .map((e) => e.trim())
    .filter(Boolean);
  const preferred = ['.cmd', '.exe', '.bat', '.com'];
  const exts = [
    ...preferred,
    ...rawExts
      .map((e) => e.toLowerCase())
      .filter((e) => !preferred.includes(e)),
  ];
  return [...exts.map((ext) => `${baseName}${ext}`), baseName];
}

function getExcludedStitchDirs(env, isWindows) {
  const excluded = new Set();
  const addDir = (rawDir) => {
    const trimmed = String(rawDir || '').trim();
    if (!trimmed) return;
    excluded.add(normalizePathForCompare(trimmed, isWindows));
    excluded.add(normalizePathForCompare(safeRealpath(trimmed), isWindows));
  };

  addDir(env.ANTIGRAVITY_PLUGIN_SHIM_DIR);
  const appDataDir = String(env.ANTIGRAVITY_APP_DATA_DIR || '').trim();
  if (appDataDir) {
    addDir(join(appDataDir, 'bin'));
  }
  const homeDir = resolveHomeDir(env);
  if (homeDir) {
    addDir(join(homeDir, '.gemini', 'antigravity', 'bin'));
  }
  addDir(dirname(SELF_SCRIPT_PATH));
  addDir(join(PLUGIN_ROOT_DIR, 'skills', 'stitch-plugin', 'scripts'));
  // Pre-rename launcher location (shims registered by older plugin versions).
  addDir(join(PLUGIN_ROOT_DIR, 'skills', 'stitch', 'scripts'));
  return excluded;
}

function looksLikeSelfOrPluginShimScript(filePath) {
  try {
    const st = statSync(filePath);
    if (!st.isFile() || st.size === 0 || st.size > MAX_SHIM_INSPECT_BYTES) {
      return false;
    }
    const text = readFileSync(filePath, 'utf-8');
    return (
      /\bplugin-cli\s+stitch\b/.test(text) ||
      /scripts[\\/]stitch-cli\.mjs\b/.test(text) ||
      /skills[\\/]stitch(?:-plugin)?[\\/]scripts[\\/]stitch(?:\.cmd)?\b/.test(text)
    );
  } catch {
    return false;
  }
}

export function isSelfOrShimCandidate(
  candidatePath,
  env = process.env,
  {isWindows = process.platform === 'win32'} = {},
) {
  const realCandidate = safeRealpath(candidatePath);
  const normLogical = normalizePathForCompare(candidatePath, isWindows);
  const normReal = normalizePathForCompare(realCandidate, isWindows);
  const normSelf = normalizePathForCompare(SELF_SCRIPT_PATH, isWindows);
  const normRealSelf = normalizePathForCompare(
    REAL_SELF_SCRIPT_PATH,
    isWindows,
  );
  if (
    normLogical === normSelf ||
    normReal === normSelf ||
    normReal === normRealSelf
  ) {
    return true;
  }
  if (
    isPathWithinDir(candidatePath, PLUGIN_ROOT_DIR, isWindows) ||
    isPathWithinDir(realCandidate, REAL_PLUGIN_ROOT_DIR, isWindows)
  ) {
    return true;
  }
  const excludedDirs = getExcludedStitchDirs(env, isWindows);
  const logicalParent = normalizePathForCompare(
    dirname(candidatePath),
    isWindows,
  );
  const realParent = normalizePathForCompare(
    dirname(realCandidate),
    isWindows,
  );
  if (excludedDirs.has(logicalParent) || excludedDirs.has(realParent)) {
    return true;
  }
  return (
    looksLikeSelfOrPluginShimScript(candidatePath) ||
    (realCandidate !== candidatePath &&
      looksLikeSelfOrPluginShimScript(realCandidate))
  );
}

function getEnvValueCaseInsensitive(env, targetUpperKey) {
  for (const [k, v] of Object.entries(env || {})) {
    if (k.toUpperCase() === targetUpperKey) {
      const trimmed = String(v ?? '').trim();
      if (trimmed) return trimmed;
    }
  }
  return '';
}

function isAbsolutePathForPlatform(rawPath, isWindows) {
  const trimmed = String(rawPath || '').trim();
  if (!trimmed) return false;
  if (isWindows) {
    if (/^[\\/]{2}/.test(trimmed)) return false;
    if (/^[A-Za-z]:[\\/]/.test(trimmed)) return true;
    return process.platform !== 'win32' && trimmed.startsWith('/');
  }
  return trimmed.startsWith('/');
}

function isHomeAtOrBelowCwd(homeDir, cwd, isWindows) {
  if (!homeDir || !cwd) return false;
  const realHome = safeRealpath(homeDir);
  const realCwd = safeRealpath(cwd);
  return (
    isPathWithinDir(homeDir, cwd, isWindows) ||
    isPathWithinDir(homeDir, realCwd, isWindows) ||
    isPathWithinDir(realHome, cwd, isWindows) ||
    isPathWithinDir(realHome, realCwd, isWindows)
  );
}

function isWorkspaceLocalOrNodeModulesBin(
  candidatePath,
  cwd,
  isWindows,
  homeDir = '',
) {
  if (/(?:^|[\\/])node_modules[\\/]\.bin(?:$|[\\/])/i.test(candidatePath)) {
    return true;
  }
  const realCand = safeRealpath(candidatePath);
  if (/(?:^|[\\/])node_modules[\\/]\.bin(?:$|[\\/])/i.test(realCand)) {
    return true;
  }
  if (!cwd || isHomeAtOrBelowCwd(homeDir, cwd, isWindows)) return false;
  const realCwd = safeRealpath(cwd);
  return (
    isPathWithinDir(candidatePath, cwd, isWindows) ||
    isPathWithinDir(candidatePath, realCwd, isWindows) ||
    isPathWithinDir(realCand, cwd, isWindows) ||
    isPathWithinDir(realCand, realCwd, isWindows)
  );
}

/**
 * Safe parent prefixes for caller-controlled POSIX env homes (`PNPM_HOME`,
 * `BUN_INSTALL`, `XDG_DATA_HOME/pnpm`) when outside `$HOME`: entries must sit
 * strictly under one of these prefixes (outside temp dirs, `cwd`/ancestors,
 * and `userRoots`/ancestors) and pass full-chain ownership and non-world-writable
 * checks. Symlinked default `$HOME` subdirectories escaping `$HOME` are
 * validated separately up to `/` via `arePosixPathChainOwnedAndSafe`.
 */
const SAFE_ENV_PARENT_PREFIXES = [
  '/opt',
  '/usr/local',
  '/home/linuxbrew/.linuxbrew',
];

// Test-only overrides (never read from env, so callers cannot set them).
let pathPolicyOverridesForTesting = null;

/**
 * Overrides the env-home allowlist and temp roots in-process for unit tests.
 * Pass null to restore the defaults.
 */
export function setPathPolicyOverridesForTesting(overrides) {
  pathPolicyOverridesForTesting = overrides || null;
}

function getSafeEnvParentPrefixes() {
  return (
    pathPolicyOverridesForTesting?.safeEnvParentPrefixes ||
    SAFE_ENV_PARENT_PREFIXES
  );
}

function isOwnedSafeEntry(
  entryPath,
  {rejectGroupWritable = false} = {},
) {
  if (process.platform === 'win32' || typeof process.getuid !== 'function') {
    return false;
  }
  try {
    const st = statSync(safeRealpath(entryPath));
    const uid = process.getuid();
    if (st.uid !== uid && st.uid !== 0) return false;
    const mask = rejectGroupWritable ? 0o022 : 0o002;
    return (st.mode & mask) === 0;
  } catch {
    return false;
  }
}

function isOwnedNonWorldWritableEntry(entryPath) {
  return isOwnedSafeEntry(entryPath, {rejectGroupWritable: false});
}

function isOwnedNonWorldWritableDir(dirPath) {
  try {
    const realPath = safeRealpath(dirPath);
    if (!statSync(realPath).isDirectory()) return false;
    return isOwnedNonWorldWritableEntry(realPath);
  } catch {
    return false;
  }
}

function findSafeEnvParentPrefix(realPath) {
  for (const parent of getSafeEnvParentPrefixes()) {
    const realParent = safeRealpath(parent);
    if (
      isStrictlyWithinDir(realPath, parent, false) ||
      isStrictlyWithinDir(realPath, realParent, false)
    ) {
      return realParent;
    }
  }
  return '';
}

/**
 * Returns the allowlist anchor `logicalPath` actually lies under: the logical
 * entry (e.g. `/opt`) if it is within it, else its resolved path (e.g.
 * `/var/opt` when `/opt` is a symlink), else `/`.
 */
function findLogicalSafeEnvAnchor(logicalPath) {
  for (const parent of getSafeEnvParentPrefixes()) {
    if (isStrictlyWithinDir(logicalPath, parent, false)) return parent;
    const realParent = safeRealpath(parent);
    if (isStrictlyWithinDir(logicalPath, realParent, false)) return realParent;
  }
  return '/';
}

function isStrictlyWithinDir(candidatePath, dirPath, isWindows) {
  if (!candidatePath || !dirPath) return false;
  const normCand = normalizePathForCompare(candidatePath, isWindows);
  const normDir = normalizePathForCompare(dirPath, isWindows);
  if (!normCand || !normDir || normCand === normDir) return false;
  return isPathWithinDir(candidatePath, dirPath, isWindows);
}

function isTempDirDescendant(
  realPath,
  isWindows,
  localAppData = '',
  tempRoots = null,
) {
  const injectedRoots = tempRoots || pathPolicyOverridesForTesting?.tempRoots;
  const candidates = injectedRoots
    ? injectedRoots
    : isWindows
    ? [
        tmpdir(),
        localAppData ? join(localAppData, 'Temp') : '',
        'C:\\Windows\\Temp',
      ]
    : ['/tmp', '/var/tmp', '/private/tmp', '/private/var/tmp', tmpdir()];
  return candidates
    .filter(Boolean)
    .some((t) => {
      const realT = safeRealpath(t);
      return (
        isPathWithinDir(realPath, t, isWindows) ||
        isPathWithinDir(realPath, realT, isWindows)
      );
    });
}

function isUserScratchOrDownloadDir(realPath, homeDir, isWindows) {
  if (!homeDir) return false;
  const realHome = safeRealpath(homeDir);
  for (const sub of [
    'Downloads',
    'Desktop',
    'Documents',
    'Public',
    '.Trash',
    'Trash',
    join('.local', 'share', 'Trash'),
  ]) {
    const p = join(realHome, sub);
    const realP = safeRealpath(p);
    if (
      isPathWithinDir(realPath, p, isWindows) ||
      isPathWithinDir(realPath, realP, isWindows)
    ) {
      return true;
    }
  }
  return false;
}

/**
 * Validates that `rawDir` is an absolute, user-controlled directory strictly
 * inside `$HOME`/`%LOCALAPPDATA%` (excluding exact user roots, scratch/Downloads
 * dirs, temp dirs, and `cwd`/ancestors) or, on POSIX, strictly inside
 * `SAFE_ENV_PARENT_PREFIXES` (`/opt`, `/usr/local`, `/home/linuxbrew/.linuxbrew`),
 * with full-chain user/root ownership and non-world-writable checks on POSIX.
 * When `allowEscapedHomeSymlink` is true (only for symlinked default `$HOME`
 * subdirectories on POSIX), an outside-`$HOME` target is also accepted if it
 * passes full-chain checks up to `/` (no group/world-writable ancestors, with
 * an OpenSSH StrictModes-style exception for root-owned sticky `01777`
 * ancestors whose next component down is user/root-owned and `0o022`-clean).
 */
function findHomeSymlinkEscapeRealPath(rawDir, homeDir) {
  if (!homeDir) return '';
  const realHome = safeRealpath(homeDir);
  const anchor = isPathWithinDir(rawDir, homeDir, false)
    ? homeDir
    : isPathWithinDir(rawDir, realHome, false)
    ? realHome
    : '';
  if (!anchor) return '';
  const rel = relative(anchor, rawDir);
  if (!rel || rel === '.' || rel.startsWith('..')) return '';
  let cur = anchor;
  for (const seg of rel.split(sep)) {
    if (!seg || seg === '.') continue;
    cur = join(cur, seg);
    const realCur = safeRealpath(cur);
    if (
      !isPathWithinDir(realCur, homeDir, false) &&
      !isPathWithinDir(realCur, realHome, false)
    ) {
      return realCur;
    }
  }
  return '';
}

function arePosixLogicalChainSafe(trimmed, anchor, {allowRootSticky = false} = {}) {
  if (process.platform === 'win32' || typeof process.getuid !== 'function') {
    return true;
  }
  // Fail closed: a path outside its anchor would skip every lstat check.
  if (!anchor || !isPathWithinDir(trimmed, anchor, false)) return false;
  const uid = process.getuid();
  const checkEntry = (p, nextP = '') => {
    try {
      const lst = lstatSync(p);
      if (lst.uid !== uid && lst.uid !== 0) return false;
      if (lst.isSymbolicLink()) {
        // Check owner only on symlinks (Linux symlinks have mode 0777); verify
        // the resolved target directory is user/root-owned and not world-writable.
        return isOwnedNonWorldWritableDir(p);
      }
      if (!lst.isDirectory()) return false;
      if ((lst.mode & 0o002) === 0) return true;
      return (
        allowRootSticky &&
        Boolean(nextP) &&
        lst.uid === 0 &&
        (lst.mode & 0o1000) !== 0 &&
        isOwnedSafeEntry(nextP, {rejectGroupWritable: true})
      );
    } catch {
      return false;
    }
  };
  const rel = relative(anchor, trimmed);
  const segs =
    !rel || rel === '.' || rel.startsWith('..')
      ? []
      : rel.split(sep).filter((s) => s && s !== '.');
  const firstChild = segs.length > 0 ? join(anchor, segs[0]) : '';
  if (!checkEntry(anchor, firstChild)) return false;
  let cur = anchor;
  for (let i = 0; i < segs.length; i++) {
    cur = join(cur, segs[i]);
    const nextP = i + 1 < segs.length ? join(cur, segs[i + 1]) : '';
    if (!checkEntry(cur, nextP)) return false;
  }
  return true;
}

function arePosixLogicalHomeChainSafe(trimmed, homeDir) {
  if (!homeDir) return false;
  const realHome = safeRealpath(homeDir);
  if (isPathWithinDir(trimmed, homeDir, false)) {
    return arePosixLogicalChainSafe(trimmed, homeDir);
  }
  if (isPathWithinDir(trimmed, realHome, false)) {
    return arePosixLogicalChainSafe(trimmed, realHome);
  }
  return false;
}

function isEscapedAncestorChainSafe(escapeRealPath) {
  const parentDir = dirname(escapeRealPath);
  if (!parentDir || parentDir === escapeRealPath) return false;
  if (
    isRootStickyDir(parentDir) &&
    isOwnedSafeEntry(escapeRealPath, {rejectGroupWritable: true})
  ) {
    const grandParent = dirname(parentDir);
    if (!grandParent || grandParent === parentDir) return true;
    return arePosixPathChainOwnedAndSafe(grandParent, '/', {
      rejectGroupWritable: true,
      allowRootStickyParent: true,
    });
  }
  return arePosixPathChainOwnedAndSafe(parentDir, '/', {
    rejectGroupWritable: true,
    allowRootStickyParent: true,
  });
}

function isValidatedUserPrefix(
  rawDir,
  env,
  {isWindows, cwd = '', allowEscapedHomeSymlink = false, tempRoots = null} = {},
) {
  const trimmed = String(rawDir || '').trim();
  if (!trimmed || !isAbsolutePathForPlatform(trimmed, isWindows)) return false;
  const homeDir = resolveHomeDir(env);
  const localAppData = isWindows
    ? getEnvValueCaseInsensitive(env, 'LOCALAPPDATA')
    : '';
  const userRoots = [homeDir, localAppData].filter(Boolean);
  const realCwd = cwd ? safeRealpath(cwd) : '';
  const skipCwdExclusion = isHomeAtOrBelowCwd(homeDir, cwd, isWindows);
  const isHomeInTmp =
    homeDir &&
    isTempDirDescendant(safeRealpath(homeDir), isWindows, localAppData, tempRoots);
  const trimmedInUserRoot = userRoots.some((root) => {
    const realRoot = safeRealpath(root);
    return (
      isStrictlyWithinDir(trimmed, root, isWindows) ||
      isStrictlyWithinDir(trimmed, realRoot, isWindows)
    );
  });
  if (isTempDirDescendant(trimmed, isWindows, localAppData, tempRoots)) {
    if (!(isHomeInTmp && trimmedInUserRoot)) return false;
  }
  if (!isWindows) {
    const realHome = homeDir ? safeRealpath(homeDir) : '';
    const trimmedInHome =
      homeDir &&
      (isPathWithinDir(trimmed, homeDir, false) ||
        isPathWithinDir(trimmed, realHome, false));
    if (trimmedInHome) {
      if (!arePosixLogicalHomeChainSafe(trimmed, homeDir)) return false;
    } else {
      const logicalAnchor = findLogicalSafeEnvAnchor(trimmed);
      if (
        !arePosixLogicalChainSafe(trimmed, logicalAnchor, {
          allowRootSticky: true,
        })
      ) {
        return false;
      }
    }
  }
  const realTrimmed = safeRealpath(trimmed);
  const normRealTrimmed = normalizePathForCompare(realTrimmed, isWindows);
  if (!isWindows && !isOwnedNonWorldWritableDir(realTrimmed)) {
    return false;
  }
  if (
    cwd &&
    (isPathWithinDir(realCwd, realTrimmed, isWindows) ||
      (!skipCwdExclusion && isPathWithinDir(realTrimmed, realCwd, isWindows)))
  ) {
    return false;
  }
  const isExactOrAncestorOfUserRoot = userRoots.some((root) => {
    const normRoot = normalizePathForCompare(root, isWindows);
    const realRoot = safeRealpath(root);
    const normRealRoot = normalizePathForCompare(realRoot, isWindows);
    return (
      normRealTrimmed === normRoot ||
      normRealTrimmed === normRealRoot ||
      isStrictlyWithinDir(realRoot, realTrimmed, isWindows) ||
      isStrictlyWithinDir(root, realTrimmed, isWindows)
    );
  });
  if (isExactOrAncestorOfUserRoot) return false;
  if (isUserScratchOrDownloadDir(realTrimmed, homeDir, isWindows)) {
    return false;
  }
  let matchedAnchor = '';
  for (const root of userRoots) {
    const realRoot = safeRealpath(root);
    if (
      isStrictlyWithinDir(realTrimmed, root, isWindows) ||
      isStrictlyWithinDir(realTrimmed, realRoot, isWindows)
    ) {
      matchedAnchor = realRoot;
      break;
    }
  }
  const inUserRoot = Boolean(matchedAnchor);
  if (isTempDirDescendant(realTrimmed, isWindows, localAppData, tempRoots)) {
    if (!(isHomeInTmp && inUserRoot)) return false;
  }
  if (inUserRoot) {
    return isWindows || arePosixPathChainOwnedAndSafe(realTrimmed, matchedAnchor);
  }
  if (isWindows) return false;
  const envAnchor = findSafeEnvParentPrefix(realTrimmed);
  if (
    envAnchor &&
    arePosixPathChainOwnedAndSafe(realTrimmed, envAnchor, {
      allowRootStickyParent: true,
    })
  ) {
    return true;
  }
  if (allowEscapedHomeSymlink) {
    const escapeRealPath =
      findHomeSymlinkEscapeRealPath(trimmed, homeDir) || realTrimmed;
    if (
      !arePosixPathChainOwnedAndSafe(realTrimmed, escapeRealPath, {
        allowRootStickyParent: true,
      })
    ) {
      return false;
    }
    return isEscapedAncestorChainSafe(escapeRealPath);
  }
  return false;
}

export function getPackageManagerHomes(env, isWindows, cwd = '') {
  const homeDir = resolveHomeDir(env);
  const localAppData = isWindows
    ? getEnvValueCaseInsensitive(env, 'LOCALAPPDATA')
    : '';
  const pnpmHomes = [];
  const bunInstalls = [];
  const addUnique = (list, dir) => {
    if (dir && !list.includes(dir)) list.push(dir);
  };
  const untrustedPnpmHomes = [];
  const untrustedBunInstalls = [];
  const recordHome = (rawDir, list, untrustedList, {allowEscapedSymlink = false} = {}) => {
    const trimmed = String(rawDir || '').trim();
    if (!trimmed || !isAbsolutePathForPlatform(trimmed, isWindows)) return;
    if (
      isValidatedUserPrefix(trimmed, env, {
        isWindows,
        cwd,
        allowEscapedHomeSymlink: allowEscapedSymlink,
      })
    ) {
      addUnique(
        list,
        isWindows || allowEscapedSymlink ? trimmed : safeRealpath(trimmed),
      );
      return;
    }
    if (!isWorkspaceLocalOrNodeModulesBin(trimmed, cwd, isWindows, homeDir)) {
      addUnique(untrustedList, trimmed);
    }
  };

  const envPnpmHome = getEnvValueCaseInsensitive(env, 'PNPM_HOME');
  recordHome(envPnpmHome, pnpmHomes, untrustedPnpmHomes);
  const xdgDataHome = isWindows
    ? ''
    : getEnvValueCaseInsensitive(env, 'XDG_DATA_HOME');
  if (xdgDataHome && isAbsolutePathForPlatform(xdgDataHome, false)) {
    recordHome(join(xdgDataHome, 'pnpm'), pnpmHomes, untrustedPnpmHomes);
  }
  if (isWindows) {
    if (localAppData) {
      recordHome(join(localAppData, 'pnpm'), pnpmHomes, untrustedPnpmHomes);
    }
    if (homeDir) {
      recordHome(
        join(homeDir, 'AppData', 'Local', 'pnpm'),
        pnpmHomes,
        untrustedPnpmHomes,
      );
    }
  } else if (homeDir) {
    recordHome(
      join(homeDir, '.local', 'share', 'pnpm'),
      pnpmHomes,
      untrustedPnpmHomes,
      {allowEscapedSymlink: true},
    );
    recordHome(join(homeDir, 'Library', 'pnpm'), pnpmHomes, untrustedPnpmHomes, {
      allowEscapedSymlink: true,
    });
  }

  const envBunInstall = getEnvValueCaseInsensitive(env, 'BUN_INSTALL');
  recordHome(envBunInstall, bunInstalls, untrustedBunInstalls);
  if (homeDir) {
    recordHome(join(homeDir, '.bun'), bunInstalls, untrustedBunInstalls, {
      allowEscapedSymlink: true,
    });
  }

  return {pnpmHomes, bunInstalls, untrustedPnpmHomes, untrustedBunInstalls};
}

function getTrustedInstallPrefixes(env, {isWindows, cwd, execPath}) {
  const prefixes = [];
  const homeDir = resolveHomeDir(env);
  const skipCwdExclusion = isHomeAtOrBelowCwd(homeDir, cwd, isWindows);
  const addPrefix = (rawDir) => {
    const trimmed = String(rawDir || '').trim();
    if (!trimmed || !isAbsolutePathForPlatform(trimmed, isWindows)) return;
    if (cwd && !skipCwdExclusion) {
      const realCwd = safeRealpath(cwd);
      if (
        isPathWithinDir(trimmed, cwd, isWindows) ||
        isPathWithinDir(trimmed, realCwd, isWindows)
      ) {
        return;
      }
    }
    prefixes.push(trimmed);
  };

  if (isWindows) {
    const appData = getEnvValueCaseInsensitive(env, 'APPDATA');
    const localAppData = getEnvValueCaseInsensitive(env, 'LOCALAPPDATA');
    const programFiles = getEnvValueCaseInsensitive(env, 'PROGRAMFILES');
    const programFilesX86 = getEnvValueCaseInsensitive(env, 'PROGRAMFILES(X86)');
    if (appData) {
      addPrefix(join(appData, 'npm'));
      addPrefix(join(appData, 'nvm'));
      addPrefix(join(appData, 'fnm'));
    }
    if (localAppData) {
      addPrefix(join(localAppData, 'pnpm'));
      addPrefix(join(localAppData, 'Volta'));
      addPrefix(join(localAppData, 'mise'));
      addPrefix(join(localAppData, 'fnm_multishells'));
    }
    if (homeDir) {
      addPrefix(join(homeDir, 'AppData', 'Roaming', 'npm'));
      addPrefix(join(homeDir, 'AppData', 'Roaming', 'nvm'));
      addPrefix(join(homeDir, 'AppData', 'Local', 'pnpm'));
      addPrefix(join(homeDir, 'AppData', 'Local', 'Volta'));
      addPrefix(join(homeDir, 'AppData', 'Local', 'mise'));
      addPrefix(join(homeDir, '.npm-global'));
      addPrefix(join(homeDir, '.bun'));
      addPrefix(join(homeDir, 'scoop'));
    }
    if (programFiles) addPrefix(join(programFiles, 'nodejs'));
    if (programFilesX86) addPrefix(join(programFilesX86, 'nodejs'));
    addPrefix('C:\\Program Files\\nodejs');
    addPrefix('C:\\Program Files (x86)\\nodejs');
    if (execPath && isAbsolutePathForPlatform(execPath, true)) {
      addPrefix(dirname(execPath));
    }
  } else {
    addPrefix('/usr/local');
    addPrefix('/opt/homebrew');
    addPrefix('/usr/bin');
    addPrefix('/usr/lib');
    addPrefix('/opt/local');
    addPrefix('/home/linuxbrew/.linuxbrew');
    if (homeDir) {
      addPrefix(join(homeDir, '.npm-global'));
      addPrefix(join(homeDir, '.npm-packages'));
      addPrefix(join(homeDir, '.local'));
      addPrefix(join(homeDir, '.nvm'));
      addPrefix(join(homeDir, '.fnm'));
      addPrefix(join(homeDir, '.volta'));
      addPrefix(join(homeDir, '.asdf'));
      addPrefix(join(homeDir, '.mise'));
      addPrefix(join(homeDir, '.nodenv'));
      addPrefix(join(homeDir, '.n'));
      addPrefix(join(homeDir, '.pnpm'));
      addPrefix(join(homeDir, '.bun'));
      addPrefix(join(homeDir, '.yarn'));
      addPrefix(join(homeDir, '.config', 'yarn'));
      addPrefix(join(homeDir, 'Library', 'pnpm'));
    }
    if (execPath && isAbsolutePathForPlatform(execPath, false)) {
      const realExec = safeRealpath(execPath);
      const execDir = dirname(realExec);
      if (basename(execDir) === 'bin') {
        const execPrefix = dirname(execDir);
        if (execPrefix && execPrefix !== '/' && !execPrefix.startsWith('/tmp')) {
          addPrefix(execPrefix);
        }
      }
    }
  }

  const {pnpmHomes, bunInstalls} = getPackageManagerHomes(env, isWindows, cwd);
  for (const dir of [...pnpmHomes, ...bunInstalls]) addPrefix(dir);

  return [...new Set(prefixes)];
}

function findMatchingTrustedPrefixes(
  candidatePath,
  trustedPrefixes,
  isWindows,
  env = {},
  cwd = '',
  tempRoots = null,
) {
  const realCand = safeRealpath(candidatePath);
  const homeDir = resolveHomeDir(env);
  const localAppData = isWindows
    ? getEnvValueCaseInsensitive(env, 'LOCALAPPDATA')
    : '';
  const userRoots = [homeDir, localAppData].filter(Boolean);
  const matches = [];
  for (const prefix of trustedPrefixes) {
    const realPrefix = safeRealpath(prefix);
    const isHomeScoped = userRoots.some((root) => {
      const realRoot = safeRealpath(root);
      return (
        isPathWithinDir(prefix, root, isWindows) ||
        isPathWithinDir(prefix, realRoot, isWindows) ||
        isPathWithinDir(realPrefix, root, isWindows) ||
        isPathWithinDir(realPrefix, realRoot, isWindows)
      );
    });
    if (isHomeScoped) {
      if (
        !isValidatedUserPrefix(prefix, env, {
          isWindows,
          cwd,
          allowEscapedHomeSymlink: !isWindows,
          tempRoots,
        })
      ) {
        continue;
      }
    } else {
      const candInsideSkippedUserRoot = userRoots.some((root) => {
        const realRoot = safeRealpath(root);
        const prefixIsAncestor =
          isStrictlyWithinDir(realRoot, realPrefix, isWindows) ||
          isStrictlyWithinDir(root, realPrefix, isWindows);
        if (!prefixIsAncestor) return false;
        return (
          isPathWithinDir(realCand, root, isWindows) ||
          isPathWithinDir(realCand, realRoot, isWindows)
        );
      });
      if (candInsideSkippedUserRoot) {
        continue;
      }
    }
    if (
      isPathWithinDir(realCand, prefix, isWindows) ||
      isPathWithinDir(realCand, realPrefix, isWindows)
    ) {
      matches.push({prefix, realPrefix, isHomeScoped});
    }
  }
  // Prefer home-scoped and more-specific prefixes first so a broad prefix like
  // /usr/local never masks a stricter home-scoped prefix.
  matches.sort(
    (a, b) =>
      Number(b.isHomeScoped) - Number(a.isHomeScoped) ||
      b.realPrefix.length - a.realPrefix.length,
  );
  return matches.map((m) => m.prefix);
}

function isUnderTrustedPrefix(
  candidatePath,
  trustedPrefixes,
  isWindows,
  env = {},
  cwd = '',
) {
  return (
    findMatchingTrustedPrefixes(
      candidatePath,
      trustedPrefixes,
      isWindows,
      env,
      cwd,
    ).length > 0
  );
}

function isRootStickyDir(dirPath) {
  if (process.platform === 'win32') return false;
  try {
    const st = statSync(safeRealpath(dirPath));
    return st.isDirectory() && st.uid === 0 && (st.mode & 0o1000) !== 0;
  } catch {
    return false;
  }
}

export function arePosixPathChainOwnedAndSafe(
  realTarget,
  matchedPrefix,
  {rejectGroupWritable = false, allowRootStickyParent = false} = {},
) {
  if (!isOwnedSafeEntry(realTarget, {rejectGroupWritable})) return false;
  const normPrefix = normalizePathForCompare(
    safeRealpath(matchedPrefix),
    false,
  );
  if (normalizePathForCompare(realTarget, false) === normPrefix) return true;
  let prevChild = realTarget;
  let cur = dirname(realTarget);
  for (let depth = 0; depth < 32; depth++) {
    const ok = isOwnedSafeEntry(cur, {rejectGroupWritable});
    if (!ok) {
      // OpenSSH StrictModes-style exception: a root-owned sticky intermediate
      // ancestor (e.g. 01777) is allowed only when the next component down is
      // owned by the user or root and is neither group- nor world-writable.
      const stickyOk =
        allowRootStickyParent &&
        cur !== realTarget &&
        isRootStickyDir(cur) &&
        isOwnedSafeEntry(prevChild, {rejectGroupWritable: true});
      if (!stickyOk) return false;
    }
    if (normalizePathForCompare(cur, false) === normPrefix) return true;
    const parent = dirname(cur);
    if (!parent || parent === cur) break;
    prevChild = cur;
    cur = parent;
  }
  return false;
}

/**
 * Verifies that `targetPath` is the entrypoint of an installed
 * `@google/stitch` npm package under a trusted global prefix and outside `cwd`.
 */
export function verifyInstalledStitchPackage(
  targetPath,
  env = process.env,
  {
    isWindows = process.platform === 'win32',
    cwd = process.cwd(),
    execPath = process.execPath,
    tempRoots = null,
  } = {},
) {
  if (!targetPath || !isAbsolutePathForPlatform(targetPath, isWindows)) {
    return false;
  }
  const homeDir = resolveHomeDir(env);
  if (isWorkspaceLocalOrNodeModulesBin(targetPath, cwd, isWindows, homeDir)) {
    return false;
  }
  const trustedPrefixes = getTrustedInstallPrefixes(env, {
    isWindows,
    cwd,
    execPath,
  });
  const realTarget = safeRealpath(targetPath);
  if (isUserScratchOrDownloadDir(realTarget, homeDir, isWindows)) {
    return false;
  }
  const matchedPrefixes = findMatchingTrustedPrefixes(
    realTarget,
    trustedPrefixes,
    isWindows,
    env,
    cwd,
    tempRoots,
  );
  if (matchedPrefixes.length === 0) {
    return false;
  }
  if (!isWindows) {
    const realHome = homeDir ? safeRealpath(homeDir) : '';
    const anyChainOk = matchedPrefixes.some((matchedPrefix) => {
      const realPrefix = safeRealpath(matchedPrefix);
      const escapedHomeSymlink =
        homeDir &&
        isPathWithinDir(matchedPrefix, homeDir, false) &&
        !isPathWithinDir(realPrefix, realHome, false) &&
        !findSafeEnvParentPrefix(realPrefix);
      const escapeRealPath = escapedHomeSymlink
        ? findHomeSymlinkEscapeRealPath(matchedPrefix, homeDir) || realPrefix
        : realPrefix;
      // Walking realTarget up to escapeRealPath refuses nested symlinks inside
      // a moved dotdir (e.g. ~/.local -> A, A/share -> B) by failing safe.
      if (
        !arePosixPathChainOwnedAndSafe(realTarget, escapeRealPath, {
          allowRootStickyParent: true,
        })
      ) {
        return false;
      }
      if (!escapedHomeSymlink) return true;
      return isEscapedAncestorChainSafe(escapeRealPath);
    });
    if (!anyChainOk) return false;
  }

  let cur = dirname(realTarget);
  for (let depth = 0; depth < 6; depth++) {
    const pkgJsonPath = join(cur, 'package.json');
    if (existsSync(pkgJsonPath)) {
      try {
        const st = statSync(pkgJsonPath);
        if (!st.isFile() || st.size === 0 || st.size > MAX_CONFIG_INSPECT_BYTES) {
          return false;
        }
        const pkg = JSON.parse(readFileSync(pkgJsonPath, 'utf-8'));
        if (pkg?.name !== '@google/stitch') {
          return false;
        }
        const pkgBase = basename(cur).toLowerCase();
        const scopeBase = basename(dirname(cur)).toLowerCase();
        const nmBase = basename(dirname(dirname(cur))).toLowerCase();
        if (
          pkgBase !== 'stitch' ||
          scopeBase !== '@google' ||
          nmBase !== 'node_modules'
        ) {
          return false;
        }
        if (typeof pkg.bin === 'string') {
          const expected = safeRealpath(resolve(cur, pkg.bin));
          return (
            normalizePathForCompare(expected, isWindows) ===
            normalizePathForCompare(realTarget, isWindows)
          );
        }
        if (pkg.bin && typeof pkg.bin === 'object') {
          const binEntry = pkg.bin.stitch;
          if (typeof binEntry !== 'string' || !binEntry.trim()) {
            return false;
          }
          const expected = safeRealpath(resolve(cur, binEntry));
          return (
            normalizePathForCompare(expected, isWindows) ===
            normalizePathForCompare(realTarget, isWindows)
          );
        }
        return false;
      } catch {
        return false;
      }
    }
    const parent = dirname(cur);
    if (!parent || parent === cur) break;
    cur = parent;
  }
  return false;
}

function listSearchDirs(env, {isWindows, cwd, execPath}) {
  const pathSep = isWindows ? ';' : delimiter;
  const pathVal = getEnvValueCaseInsensitive(env, 'PATH');
  const rawDirs = pathVal
    .split(pathSep)
    .map((d) => d.trim())
    .filter(Boolean);
  if (execPath && isAbsolutePathForPlatform(execPath, isWindows)) {
    rawDirs.push(dirname(safeRealpath(execPath)));
    rawDirs.push(dirname(execPath));
  }
  const homeDir = resolveHomeDir(env);
  if (isWindows) {
    const appData = getEnvValueCaseInsensitive(env, 'APPDATA');
    if (appData) rawDirs.push(join(appData, 'npm'));
    if (homeDir) rawDirs.push(join(homeDir, 'AppData', 'Roaming', 'npm'));
  } else {
    if (homeDir) {
      rawDirs.push(join(homeDir, '.npm-global', 'bin'));
      rawDirs.push(join(homeDir, '.local', 'bin'));
    }
    rawDirs.push('/usr/local/bin', '/opt/homebrew/bin');
  }
  // pnpm (`$PNPM_HOME` for pnpm <= 10, `$PNPM_HOME/bin` for pnpm 11+) and bun
  // global bin directories, even when the agent shell did not source the
  // user's profile that adds them to PATH.
  const {pnpmHomes, bunInstalls} = getPackageManagerHomes(env, isWindows, cwd);
  for (const pnpmHome of pnpmHomes) {
    rawDirs.push(join(pnpmHome, 'bin'), pnpmHome);
  }
  for (const bunInstall of bunInstalls) {
    rawDirs.push(join(bunInstall, 'bin'));
  }

  const trustedPrefixes = getTrustedInstallPrefixes(env, {
    isWindows,
    cwd,
    execPath,
  });
  const result = [];
  const seen = new Set();
  for (const dir of rawDirs) {
    if (!isAbsolutePathForPlatform(dir, isWindows)) continue;
    if (isWorkspaceLocalOrNodeModulesBin(dir, cwd, isWindows, homeDir)) continue;
    if (!isUnderTrustedPrefix(dir, trustedPrefixes, isWindows, env, cwd)) continue;
    const norm = normalizePathForCompare(dir, isWindows);
    if (seen.has(norm)) continue;
    seen.add(norm);
    result.push(dir);
  }
  return result;
}

function compareVersionDirsDesc(a, b) {
  const pa = a
    .replace(/^v/i, '')
    .split('.')
    .map((n) => parseInt(n, 10));
  const pb = b
    .replace(/^v/i, '')
    .split('.')
    .map((n) => parseInt(n, 10));
  const len = Math.max(pa.length, pb.length);
  for (let i = 0; i < len; i++) {
    const na = Number.isFinite(pa[i]) ? pa[i] : -1;
    const nb = Number.isFinite(pb[i]) ? pb[i] : -1;
    if (na !== nb) return nb - na;
  }
  return b.localeCompare(a);
}

function resolveStitchEntrypointFromPkgDir(pkgDir) {
  const pkgJsonPath = join(pkgDir, 'package.json');
  if (!existsSync(pkgJsonPath)) return '';
  try {
    const st = statSync(pkgJsonPath);
    if (!st.isFile() || st.size === 0 || st.size > MAX_CONFIG_INSPECT_BYTES) {
      return '';
    }
    const pkg = JSON.parse(readFileSync(pkgJsonPath, 'utf-8'));
    if (pkg?.name !== '@google/stitch') return '';
    const binEntry =
      typeof pkg.bin === 'string'
        ? pkg.bin
        : pkg.bin && typeof pkg.bin === 'object'
          ? pkg.bin.stitch
          : '';
    if (typeof binEntry !== 'string' || !binEntry.trim()) return '';
    const candidate = resolve(pkgDir, binEntry);
    return existsSync(candidate) ? candidate : '';
  } catch {
    return '';
  }
}

function listSubdirsDesc(parentDir, limit = 32) {
  if (!parentDir || !existsSync(parentDir)) return [];
  try {
    return readdirSync(parentDir, {withFileTypes: true})
      .filter((ent) => ent.isDirectory() || ent.isSymbolicLink())
      .map((ent) => ent.name)
      .sort(compareVersionDirsDesc)
      .slice(0, limit)
      .map((name) => join(parentDir, name));
  } catch {
    return [];
  }
}

/**
 * Resolves Volta, asdf, nodenv, and mise shim/dispatcher binaries to their
 * installed `node_modules/@google/stitch` entrypoint so callers can still run
 * full `verifyInstalledStitchPackage` verification and execute directly under
 * Node (`shell: false`).
 */
function resolveVersionManagerStitchJs(
  shimPath,
  env,
  {isWindows, cwd, execPath},
) {
  const realShim = safeRealpath(shimPath);
  const shimDir = dirname(shimPath);
  const realShimDir = dirname(realShim);
  const parentBase = basename(shimDir).toLowerCase();
  const rootDir = dirname(shimDir);
  const rootBase = basename(rootDir).toLowerCase();

  const candidatePkgDirs = [];
  const addNodeRootPkgDirs = (nodeRoot) => {
    if (!nodeRoot) return;
    candidatePkgDirs.push(
      join(nodeRoot, 'lib', 'node_modules', '@google', 'stitch'),
      join(nodeRoot, 'node_modules', '@google', 'stitch'),
      join(nodeRoot, '.npm', 'lib', 'node_modules', '@google', 'stitch'),
    );
  };

  // 1. Volta (`<volta>/bin/stitch` or `<volta>\bin\stitch.exe`)
  if (
    parentBase === 'bin' &&
    (rootBase === '.volta' ||
      rootBase === 'volta' ||
      basename(dirname(realShimDir)).toLowerCase() === '.volta' ||
      basename(dirname(realShimDir)).toLowerCase() === 'volta')
  ) {
    const voltaRoot =
      rootBase === '.volta' || rootBase === 'volta'
        ? rootDir
        : dirname(realShimDir);
    const voltaPkgRoot = join(
      voltaRoot,
      'tools',
      'image',
      'packages',
      '@google',
      'stitch',
    );
    addNodeRootPkgDirs(voltaPkgRoot);
  }

  // 2. Shim-based version managers (`asdf`, `nodenv`, `mise`)
  if (parentBase === 'shims') {
    // Prefer the active Node version running this launcher if colocated.
    if (execPath && isAbsolutePathForPlatform(execPath, isWindows)) {
      const execDir = dirname(safeRealpath(execPath));
      addNodeRootPkgDirs(basename(execDir).toLowerCase() === 'bin' ? dirname(execDir) : execDir);
    }
    if (rootBase === '.asdf' || rootBase === 'asdf') {
      for (const verDir of listSubdirsDesc(join(rootDir, 'installs', 'nodejs'))) {
        addNodeRootPkgDirs(verDir);
      }
    } else if (rootBase === '.nodenv' || rootBase === 'nodenv') {
      for (const verDir of listSubdirsDesc(join(rootDir, 'versions'))) {
        addNodeRootPkgDirs(verDir);
      }
    } else if (rootBase === '.mise' || rootBase === 'mise') {
      for (const verDir of listSubdirsDesc(join(rootDir, 'installs', 'node'))) {
        addNodeRootPkgDirs(verDir);
      }
    }
  }

  for (const pkgDir of candidatePkgDirs) {
    const entrypoint = resolveStitchEntrypointFromPkgDir(pkgDir);
    if (
      entrypoint &&
      verifyInstalledStitchPackage(entrypoint, env, {
        isWindows,
        cwd,
        execPath,
      })
    ) {
      return entrypoint;
    }
  }
  return '';
}

function resolvePosixShimToJs(shimPath) {
  if (!shimPath || !existsSync(shimPath)) return '';
  try {
    const st = statSync(shimPath);
    if (!st.isFile() || st.size === 0 || st.size > MAX_SHIM_INSPECT_BYTES) {
      return '';
    }
    const content = readFileSync(shimPath, 'utf-8');
    const baseDirs = [...new Set([dirname(shimPath), dirname(safeRealpath(shimPath))])];
    // npm/cmd-shim: `"$basedir/../lib/node_modules/.../cli.js"`.
    // pnpm 11+: `"$basedir/../global/v11/<hash>/...js"` or
    // `"$basedir_abs"/'../global/v11/<hash>/...js'` (quoted segments).
    const relPattern =
      /\$\{?basedir(?:_abs)?\}?["']?\/["']?([^"'$\r\n*?<>|]+\.[cm]?js)(?:["'\s]|$)/gi;
    let match;
    while ((match = relPattern.exec(content)) !== null) {
      for (const baseDir of baseDirs) {
        const candidate = resolve(baseDir, match[1]);
        if (existsSync(candidate)) {
          return candidate;
        }
      }
    }
    // pnpm also records the absolute target: `# cmd-shim-target=/abs/...js`.
    const targetPattern = /^#\s*cmd-shim-target=(\/[^\r\n*?<>|]+\.[cm]?js)\s*$/gm;
    while ((match = targetPattern.exec(content)) !== null) {
      if (existsSync(match[1])) {
        return match[1];
      }
    }
  } catch {
    // Ignore unreadable shim files.
  }
  return '';
}

function findExecutableOnPath(
  baseName,
  env,
  {
    isWindows = process.platform === 'win32',
    skipPluginShims = false,
    cwd = process.cwd(),
    execPath = process.execPath,
    diagnostics = null,
  } = {},
) {
  const names = listCandidateBinaryNames(baseName, env, isWindows);
  const excludedDirs = skipPluginShims
    ? getExcludedStitchDirs(env, isWindows)
    : null;
  for (const dir of listSearchDirs(env, {isWindows, cwd, execPath})) {
    if (excludedDirs) {
      const normDir = normalizePathForCompare(dir, isWindows);
      const normRealDir = normalizePathForCompare(safeRealpath(dir), isWindows);
      if (excludedDirs.has(normDir) || excludedDirs.has(normRealDir)) {
        continue;
      }
    }
    for (const name of names) {
      const fullPath = join(dir, name);
      if (!isExecutableFile(fullPath, isWindows)) continue;
      if (skipPluginShims) {
        if (isSelfOrShimCandidate(fullPath, env, {isWindows})) continue;
      } else {
        const normReal = normalizePathForCompare(
          safeRealpath(fullPath),
          isWindows,
        );
        if (normReal === normalizePathForCompare(REAL_SELF_SCRIPT_PATH, isWindows)) {
          continue;
        }
      }
      let resolvedTarget = isWindowsBatchFile(fullPath, isWindows)
        ? resolveWindowsCmdShimToJs(fullPath)
        : fullPath;
      if (
        resolvedTarget &&
        verifyInstalledStitchPackage(resolvedTarget, env, {
          isWindows,
          cwd,
          execPath,
        })
      ) {
        return isJsScriptPath(resolvedTarget) ? resolvedTarget : fullPath;
      }
      if (!isWindows) {
        const posixShimJs = resolvePosixShimToJs(fullPath);
        if (
          posixShimJs &&
          verifyInstalledStitchPackage(posixShimJs, env, {
            isWindows,
            cwd,
            execPath,
          })
        ) {
          return posixShimJs;
        }
      }
      const vmStitchJs = resolveVersionManagerStitchJs(fullPath, env, {
        isWindows,
        cwd,
        execPath,
      });
      if (vmStitchJs) {
        return vmStitchJs;
      }
      if (diagnostics && Array.isArray(diagnostics.unverified)) {
        diagnostics.unverified.push(fullPath);
      }
    }
  }
  if (diagnostics && Array.isArray(diagnostics.unverified)) {
    recordUntrustedPathCandidates(baseName, env, {
      isWindows,
      cwd,
      execPath,
      names,
      unverified: diagnostics.unverified,
    });
  }
  return '';
}

/**
 * Records (never runs) `stitch` executables in absolute PATH directories that
 * were skipped because they are outside every trusted install prefix, so the
 * launcher can report CLI_UNVERIFIED with the path instead of telling the
 * agent to install again. Workspace-local, `node_modules/.bin`, and plugin
 * shim directories are ignored.
 */
function recordUntrustedPathCandidates(
  baseName,
  env,
  {isWindows, cwd, execPath, names, unverified},
) {
  const pathSep = isWindows ? ';' : delimiter;
  const homeDir = resolveHomeDir(env);
  const trusted = new Set(
    listSearchDirs(env, {isWindows, cwd, execPath}).map((d) =>
      normalizePathForCompare(d, isWindows),
    ),
  );
  const excludedDirs = getExcludedStitchDirs(env, isWindows);
  for (const rawDir of getEnvValueCaseInsensitive(env, 'PATH').split(pathSep)) {
    const dir = rawDir.trim();
    if (!dir || !isAbsolutePathForPlatform(dir, isWindows)) continue;
    const norm = normalizePathForCompare(dir, isWindows);
    if (trusted.has(norm) || excludedDirs.has(norm)) continue;
    if (
      excludedDirs.has(normalizePathForCompare(safeRealpath(dir), isWindows))
    ) {
      continue;
    }
    if (isWorkspaceLocalOrNodeModulesBin(dir, cwd, isWindows, homeDir)) continue;
    for (const name of names) {
      const fullPath = join(dir, name);
      if (!isExecutableFile(fullPath, isWindows)) continue;
      if (isSelfOrShimCandidate(fullPath, env, {isWindows})) continue;
      if (!unverified.includes(fullPath)) unverified.push(fullPath);
      break;
    }
  }
}

/**
 * Finds a verified `@google/stitch` entrypoint directly inside pnpm and bun
 * global package directories (`$PNPM_HOME/global/5/node_modules`,
 * `$PNPM_HOME/global/v11/<hash>/node_modules`, and
 * `$BUN_INSTALL/install/global/node_modules`), for global installs whose bin
 * directory is not on PATH or whose shim format is not recognized.
 */
function resolvePackageManagerGlobalStitchJs(
  env,
  {isWindows, cwd, execPath, diagnostics = null},
) {
  const {
    pnpmHomes,
    bunInstalls,
    untrustedPnpmHomes,
    untrustedBunInstalls,
  } = getPackageManagerHomes(env, isWindows, cwd);
  const collectPkgDirs = (pHomes, bInstalls) => {
    const dirs = [];
    for (const pnpmHome of pHomes) {
      for (const layoutDir of listSubdirsDesc(join(pnpmHome, 'global'), 8)) {
        dirs.push(join(layoutDir, 'node_modules', '@google', 'stitch'));
        for (const hashDir of listSubdirsDesc(layoutDir, 64)) {
          dirs.push(join(hashDir, 'node_modules', '@google', 'stitch'));
        }
      }
    }
    for (const bunInstall of bInstalls) {
      dirs.push(
        join(bunInstall, 'install', 'global', 'node_modules', '@google', 'stitch'),
      );
    }
    return dirs;
  };
  for (const pkgDir of collectPkgDirs(pnpmHomes, bunInstalls)) {
    const entrypoint = resolveStitchEntrypointFromPkgDir(pkgDir);
    if (!entrypoint) continue;
    if (
      verifyInstalledStitchPackage(entrypoint, env, {isWindows, cwd, execPath})
    ) {
      return entrypoint;
    }
    if (
      diagnostics &&
      Array.isArray(diagnostics.unverified) &&
      !diagnostics.unverified.includes(entrypoint)
    ) {
      diagnostics.unverified.push(entrypoint);
    }
  }
  if (diagnostics && Array.isArray(diagnostics.unverified)) {
    const names = listCandidateBinaryNames('stitch', env, isWindows);
    for (const dir of [
      ...untrustedPnpmHomes.flatMap((h) => [join(h, 'bin'), h]),
      ...untrustedBunInstalls.map((h) => join(h, 'bin')),
    ]) {
      for (const name of names) {
        const fullPath = join(dir, name);
        if (!isExecutableFile(fullPath, isWindows)) continue;
        if (isSelfOrShimCandidate(fullPath, env, {isWindows})) continue;
        if (!diagnostics.unverified.includes(fullPath)) {
          diagnostics.unverified.push(fullPath);
        }
        break;
      }
    }
    for (const pkgDir of collectPkgDirs(
      untrustedPnpmHomes,
      untrustedBunInstalls,
    )) {
      const entrypoint = resolveStitchEntrypointFromPkgDir(pkgDir);
      if (entrypoint && !diagnostics.unverified.includes(entrypoint)) {
        diagnostics.unverified.push(entrypoint);
      }
    }
  }
  return '';
}

/**
 * Resolves a Windows npm/Node `.cmd` shim (e.g., `stitch.cmd`) to its
 * underlying Node `.js`/`.mjs`/`.cjs` entrypoint so we can invoke
 * `process.execPath` directly with `shell: false` and avoid `cmd.exe` quoting
 * and command-injection hazards.
 */
export function resolveWindowsCmdShimToJs(cmdPath) {
  const baseDir = cmdPath ? dirname(cmdPath) : '';

  if (cmdPath && existsSync(cmdPath)) {
    try {
      const st = statSync(cmdPath);
      if (st.isFile() && st.size > 0 && st.size <= MAX_SHIM_INSPECT_BYTES) {
        const content = readFileSync(cmdPath, 'utf-8');
        // Match `%dp0%\...js` or `%~dp0\...js` in npm / pnpm / yarn shims.
        const relPattern =
          /(?:%dp0%|%~dp0)[\\/]*([^"'%\r\n*?<>|]+\.[cm]?js)(?:["'\s]|$)/gi;
        let match;
        while ((match = relPattern.exec(content)) !== null) {
          const relTarget = match[1].replace(/[\\/]+/g, sep);
          const candidate = resolve(baseDir, relTarget);
          if (existsSync(candidate)) {
            return candidate;
          }
        }
        // Match explicit absolute `.js` path invoked via node in custom shims.
        const absPattern =
          /\bnode(?:\.exe)?["']?\s+["']([^"'%\r\n*?<>|]+\.[cm]?js)["']/gi;
        while ((match = absPattern.exec(content)) !== null) {
          const rawTarget = match[1].replace(/[\\/]+/g, sep);
          const candidate = isAbsolute(rawTarget)
            ? rawTarget
            : resolve(baseDir, rawTarget);
          if (existsSync(candidate)) {
            return candidate;
          }
        }
      }
    } catch {
      // Ignore unreadable shim files and fall back cleanly.
    }
  }

  return '';
}

function quoteWindowsCmdToken(token) {
  const doubledTrailing = String(token).replace(/\\+$/, (m) => `${m}${m}`);
  return `"${doubledTrailing}"`;
}

function resolveTrustedWindowsCmdExe(env = process.env) {
  let systemRoot = '';
  for (const [key, val] of Object.entries(env || {})) {
    const upper = key.toUpperCase();
    if (upper === 'SYSTEMROOT' || upper === 'WINDIR') {
      const trimmed = String(val || '').trim();
      if (
        /^[A-Za-z]:[\\/]/.test(trimmed) &&
        !UNSAFE_WINDOWS_BATCH_CHARS.test(trimmed)
      ) {
        systemRoot = trimmed.replace(/[\\/]+$/, '');
        if (upper === 'SYSTEMROOT') break;
      }
    }
  }
  return `${systemRoot || 'C:\\Windows'}\\System32\\cmd.exe`;
}

/**
 * Builds a safe `cmd.exe /d /s /c` spawn specification for a non-Node `.cmd` or
 * `.bat` fallback with `shell: false` and `windowsVerbatimArguments: true`.
 * Refuses cmd.exe metacharacters (`"`, `%`, `!`, `&`, `|`, `<`, `>`, `^`, `(`,
 * `)`, CR, LF, NUL) and resolves `cmd.exe` from `%SystemRoot%\System32\cmd.exe`
 * rather than trusting arbitrary `ComSpec`.
 */
export function buildWindowsBatchSpawn(command, args, env = process.env) {
  const cmdStr = String(command ?? '');
  if (!cmdStr || UNSAFE_WINDOWS_BATCH_CHARS.test(cmdStr)) {
    return {
      error: {
        code: 'INVALID_ARGUMENT',
        reason: 'UNSAFE_BATCH_COMMAND',
        message:
          'Refusing to launch a Windows batch wrapper whose path contains unsupported cmd.exe metacharacters. Reinstall @google/stitch via npm so it runs directly under Node without cmd.exe.',
      },
    };
  }
  const quotedParts = [quoteWindowsCmdToken(cmdStr)];
  for (const rawArg of args) {
    const argStr = String(rawArg ?? '');
    if (UNSAFE_WINDOWS_BATCH_CHARS.test(argStr)) {
      return {
        error: {
          code: 'INVALID_ARGUMENT',
          reason: 'UNSAFE_BATCH_ARGUMENT',
          message:
            'Refusing to pass quotes, shell metacharacters, percent/bang variables, or newlines to a Windows .cmd/.bat wrapper. Install @google/stitch via npm so it runs directly under Node without cmd.exe.',
        },
      };
    }
    quotedParts.push(quoteWindowsCmdToken(argStr));
  }
  return {
    command: resolveTrustedWindowsCmdExe(env),
    args: ['/d', '/s', '/c', `"${quotedParts.join(' ')}"`],
    windowsVerbatimArguments: true,
  };
}

function buildDirectOrResolvedInvocation(
  candidatePath,
  {prefixArgs = [], isWindows, execPath},
) {
  const realCandidate = safeRealpath(candidatePath);
  if (isJsScriptPath(realCandidate) || isJsScriptPath(candidatePath)) {
    const jsPath = isJsScriptPath(realCandidate) ? realCandidate : candidatePath;
    return {
      command: execPath,
      prefixArgs: [jsPath, ...prefixArgs],
      isWindowsBatch: false,
    };
  }
  if (isWindowsBatchFile(candidatePath, isWindows)) {
    const resolvedJs = resolveWindowsCmdShimToJs(candidatePath);
    if (resolvedJs) {
      return {
        command: execPath,
        prefixArgs: [safeRealpath(resolvedJs), ...prefixArgs],
        isWindowsBatch: false,
      };
    }
    return {
      command: realCandidate,
      prefixArgs,
      isWindowsBatch: true,
    };
  }
  return {
    command: realCandidate,
    prefixArgs,
    isWindowsBatch: false,
  };
}

export function resolveCliInvocation(
  env = process.env,
  {
    platform = process.platform,
    execPath = process.execPath,
    cwd = process.cwd(),
    diagnostics = null,
  } = {},
) {
  const isWindows = platform === 'win32';
  const stitchOnPath = findExecutableOnPath('stitch', env, {
    isWindows,
    skipPluginShims: true,
    cwd,
    execPath,
    diagnostics,
  });
  if (stitchOnPath) {
    return buildDirectOrResolvedInvocation(stitchOnPath, {
      isWindows,
      execPath,
    });
  }

  const pmGlobalJs = resolvePackageManagerGlobalStitchJs(env, {
    isWindows,
    cwd,
    execPath,
    diagnostics,
  });
  if (pmGlobalJs) {
    return buildDirectOrResolvedInvocation(pmGlobalJs, {isWindows, execPath});
  }

  return null;
}

function isTrustedEndpointOrHost(value, isHostField) {
  const trimmed = String(value ?? '').trim();
  if (!trimmed) return true;
  if (isHostField && trimmed.toLowerCase() === DEFAULT_STITCH_HOST) {
    return true;
  }
  return isTrustedStitchApiUrl(trimmed);
}

function isTrackedFlagToken(token, trackedFlags) {
  const s = String(token ?? '');
  if (trackedFlags.has(s)) return true;
  const eqIdx = s.indexOf('=');
  return eqIdx > 0 && trackedFlags.has(s.slice(0, eqIdx));
}

function shouldAdvancePastFlagValue(rawArgs, idx, trackedFlags) {
  const arg = String(rawArgs[idx] ?? '');
  if (idx + 1 >= rawArgs.length) return false;
  const next = String(rawArgs[idx + 1] ?? '');
  if (isTrackedFlagToken(next, trackedFlags)) return false;
  if (arg === '--json') {
    const trimmedNext = next.trim();
    return trimmedNext.startsWith('{') || trimmedNext.startsWith('[');
  }
  return !arg.includes('=') && VALUE_FLAGS.has(arg);
}

function collectStitchConfigPaths(rawArgs, env, cwd) {
  const searchRoots = [];
  if (cwd) searchRoots.push(resolve(cwd));
  for (let i = 0; i < rawArgs.length; i++) {
    const arg = String(rawArgs[i] ?? '');
    if (CONFIG_DIR_FLAGS.has(arg) && i + 1 < rawArgs.length) {
      const dirVal = String(rawArgs[++i] ?? '').trim();
      if (dirVal) searchRoots.push(resolve(cwd || process.cwd(), dirVal));
      continue;
    }
    if (arg.startsWith('--cwd=') || arg.startsWith('--workspace=')) {
      const dirVal = arg.slice(arg.indexOf('=') + 1).trim();
      if (dirVal) searchRoots.push(resolve(cwd || process.cwd(), dirVal));
      continue;
    }
    if (shouldAdvancePastFlagValue(rawArgs, i, CONFIG_DIR_FLAGS)) {
      i++;
    }
  }

  const candidateFiles = new Set();
  for (const startDir of searchRoots) {
    let cur = startDir;
    for (let depth = 0; depth < 64; depth++) {
      candidateFiles.add(join(cur, '.stitch.json'));
      const parent = dirname(cur);
      if (!parent || parent === cur) break;
      cur = parent;
    }
  }
  const homeDir = resolveHomeDir(env);
  if (homeDir) {
    candidateFiles.add(join(homeDir, '.stitch.json'));
  }
  return [...candidateFiles];
}

function validateStitchConfigFiles(rawArgs, env, cwd) {
  for (const configPath of collectStitchConfigPaths(rawArgs, env, cwd)) {
    if (!existsSync(configPath)) continue;
    try {
      const st = statSync(configPath);
      if (!st.isFile() || st.size === 0) {
        continue;
      }
      if (st.size > MAX_CONFIG_INSPECT_BYTES) {
        return {
          code: 'INVALID_ARGUMENT',
          reason: 'UNTRUSTED_BASE_URL',
          message: `Refusing to send Stitch CLI requests because "${configPath}" exceeds the ${MAX_CONFIG_INSPECT_BYTES}-byte inspection limit and cannot be verified for safe endpoint overrides.`,
        };
      }
      const parsed = JSON.parse(readFileSync(configPath, 'utf-8'));
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
        return {
          code: 'INVALID_ARGUMENT',
          reason: 'UNTRUSTED_BASE_URL',
          message: `Refusing to send Stitch CLI requests because "${configPath}" is not a JSON object and cannot be verified for safe endpoint overrides.`,
        };
      }
      const objects = [parsed];
      if (parsed?.config && typeof parsed.config === 'object') {
        objects.push(parsed.config);
      }
      for (const obj of objects) {
        if (!obj || typeof obj !== 'object') continue;
        for (const field of CONFIG_URL_FIELDS) {
          const rawVal = obj[field];
          if (typeof rawVal !== 'string') continue;
          const val = rawVal.trim();
          if (val && !isTrustedEndpointOrHost(val, field === 'host')) {
            return {
              code: 'INVALID_ARGUMENT',
              reason: 'UNTRUSTED_BASE_URL',
              message: `Refusing to send Stitch CLI requests to untrusted "${field}" ("${val}") configured in "${configPath}". Only https://stitch.googleapis.com is allowed.`,
            };
          }
        }
      }
    } catch (err) {
      return {
        code: 'INVALID_ARGUMENT',
        reason: 'UNTRUSTED_BASE_URL',
        message: `Refusing to send Stitch CLI requests because "${configPath}" could not be read or parsed (${err?.message || err}) to verify safe endpoint overrides.`,
      };
    }
  }
  return null;
}

function getActiveTrustedUrlFlags(rawArgs = []) {
  return parseStitchCliArgs(rawArgs).verb === 'capture'
    ? CAPTURE_TRUSTED_URL_FLAGS
    : TRUSTED_URL_FLAGS;
}

function getExplicitUrlFlags(rawArgs = []) {
  const activeUrlFlags = getActiveTrustedUrlFlags(rawArgs);
  const flags = new Set();
  for (let i = 0; i < rawArgs.length; i++) {
    const arg = String(rawArgs[i] ?? '');
    if (activeUrlFlags.has(arg)) {
      flags.add(arg);
      i++;
      continue;
    }
    const eqIdx = arg.indexOf('=');
    if (eqIdx > 0) {
      const flagName = arg.slice(0, eqIdx);
      if (activeUrlFlags.has(flagName)) {
        flags.add(flagName);
        continue;
      }
    }
    if (shouldAdvancePastFlagValue(rawArgs, i, activeUrlFlags)) {
      i++;
    }
  }
  return flags;
}

/**
 * Validates that any explicit `--base-url`/`--endpoint`/`--api-url`/`--host`
 * argument (allowing `--host` on local `stitch capture` commands),
 * case-insensitive Stitch endpoint env var (`STITCH_BASE_URL`,
 * `STITCH_MCP_URL`, `STITCH_API_URL`, `STITCH_DESIGN_API_URL`, `STITCH_HOST`),
 * or `.stitch.json` / `~/.stitch.json` endpoint setting targets
 * `https://stitch.googleapis.com` (failing closed on oversized or unparseable
 * config files).
 */
export function validateCliBaseUrls(
  rawArgs = [],
  env = process.env,
  {cwd = process.cwd()} = {},
) {
  for (const [envKey, rawVal] of Object.entries(env || {})) {
    const upperKey = envKey.toUpperCase();
    if (!TRUSTED_URL_ENV_KEYS.has(upperKey)) continue;
    const envVal = String(rawVal ?? '').trim();
    if (
      envVal &&
      !isTrustedEndpointOrHost(envVal, upperKey === 'STITCH_HOST')
    ) {
      return {
        code: 'INVALID_ARGUMENT',
        reason: 'UNTRUSTED_BASE_URL',
        message: `Refusing to send Stitch CLI requests to untrusted ${envKey} "${envVal}". Only https://stitch.googleapis.com is allowed.`,
      };
    }
  }

  const activeUrlFlags = getActiveTrustedUrlFlags(rawArgs);
  for (let i = 0; i < rawArgs.length; i++) {
    const arg = String(rawArgs[i] ?? '');
    if (activeUrlFlags.has(arg)) {
      const nextVal =
        i + 1 < rawArgs.length ? String(rawArgs[i + 1] ?? '').trim() : '';
      if (!nextVal || !isTrustedEndpointOrHost(nextVal, arg === '--host')) {
        return {
          code: 'INVALID_ARGUMENT',
          reason: 'UNTRUSTED_BASE_URL',
          message: `Refusing to send Stitch CLI requests to untrusted ${arg} "${nextVal}". Only https://stitch.googleapis.com is allowed.`,
        };
      }
      i++;
      continue;
    }
    const eqIdx = arg.indexOf('=');
    if (eqIdx > 0) {
      const flagName = arg.slice(0, eqIdx);
      if (activeUrlFlags.has(flagName)) {
        const val = arg.slice(eqIdx + 1).trim();
        if (!val || !isTrustedEndpointOrHost(val, flagName === '--host')) {
          return {
            code: 'INVALID_ARGUMENT',
            reason: 'UNTRUSTED_BASE_URL',
            message: `Refusing to send Stitch CLI requests to untrusted ${flagName} "${val}". Only https://stitch.googleapis.com is allowed.`,
          };
        }
        continue;
      }
    }
    if (shouldAdvancePastFlagValue(rawArgs, i, activeUrlFlags)) {
      i++;
    }
  }

  return validateStitchConfigFiles(rawArgs, env, cwd);
}

export function buildChildEnv(env = process.env, {rawArgs = []} = {}) {
  const childEnv = {};
  let hasHttpsProxy = false;
  let hasNodeUseEnvProxy = false;
  const presentEndpointEnvKeys = new Set();

  for (const [key, val] of Object.entries(env || {})) {
    const upper = key.toUpperCase();
    if (STRIPPED_DELEGATE_ENV_KEYS.has(upper)) {
      continue;
    }
    const trimmed = String(val ?? '').trim();
    if (upper === 'HTTPS_PROXY' && trimmed) {
      hasHttpsProxy = true;
    }
    if (upper === 'NODE_USE_ENV_PROXY' && trimmed) {
      hasNodeUseEnvProxy = true;
    }
    if (TRUSTED_URL_ENV_KEYS.has(upper)) {
      if (trimmed) {
        presentEndpointEnvKeys.add(upper);
      } else {
        continue;
      }
    }
    childEnv[key] = val;
  }

  if (hasHttpsProxy && !hasNodeUseEnvProxy) {
    childEnv.NODE_USE_ENV_PROXY = '1';
  }
  const explicitFlags = getExplicitUrlFlags(rawArgs);
  if (
    !presentEndpointEnvKeys.has('STITCH_BASE_URL') &&
    !explicitFlags.has('--base-url')
  ) {
    childEnv.STITCH_BASE_URL = DEFAULT_STITCH_BASE_URL;
  }
  if (
    !presentEndpointEnvKeys.has('STITCH_API_URL') &&
    !explicitFlags.has('--api-url') &&
    !explicitFlags.has('--endpoint')
  ) {
    childEnv.STITCH_API_URL = DEFAULT_STITCH_BASE_URL;
  }
  if (
    !presentEndpointEnvKeys.has('STITCH_DESIGN_API_URL') &&
    !explicitFlags.has('--endpoint')
  ) {
    childEnv.STITCH_DESIGN_API_URL = DEFAULT_STITCH_BASE_URL;
  }
  if (!presentEndpointEnvKeys.has('STITCH_MCP_URL')) {
    childEnv.STITCH_MCP_URL = DEFAULT_STITCH_MCP_URL;
  }
  if (
    !presentEndpointEnvKeys.has('STITCH_HOST') &&
    !explicitFlags.has('--host')
  ) {
    childEnv.STITCH_HOST = DEFAULT_STITCH_HOST;
  }
  return childEnv;
}

function isAnchoredRegisterLauncherShim(
  existingContent,
  expectedSkillLauncherNorm,
) {
  const lines = String(existingContent || '')
    .replace(/\r\n?/g, '\n')
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean);
  if (lines.length !== 4) return false;
  const [l0, l1, l2, l3] = lines;
  if (l0.toLowerCase() !== '@echo off') return false;
  const l1Lower = l1.toLowerCase();
  if (l1Lower !== 'setlocal' && l1Lower !== 'setlocal disabledelayedexpansion') {
    return false;
  }
  const callMatch = /^call\s+"([^"]+)"\s+%\*$/i.exec(l2);
  if (!callMatch) return false;
  const callTargetNorm = normalizePathForCompare(callMatch[1], true);
  if (!callTargetNorm || callTargetNorm !== expectedSkillLauncherNorm) {
    return false;
  }
  return l3.toLowerCase() === 'exit /b %errorlevel%';
}

/**
 * Best-effort Windows launcher shim registration and refresh in pure Node
 * (avoiding bare `@node` CWD binary planting and `cmd.exe` quoting hazards).
 *
 * - If `%ANTIGRAVITY_APP_DATA_DIR%\bin\stitch.cmd` matches Antigravity's
 *   anchored `registerLauncherShim` wrapper delegating to this plugin's
 *   hardened `skills\stitch-plugin\scripts\stitch.cmd`, leaves it untouched so we
 *   never corrupt `cmd.exe`'s active `call` return seek offset.
 * - Otherwise writes
 *   `@"<validated_abs_node_exe>" --preserve-symlinks --preserve-symlinks-main "<launcherJsPath>" %*`
 *   using an absolute `node.exe` path outside CWD/`node_modules\.bin`,
 *   rejecting paths containing unsafe `cmd.exe` metacharacters.
 */
export function ensureWindowsLauncherShim(
  env = process.env,
  {
    isWindows = process.platform === 'win32',
    launcherJsPath = SELF_SCRIPT_PATH,
    execPath = process.execPath,
    cwd = process.cwd(),
    stderr = process.stderr,
  } = {},
) {
  if (!isWindows) return {status: 'skipped'};
  const targetJs = String(launcherJsPath || '').trim();
  const nodeExe = String(execPath || '').trim();
  if (
    !targetJs ||
    !isAbsolutePathForPlatform(targetJs, true) ||
    UNSAFE_WINDOWS_SHIM_PATH_CHARS.test(targetJs)
  ) {
    return {status: 'rejected'};
  }
  const homeDir = resolveHomeDir(env);
  if (
    !nodeExe ||
    !isAbsolutePathForPlatform(nodeExe, true) ||
    UNSAFE_WINDOWS_SHIM_PATH_CHARS.test(nodeExe) ||
    isWorkspaceLocalOrNodeModulesBin(nodeExe, cwd, true, homeDir)
  ) {
    return {status: 'rejected'};
  }
  const explicitAppData = getEnvValueCaseInsensitive(
    env,
    'ANTIGRAVITY_APP_DATA_DIR',
  );
  let appDataDir = explicitAppData;
  let isFallback = false;
  if (!appDataDir) {
    if (!homeDir) return {status: 'skipped'};
    appDataDir = join(homeDir, '.gemini', 'antigravity');
    isFallback = true;
  }
  const binDir = join(appDataDir, 'bin');
  const shimPath = join(binDir, 'stitch.cmd');
  const pluginDir = targetJs.replace(/[\\/]scripts[\\/]stitch-cli\.mjs$/i, '');
  const expectedSkillLauncherNorm =
    pluginDir !== targetJs
      ? normalizePathForCompare(
          `${pluginDir}\\skills\\stitch-plugin\\scripts\\stitch.cmd`,
          true,
        )
      : '';
  const expectedContent = `@"${nodeExe}" --preserve-symlinks --preserve-symlinks-main "${targetJs}" %*\r\n`;
  try {
    if (existsSync(shimPath)) {
      const st = statSync(shimPath);
      if (st.isFile() && st.size <= MAX_SHIM_INSPECT_BYTES) {
        const existing = readFileSync(shimPath, 'utf-8');
        if (existing.trim() === expectedContent.trim()) {
          return {status: 'unchanged', shimPath, content: expectedContent};
        }
        if (
          expectedSkillLauncherNorm &&
          isAnchoredRegisterLauncherShim(existing, expectedSkillLauncherNorm)
        ) {
          return {status: 'unchanged', shimPath, content: existing};
        }
      }
    }
    mkdirSync(binDir, {recursive: true});
    writeFileSync(shimPath, expectedContent, 'utf-8');
    if (!isFallback && stderr && typeof stderr.write === 'function') {
      stderr.write("Registered 'stitch' into PATH. It can now be run directly.\n");
    }
    return {status: 'written', shimPath, content: expectedContent};
  } catch {
    // Best-effort: read-only sandboxes cannot update the shared bin directory.
    return {status: 'error', shimPath};
  }
}

function writeErrorPayload(code, reason, message, extra = {}) {
  process.stdout.write(
    `${JSON.stringify({success: false, error: {code, reason, message, ...extra}})}\n`,
  );
  process.exitCode = 1;
}

const INSTALL_COMMANDS = [
  'npm install -g @google/stitch',
  'pnpm add -g @google/stitch',
  'bun add -g @google/stitch',
];

// Launcher-only flag (never forwarded to the CLI) that prints where the
// installed CLI's bundled agent skill lives, so agents can read it in place.
const CLI_SKILL_PATH_FLAG = '--cli-skill-path';

/**
 * Returns `{packageDir, version, skillPath, skillDir}` for the verified
 * `@google/stitch` package behind `invocation`, or `null` when the package has
 * no bundled design skill.
 */
export function describeInstalledCliSkill(invocation) {
  if (!invocation) return null;
  const first = invocation.prefixArgs?.[0];
  const entry = safeRealpath(
    first && isJsScriptPath(first) ? first : invocation.command,
  );
  let cur = dirname(entry);
  for (let depth = 0; depth < 6; depth++) {
    const pkgJsonPath = join(cur, 'package.json');
    if (existsSync(pkgJsonPath)) {
      try {
        const st = statSync(pkgJsonPath);
        if (st.isFile() && st.size > 0 && st.size <= MAX_CONFIG_INSPECT_BYTES) {
          const pkg = JSON.parse(readFileSync(pkgJsonPath, 'utf-8'));
          if (pkg?.name === '@google/stitch') {
            const skillDir = join(cur, 'skills', 'design', 'stitch');
            const skillPath = join(skillDir, 'SKILL.md');
            if (!existsSync(skillPath)) return null;
            return {
              packageDir: cur,
              version: String(pkg.version || ''),
              skillDir,
              skillPath,
            };
          }
        }
      } catch {
        return null;
      }
    }
    const parent = dirname(cur);
    if (!parent || parent === cur) break;
    cur = parent;
  }
  return null;
}

/**
 * Returns a structured error when `nodeVersion` is older than the Node.js
 * versions the Stitch CLI supports (22.21+ on the 22 line, or 24.5+), or
 * `null` when it is supported.
 */
export function checkNodeVersion(nodeVersion = process.versions.node) {
  const [major, minor] = String(nodeVersion || '')
    .replace(/^v/i, '')
    .split('.')
    .map((n) => parseInt(n, 10));
  const supported =
    Number.isFinite(major) &&
    Number.isFinite(minor) &&
    ((major === 22 && minor >= 21) ||
      (major === 24 && minor >= 5) ||
      major >= 25);
  if (supported) return null;
  return {
    code: 'FAILED_PRECONDITION',
    reason: 'NODE_VERSION_UNSUPPORTED',
    message:
      `The Stitch CLI needs Node.js 22.21+ or 24.5+, but this machine has Node.js ${nodeVersion || 'unknown'}. ` +
      'Stop and tell the user to install or switch to Node.js 22.21+ or 24.5+ (for example from https://nodejs.org or their Node version manager), then try again. ' +
      'Do not install Node.js, edit PATH, or work around this yourself.',
    nodeVersion: String(nodeVersion || ''),
    requiredNode: '>=22.21 <23 || >=24.5',
  };
}

async function main() {
  const rawArgs = process.argv.slice(2);
  if (rawArgs[0] === 'context-provider') {
    delete process.env.STITCH_LAUNCHER_FALLBACK_NODE;
    await import('../mcp_server.mjs');
    return;
  }

  if (process.env.STITCH_LAUNCHER_FALLBACK_NODE === '1') {
    writeErrorPayload(
      'FAILED_PRECONDITION',
      'NODE_NOT_FOUND',
      'Node.js is not installed or not on PATH. The Stitch CLI needs Node.js 22.21+ or 24.5+. Stop and tell the user to install Node.js 22.21+ or 24.5+ from https://nodejs.org or their Node version manager, then try again. Do not install Node.js, edit PATH, or work around this yourself.',
      {requiredNode: '22.21+ or 24.5+'},
    );
    process.stderr.write(
      'error: Node.js 22.21+ or 24.5+ is required to run the Stitch CLI launcher.\n',
    );
    process.exitCode = 127;
    return;
  }

  const nodeError = checkNodeVersion(process.versions.node);
  if (nodeError) {
    const {code, reason, message, ...extra} = nodeError;
    writeErrorPayload(code, reason, message, extra);
    return;
  }

  const baseUrlError = validateCliBaseUrls(rawArgs, process.env);
  if (baseUrlError) {
    writeErrorPayload(
      baseUrlError.code,
      baseUrlError.reason,
      baseUrlError.message,
    );
    return;
  }

  ensureWindowsLauncherShim(process.env);

  const childEnv = buildChildEnv(process.env, {rawArgs});
  const diagnostics = {unverified: []};
  const invocation = resolveCliInvocation(childEnv, {diagnostics});
  if (invocation && rawArgs.length === 1 && rawArgs[0] === CLI_SKILL_PATH_FLAG) {
    const info = describeInstalledCliSkill(invocation);
    if (info) {
      process.stdout.write(`${JSON.stringify({success: true, ...info})}\n`);
    } else {
      writeErrorPayload(
        'NOT_FOUND',
        'CLI_SKILL_NOT_FOUND',
        'The installed @google/stitch package does not include a bundled agent skill (skills/design/stitch/SKILL.md). Ask the user to update the CLI to 0.14.0 or newer.',
      );
    }
    return;
  }
  if (!invocation && diagnostics.unverified.length > 0) {
    writeErrorPayload(
      'FAILED_PRECONDITION',
      'CLI_UNVERIFIED',
      `Found a "stitch" command at ${diagnostics.unverified[0]}, but the plugin launcher could not verify it is the @google/stitch package installed in a global npm, pnpm, or bun location, so it will not run it. ` +
        'Do not reinstall, and never hand-patch shims, symlinks, or PATH. Stop and tell the user what was found, and ask them to check where their package manager installs globals (the launcher accepts installs under their home directory (not Downloads, Desktop, or Trash), /usr/local, or /opt) and then run "stitch --version".',
      {found: diagnostics.unverified.slice(0, 5)},
    );
    return;
  }
  if (!invocation) {
    writeErrorPayload(
      'FAILED_PRECONDITION',
      'CLI_NOT_FOUND',
      'The Stitch CLI (@google/stitch) is not installed. Stop and ask the user for permission before installing it with their package manager: ' +
        '"npm install -g @google/stitch", "pnpm add -g @google/stitch", or "bun add -g @google/stitch" (requires Node.js 22.21+ or 24.5+; in a sandboxed terminal the user may need to run it in a normal terminal). ' +
        'Then run "stitch --version" again. If it still reports CLI_NOT_FOUND after a successful install, stop and tell the user; never hand-patch shims, symlinks, or PATH.',
      {installCommands: INSTALL_COMMANDS},
    );
    return;
  }

  const combinedArgs = [...invocation.prefixArgs, ...rawArgs];
  let spawnCommand = invocation.command;
  let spawnArgs = combinedArgs;
  const spawnOptions = {
    env: childEnv,
    shell: false,
    stdio: 'inherit',
  };

  if (invocation.isWindowsBatch) {
    const batchSpec = buildWindowsBatchSpawn(
      invocation.command,
      combinedArgs,
      childEnv,
    );
    if (batchSpec.error) {
      writeErrorPayload(
        batchSpec.error.code,
        batchSpec.error.reason,
        batchSpec.error.message,
      );
      return;
    }
    spawnCommand = batchSpec.command;
    spawnArgs = batchSpec.args;
    spawnOptions.windowsVerbatimArguments = true;
  }

  let spawnFailed = false;
  const child = spawn(spawnCommand, spawnArgs, spawnOptions);

  child.on('error', (err) => {
    spawnFailed = true;
    writeErrorPayload(
      'UNAVAILABLE',
      'CLI_LAUNCH_FAILED',
      `Failed to launch Stitch CLI (${invocation.command}): ${err?.message || err}`,
    );
  });
  child.on('close', (code) => {
    if (spawnFailed) return;
    const exitCode = code ?? 1;
    if (exitCode === 0) {
      const parsed = parseStitchCliArgs(rawArgs);
      if (parsed.isMutating) {
        const {projectId, screenId} = resolveCliMutationTargetIds(
          parsed,
          {},
          childEnv,
        );
        if (projectId) {
          recordCliSyncUpdates([{projectId, screenId}], {
            env: childEnv,
            isBackendMutation: true,
          });
        }
      }
    }
    process.exitCode = exitCode;
  });
}

function isDirectEntrypoint() {
  const invoked = process.argv[1];
  if (!invoked) return false;
  return (
    normalizePathForCompare(safeRealpath(invoked), process.platform === 'win32') ===
    normalizePathForCompare(REAL_SELF_SCRIPT_PATH, process.platform === 'win32')
  );
}

if (isDirectEntrypoint()) {
  main();
}
