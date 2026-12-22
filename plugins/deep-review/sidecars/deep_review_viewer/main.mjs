/**
 * Deep Review UI Sidecar backend (Node SDK).
 *
 * Single-owner local HTTP backend for the Deep Review split-pane manuscript
 * and margin-comments viewer. Owns `${PLUGIN_DATA}/reviews/<id>/` exclusively
 * and serializes per-review mutations with an in-process Promise queue.
 */

import { spawn } from 'node:child_process';
import { createHash, randomBytes, timingSafeEqual } from 'node:crypto';
import {
  chmodSync,
  closeSync,
  constants as fsConstants,
  existsSync,
  fstatSync,
  lstatSync,
  mkdirSync,
  mkdtempSync,
  openSync,
  readdirSync,
  readFileSync,
  readSync,
  realpathSync,
  renameSync,
  rmSync,
  statSync,
  writeFileSync,
} from 'node:fs';
import { Server } from 'node:http';
import { dirname, isAbsolute, join, resolve } from 'node:path';
import { PassThrough } from 'node:stream';
import { fileURLToPath } from 'node:url';
import { Response, SidecarApp } from 'sidecar_sdk';

const __dirname = dirname(fileURLToPath(import.meta.url));
const O_NOFOLLOW = fsConstants.O_NOFOLLOW || 0;
const O_NONBLOCK = fsConstants.O_NONBLOCK || 0;

const SAFE_ID_RE = /^[A-Za-z0-9_][A-Za-z0-9._-]{0,127}$/;
const PAGE_FILE_RE = /^page[-_]?(\d+)\.(png|jpe?g|webp)$/i;
const BASE64_RE = /^[A-Za-z0-9+/]*={0,2}$/;
const DATA_URL_RE = /^data:(image\/(?:png|jpeg|webp));base64,([A-Za-z0-9+/=]+)$/i;

const MAX_IMPORT_BODY_BYTES = 100 * 1024 * 1024;
const MAX_DISMISS_BODY_BYTES = 64 * 1024;
const MAX_SIDECAR_RPC_BODY_BYTES = 1024 * 1024;
const MAX_PAYLOAD_JSON_BYTES = 10 * 1024 * 1024;
const MAX_TEXT_BYTES = 10 * 1024 * 1024;
const MAX_PDF_BYTES = 50 * 1024 * 1024;
const MAX_PAGE_IMAGE_BYTES = 15 * 1024 * 1024;
function parseBoundedIntEnv(name, fallback, min, max) {
  const raw = process.env[name];
  if (typeof raw !== 'string' || !/^\d+$/.test(raw.trim())) return fallback;
  const val = Number.parseInt(raw.trim(), 10);
  return Number.isSafeInteger(val) && val >= min && val <= max ? val : fallback;
}

const MAX_IMPORT_PAGES = 200;
const MAX_PAGE_NUMBER = 10000;
const RASTERIZE_TIMEOUT_MS = parseBoundedIntEnv(
  'DEEP_REVIEW_RASTERIZE_TIMEOUT_MS',
  30_000,
  100,
  120_000,
);
const RASTERIZE_KILL_GRACE_MS = 2_000;

const PDF_MAGIC = Buffer.from('%PDF-', 'ascii');
const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

const SECURITY_HEADERS = Object.freeze({
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'no-referrer',
  'Cache-Control': 'no-store',
  'Content-Security-Policy':
    "default-src 'self'; img-src 'self' data: blob:; " +
    "style-src 'self' 'unsafe-inline'; script-src 'self'; " +
    "object-src 'none'",
});
const PDF_CSP = "default-src 'self'; object-src 'self'; script-src 'none'";

const UI_TOKEN =
  typeof process.env.ANTIGRAVITY_SIDECAR_UI_TOKEN === 'string' &&
  process.env.ANTIGRAVITY_SIDECAR_UI_TOKEN.length > 0
    ? process.env.ANTIGRAVITY_SIDECAR_UI_TOKEN
    : null;
const UI_TOKEN_DIGEST = UI_TOKEN
  ? createHash('sha256').update(UI_TOKEN, 'utf8').digest()
  : null;

const STATIC_SPECS = new Map([
  ['/', ['index.html', 'text/html; charset=utf-8']],
  ['/index.html', ['index.html', 'text/html; charset=utf-8']],
  ['/styles.css', ['styles.css', 'text/css; charset=utf-8']],
  ['/app.mjs', ['app.mjs', 'text/javascript; charset=utf-8']],
]);

const STATIC_ROUTES = new Map();
for (const [route, [filename, contentType]] of STATIC_SPECS) {
  const fullPath = join(__dirname, filename);
  if (existsSync(fullPath)) {
    STATIC_ROUTES.set(route, {
      status: 200,
      contentType,
      body: readFileSync(fullPath),
    });
  }
}

const reviewQueues = new Map();

function withReviewLock(id, fn) {
  const prev = reviewQueues.get(id) || Promise.resolve();
  const run = prev.then(fn, fn);
  let cleanup;
  const clear = () => {
    if (reviewQueues.get(id) === cleanup) {
      reviewQueues.delete(id);
    }
  };
  cleanup = run.then(clear, clear);
  reviewQueues.set(id, cleanup);
  return run;
}

function isPlainObject(value) {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
}

function getPluginDataCandidate() {
  for (const raw of [process.env.PLUGIN_DATA, process.env.ANTIGRAVITY_PLUGIN_DATA]) {
    if (typeof raw === 'string') {
      const trimmed = raw.trim();
      if (trimmed && isAbsolute(trimmed)) return trimmed;
    }
  }
  return resolve(process.cwd(), '.deep_review_data');
}

function resolvePluginDataDir({ create = false } = {}) {
  const candidate = getPluginDataCandidate();
  if (create) {
    try {
      mkdirSync(candidate, { recursive: true, mode: 0o700 });
    } catch (err) {
      if (err?.code === 'ENOTDIR') {
        return { ok: false, status: 400, error: 'Invalid storage path.' };
      }
      if (err?.code !== 'EEXIST') {
        return { ok: false, status: 500, error: 'Failed to prepare storage.' };
      }
    }
  }
  let lst;
  try {
    lst = lstatSync(candidate);
  } catch (err) {
    if (err?.code === 'ENOENT') {
      return { ok: true, exists: false, dir: candidate };
    }
    if (err?.code === 'ENOTDIR') {
      return { ok: false, status: 400, error: 'Invalid storage path.' };
    }
    return { ok: false, status: 500, error: 'Failed to inspect storage.' };
  }
  let st;
  try {
    st = lst.isSymbolicLink() ? statSync(candidate) : lst;
  } catch {
    return { ok: false, status: 400, error: 'Invalid storage path.' };
  }
  if (!st.isDirectory()) {
    return { ok: false, status: 400, error: 'Invalid storage path.' };
  }
  let realPath;
  try {
    realPath = realpathSync(candidate);
  } catch {
    return { ok: false, status: 400, error: 'Invalid storage path.' };
  }
  return { ok: true, exists: true, dir: realPath };
}

function inspectChildDir(canonicalParent, segment, { create = false } = {}) {
  if (!SAFE_ID_RE.test(segment)) {
    return { ok: false, status: 400, error: 'Invalid directory name.' };
  }
  const expected = join(canonicalParent, segment);
  if (create) {
    try {
      mkdirSync(expected, { mode: 0o700 });
    } catch (err) {
      if (err?.code !== 'EEXIST') {
        return { ok: false, status: 500, error: 'Failed to prepare storage.' };
      }
    }
  }
  let lst;
  try {
    lst = lstatSync(expected);
  } catch (err) {
    if (err?.code === 'ENOENT') {
      return { ok: true, exists: false, dir: expected };
    }
    return { ok: false, status: 500, error: 'Failed to inspect storage.' };
  }
  if (lst.isSymbolicLink() || !lst.isDirectory()) {
    return { ok: false, status: 400, error: 'Invalid storage path.' };
  }
  let realPath;
  try {
    realPath = realpathSync(expected);
  } catch {
    return { ok: false, status: 400, error: 'Invalid storage path.' };
  }
  if (realPath !== expected) {
    return { ok: false, status: 400, error: 'Symlink path rejected.' };
  }
  return { ok: true, exists: true, dir: realPath, mtimeMs: lst.mtimeMs };
}

function getReviewsRoot({ create = false } = {}) {
  const baseRes = resolvePluginDataDir({ create });
  if (!baseRes.ok || !baseRes.exists) return baseRes;
  return inspectChildDir(baseRes.dir, 'reviews', { create });
}

function readSafeFile(canonicalDir, filename, maxBytes) {
  const target = join(canonicalDir, filename);
  let fd;
  try {
    fd = openSync(target, fsConstants.O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
  } catch (err) {
    if (err?.code === 'ENOENT') return { ok: false, missing: true };
    return { ok: false, missing: false, error: 'Failed to open file.' };
  }
  try {
    const st = fstatSync(fd);
    if (!st.isFile()) {
      return { ok: false, missing: false, error: 'Not a regular file.' };
    }
    if (st.size > maxBytes) {
      return { ok: false, missing: false, error: 'File exceeds size limit.' };
    }
    if (realpathSync(target) !== target) {
      return { ok: false, missing: false, error: 'Symlink file rejected.' };
    }
    const chunks = [];
    let total = 0;
    const buf = Buffer.allocUnsafe(Math.min(Math.max(st.size, 1), 65536));
    while (true) {
      const n = readSync(fd, buf, 0, buf.length, null);
      if (n === 0) break;
      total += n;
      if (total > maxBytes) {
        return { ok: false, missing: false, error: 'File exceeds size limit.' };
      }
      chunks.push(Buffer.from(buf.subarray(0, n)));
    }
    return { ok: true, bytes: Buffer.concat(chunks, total), mtimeMs: st.mtimeMs };
  } catch {
    return { ok: false, missing: false, error: 'Failed to read file.' };
  } finally {
    closeSync(fd);
  }
}

function atomicWriteFile(dir, filename, content) {
  const tmpName = `.tmp-${filename}-${randomBytes(6).toString('hex')}`;
  const tmpPath = join(dir, tmpName);
  const targetPath = join(dir, filename);
  try {
    writeFileSync(tmpPath, content, { flag: 'wx', mode: 0o600 });
    renameSync(tmpPath, targetPath);
  } catch (err) {
    try {
      rmSync(tmpPath, { force: true });
    } catch {
      // Ignore cleanup errors.
    }
    throw err;
  }
}

function mimeForPageFilename(name) {
  const lower = name.toLowerCase();
  if (lower.endsWith('.png')) return 'image/png';
  if (lower.endsWith('.jpg') || lower.endsWith('.jpeg')) return 'image/jpeg';
  if (lower.endsWith('.webp')) return 'image/webp';
  return null;
}

function listPageFiles(canonicalReviewDir) {
  const pagesRes = inspectChildDir(canonicalReviewDir, 'pages');
  if (!pagesRes.ok || !pagesRes.exists) return [];
  const byPage = new Map();
  let entries;
  try {
    entries = readdirSync(pagesRes.dir).sort();
  } catch {
    return [];
  }
  for (const name of entries) {
    const match = PAGE_FILE_RE.exec(name);
    if (!match) continue;
    const pageNum = Number.parseInt(match[1], 10);
    if (!Number.isSafeInteger(pageNum) || pageNum <= 0 || pageNum > MAX_PAGE_NUMBER) {
      continue;
    }
    if (byPage.has(pageNum)) continue;
    const full = join(pagesRes.dir, name);
    try {
      const lst = lstatSync(full);
      if (lst.isSymbolicLink() || !lst.isFile()) continue;
      if (realpathSync(full) !== full) continue;
      byPage.set(pageNum, { page: pageNum, filename: name, mime: mimeForPageFilename(name) });
    } catch {
      continue;
    }
  }
  return [...byPage.values()].sort((a, b) => a.page - b.page).slice(0, MAX_IMPORT_PAGES);
}

function readReviewSummary(rootDir, id) {
  const dirRes = inspectChildDir(rootDir, id);
  if (!dirRes.ok || !dirRes.exists) return null;
  const fileRes = readSafeFile(dirRes.dir, 'review_comments.json', MAX_PAYLOAD_JSON_BYTES);
  if (!fileRes.ok) return null;
  let payload;
  try {
    payload = JSON.parse(fileRes.bytes.toString('utf8'));
  } catch {
    return null;
  }
  if (!isPlainObject(payload)) return null;
  const comments = Array.isArray(payload.comments) ? payload.comments : [];
  const activeCount = comments.filter((c) => isPlainObject(c) && !c.dismissed).length;
  return {
    id,
    displayName:
      typeof payload.document?.display_name === 'string' && payload.document.display_name.trim()
        ? payload.document.display_name.trim()
        : id,
    exportedAt: typeof payload.exported_at === 'string' ? payload.exported_at : null,
    totalComments: comments.length,
    activeComments: activeCount,
    mtimeMs: fileRes.mtimeMs,
  };
}

function listAllReviewsFromRoot(rootDir) {
  let entries;
  try {
    entries = readdirSync(rootDir);
  } catch {
    return [];
  }
  const items = [];
  for (const name of entries) {
    if (!SAFE_ID_RE.test(name)) continue;
    const summary = readReviewSummary(rootDir, name);
    if (summary) items.push(summary);
  }
  items.sort((a, b) => b.mtimeMs - a.mtimeMs || a.id.localeCompare(b.id));
  return items;
}

function listAllReviews() {
  const rootRes = getReviewsRoot({ create: false });
  if (!rootRes.ok || !rootRes.exists) return [];
  return listAllReviewsFromRoot(rootRes.dir);
}

function decodeBase64Strict(raw, maxBytes) {
  if (typeof raw !== 'string') return null;
  const cleaned = raw.replace(/\s+/g, '');
  if (!cleaned || cleaned.length % 4 !== 0 || !BASE64_RE.test(cleaned)) {
    return null;
  }
  const approxBytes = Math.floor((cleaned.length * 3) / 4);
  if (approxBytes > maxBytes + 3) return null;
  const buf = Buffer.from(cleaned, 'base64');
  if (buf.length === 0 || buf.length > maxBytes) return null;
  return buf;
}

function matchesImageMagic(bytes, mime) {
  if (mime === 'image/png') {
    return bytes.length >= 8 && bytes.subarray(0, 8).equals(PNG_MAGIC);
  }
  if (mime === 'image/jpeg') {
    return bytes.length >= 3 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff;
  }
  if (mime === 'image/webp') {
    return (
      bytes.length >= 12 &&
      bytes.subarray(0, 4).toString('ascii') === 'RIFF' &&
      bytes.subarray(8, 12).toString('ascii') === 'WEBP'
    );
  }
  return false;
}

function extForMime(mime) {
  if (mime === 'image/png') return 'png';
  if (mime === 'image/jpeg') return 'jpg';
  if (mime === 'image/webp') return 'webp';
  return null;
}

function normalizeDerivedId(raw) {
  const cleaned = raw
    .trim()
    .replace(/[^A-Za-z0-9._-]+/g, '-')
    .replace(/^[.-]+/, '')
    .replace(/-+$/, '')
    .slice(0, 128);
  return SAFE_ID_RE.test(cleaned) ? cleaned : '';
}

function parseOptionalScalar(value, fieldName) {
  if (value === undefined || value === null) return { ok: true, value: null };
  if (typeof value === 'string') return { ok: true, value };
  if (typeof value === 'number' && Number.isFinite(value)) {
    return { ok: true, value: String(value) };
  }
  return { ok: false, error: `${fieldName} must be a string or number.` };
}

function deriveImportId(data, payload) {
  const explicit = parseOptionalScalar(data.id, 'id');
  if (!explicit.ok) return explicit;
  if (explicit.value !== null) {
    const trimmed = explicit.value.trim();
    if (!SAFE_ID_RE.test(trimmed)) {
      return { ok: false, error: 'Invalid review id.' };
    }
    return { ok: true, id: trimmed };
  }

  const revField = parseOptionalScalar(payload.review?.review_id, 'review_id');
  if (!revField.ok) return revField;
  const docField = parseOptionalScalar(payload.document?.document_id, 'document_id');
  if (!docField.ok) return docField;

  if (revField.value !== null) {
    const normRev = normalizeDerivedId(revField.value);
    if (normRev) return { ok: true, id: normRev };
  }
  if (docField.value !== null) {
    const normDoc = normalizeDerivedId(docField.value);
    if (normDoc) return { ok: true, id: normDoc };
  }
  return {
    ok: true,
    id: `review-${Date.now()}-${randomBytes(6).toString('hex')}`,
  };
}

function parseImportedPages(rawPages) {
  if (rawPages === undefined || rawPages === null) return { ok: true, pages: [] };
  if (!Array.isArray(rawPages)) {
    return { ok: false, error: 'pages must be an array.' };
  }
  if (rawPages.length > MAX_IMPORT_PAGES) {
    return { ok: false, error: `Too many pages (max ${MAX_IMPORT_PAGES}).` };
  }
  const seen = new Set();
  const parsed = [];
  for (const item of rawPages) {
    if (!isPlainObject(item)) return { ok: false, error: 'Invalid page item.' };
    const pageNum = item.page;
    if (
      typeof pageNum !== 'number' ||
      !Number.isSafeInteger(pageNum) ||
      pageNum <= 0 ||
      pageNum > MAX_PAGE_NUMBER ||
      seen.has(pageNum)
    ) {
      return { ok: false, error: 'Invalid or duplicate page number.' };
    }
    seen.add(pageNum);
    let mime = null;
    let b64 = null;
    if (typeof item.dataUrl === 'string') {
      const m = DATA_URL_RE.exec(item.dataUrl.trim());
      if (!m) return { ok: false, error: 'Invalid page dataUrl.' };
      mime = m[1].toLowerCase();
      b64 = m[2];
    } else if (typeof item.base64 === 'string') {
      mime = typeof item.mimeType === 'string' ? item.mimeType.toLowerCase() : 'image/png';
      b64 = item.base64;
    } else {
      return { ok: false, error: 'Page must provide dataUrl or base64.' };
    }
    const ext = extForMime(mime);
    if (!ext) return { ok: false, error: 'Unsupported page image MIME type.' };
    const bytes = decodeBase64Strict(b64, MAX_PAGE_IMAGE_BYTES);
    if (!bytes || !matchesImageMagic(bytes, mime)) {
      return { ok: false, error: 'Invalid page image bytes.' };
    }
    parsed.push({ page: pageNum, ext, bytes });
  }
  return { ok: true, pages: parsed };
}

function replaceDir(srcDir, targetDir, { hasExisting = false } = {}) {
  const backupDir = join(
    dirname(targetDir),
    `.old-${randomBytes(6).toString('hex')}`,
  );
  let movedOld = false;
  try {
    if (hasExisting) {
      renameSync(targetDir, backupDir);
      movedOld = true;
    }
    renameSync(srcDir, targetDir);
  } catch (err) {
    if (movedOld && !existsSync(targetDir) && existsSync(backupDir)) {
      try {
        renameSync(backupDir, targetDir);
      } catch {
        // Best-effort rollback.
      }
    }
    throw err;
  }
  if (movedOld) {
    try {
      rmSync(backupDir, { recursive: true, force: true });
    } catch {
      // Best-effort cleanup after commit.
    }
  }
}

const SUBPROCESS_ENV_KEYS = [
  'PATH', 'HOME', 'USER', 'LOGNAME', 'LANG', 'LC_ALL', 'LC_CTYPE',
  'TMPDIR', 'TEMP', 'TMP', 'SYSTEMROOT', 'COMSPEC', 'PATHEXT',
  'WINDIR', 'USERPROFILE', 'XDG_CACHE_HOME', 'FONTCONFIG_PATH',
];

function buildSubprocessEnv() {
  const env = {};
  for (const key of SUBPROCESS_ENV_KEYS) {
    if (typeof process.env[key] === 'string') {
      env[key] = process.env[key];
    }
  }
  return env;
}

function rasterizePdfToPages(pdfPath, targetPagesDir) {
  return new Promise((resolveDone) => {
    let tmpDir;
    try {
      tmpDir = mkdtempSync(join(dirname(targetPagesDir), '.raster-'));
    } catch {
      resolveDone(false);
      return;
    }
    const outPrefix = join(tmpDir, 'page');
    const child = spawn(
      'pdftoppm',
      ['-png', '-r', '150', '-f', '1', '-l', String(MAX_IMPORT_PAGES), pdfPath, outPrefix],
      { stdio: 'ignore', detached: process.platform !== 'win32', env: buildSubprocessEnv() },
    );
    let timedOut = false;
    let settled = false;
    let killGraceTimer = null;
    const cleanupTmp = () => {
      try {
        rmSync(tmpDir, { recursive: true, force: true });
      } catch {
        // Ignore cleanup errors.
      }
    };
    const killChild = () => {
      if (process.platform !== 'win32' && child.pid) {
        try {
          process.kill(-child.pid, 'SIGKILL');
        } catch {
          // Fall through to direct kill.
        }
      }
      try {
        child.kill('SIGKILL');
      } catch {
        // Ignore already-exited errors.
      }
    };
    const finish = (ok) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (killGraceTimer) clearTimeout(killGraceTimer);
      if (!ok) cleanupTmp();
      resolveDone(ok);
    };
    const timer = setTimeout(() => {
      timedOut = true;
      killChild();
      killGraceTimer = setTimeout(() => finish(false), RASTERIZE_KILL_GRACE_MS);
    }, RASTERIZE_TIMEOUT_MS);
    child.on('error', () => finish(false));
    child.on('close', (code) => {
      if (timedOut || settled || code !== 0) {
        cleanupTmp();
        finish(false);
        return;
      }
      try {
        const files = readdirSync(tmpDir)
          .filter((n) => PAGE_FILE_RE.test(n))
          .sort();
        if (files.length === 0) {
          finish(false);
          return;
        }
        chmodSync(tmpDir, 0o700);
        renameSync(tmpDir, targetPagesDir);
        finish(true);
      } catch {
        finish(false);
      }
    });
  });
}

function isTokenValid(provided) {
  if (!UI_TOKEN_DIGEST || typeof provided !== 'string' || !provided) return false;
  const digest = createHash('sha256').update(provided, 'utf8').digest();
  return timingSafeEqual(digest, UI_TOKEN_DIGEST);
}

function hasNonEmptyBodyHeaders(req) {
  const cl = req.headers['content-length'];
  if (typeof cl === 'string' && cl.trim() !== '' && cl.trim() !== '0') return true;
  return Boolean(req.headers['transfer-encoding']);
}

function jsonResp(body, status = 200) {
  return {
    status,
    contentType: 'application/json; charset=utf-8',
    body: Buffer.from(JSON.stringify(body), 'utf8'),
  };
}

function sendResp(res, resp, { headOnly = false, closeConnection = false } = {}) {
  if (res.writableEnded) return;
  if (resp.headers) {
    for (const [k, v] of Object.entries(resp.headers)) {
      res.setHeader(k, v);
    }
  }
  const headers = {
    'Content-Type': resp.contentType,
    'Content-Length': String(resp.body.length),
  };
  if (closeConnection) headers.Connection = 'close';
  res.writeHead(resp.status, headers);
  res.end(headOnly ? undefined : resp.body);
}

function readRawBodyBounded(req, maxBytes) {
  return new Promise((resolveBody, rejectBody) => {
    const cl = req.headers['content-length'];
    if (typeof cl === 'string' && /^\d+$/.test(cl.trim())) {
      if (Number.parseInt(cl.trim(), 10) > maxBytes) {
        const err = new Error('Payload too large');
        err.status = 413;
        req.resume();
        rejectBody(err);
        return;
      }
    }
    const chunks = [];
    let total = 0;
    let done = false;
    req.on('data', (chunk) => {
      if (done) return;
      total += chunk.length;
      if (total > maxBytes) {
        done = true;
        const err = new Error('Payload too large');
        err.status = 413;
        req.resume();
        rejectBody(err);
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => {
      if (done) return;
      done = true;
      resolveBody(Buffer.concat(chunks, total));
    });
    req.on('error', (err) => {
      if (done) return;
      done = true;
      rejectBody(err);
    });
    req.on('close', () => {
      if (done || req.complete) return;
      done = true;
      const err = new Error('Client closed connection');
      err.code = 'ECLIENTABORT';
      rejectBody(err);
    });
  });
}

async function readJsonBody(req, maxBytes) {
  const raw = await readRawBodyBounded(req, maxBytes);
  try {
    const parsed = JSON.parse(raw.toString('utf8'));
    if (!isPlainObject(parsed)) {
      const err = new Error('JSON body must be an object.');
      err.status = 400;
      throw err;
    }
    return parsed;
  } catch (err) {
    if (err?.status) throw err;
    const parseErr = new Error('Invalid JSON body.');
    parseErr.status = 400;
    throw parseErr;
  }
}

function handleGetReview(url) {
  const requested = url.searchParams.get('id');
  if (requested !== null) {
    const trimmed = requested.trim();
    if (!SAFE_ID_RE.test(trimmed)) {
      return jsonResp({ error: 'Invalid review id.' }, 400);
    }
  }
  const rootRes = getReviewsRoot({ create: false });
  if (!rootRes.ok) return jsonResp({ error: rootRes.error }, rootRes.status);
  const reviews = rootRes.exists ? listAllReviewsFromRoot(rootRes.dir) : [];
  const targetId = requested !== null ? requested.trim() : (reviews[0]?.id || null);
  if (!targetId) {
    return jsonResp({
      id: null,
      payload: null,
      reportMarkdown: '',
      manuscriptText: '',
      hasPdf: false,
      hasText: false,
      pages: [],
      reviews,
    });
  }
  if (!rootRes.exists) return jsonResp({ error: 'Review not found.' }, 404);

  const dirRes = inspectChildDir(rootRes.dir, targetId);
  if (!dirRes.ok) return jsonResp({ error: dirRes.error }, dirRes.status);
  if (!dirRes.exists) return jsonResp({ error: 'Review not found.' }, 404);

  const commentsRes = readSafeFile(dirRes.dir, 'review_comments.json', MAX_PAYLOAD_JSON_BYTES);
  if (!commentsRes.ok) {
    return jsonResp({ error: 'Review not found.' }, commentsRes.missing ? 404 : 400);
  }
  let payload;
  try {
    payload = JSON.parse(commentsRes.bytes.toString('utf8'));
  } catch {
    return jsonResp({ error: 'Corrupt review_comments.json.' }, 500);
  }
  if (!isPlainObject(payload)) {
    return jsonResp({ error: 'Corrupt review_comments.json.' }, 500);
  }

  const reportRes = readSafeFile(dirRes.dir, 'review_report.md', MAX_TEXT_BYTES);
  const textRes = readSafeFile(dirRes.dir, 'manuscript.txt', MAX_TEXT_BYTES);
  const pdfPath = join(dirRes.dir, 'manuscript.pdf');
  let hasPdf = false;
  try {
    const st = lstatSync(pdfPath);
    hasPdf = !st.isSymbolicLink() && st.isFile() && realpathSync(pdfPath) === pdfPath;
  } catch {
    hasPdf = false;
  }
  const pages = listPageFiles(dirRes.dir).map((p) => ({
    page: p.page,
    url: `/api/page?id=${encodeURIComponent(targetId)}&page=${p.page}`,
  }));
  return jsonResp({
    id: targetId,
    payload,
    reportMarkdown: reportRes.ok ? reportRes.bytes.toString('utf8') : '',
    manuscriptText: textRes.ok ? textRes.bytes.toString('utf8') : '',
    hasPdf,
    hasText: textRes.ok,
    pages,
    reviews,
  });
}

function handleGetPage(url) {
  const id = (url.searchParams.get('id') || '').trim();
  const pageRaw = (url.searchParams.get('page') || '').trim();
  if (!SAFE_ID_RE.test(id) || !/^\d+$/.test(pageRaw)) {
    return jsonResp({ error: 'Invalid id or page.' }, 400);
  }
  const pageNum = Number.parseInt(pageRaw, 10);
  const rootRes = getReviewsRoot({ create: false });
  if (!rootRes.ok) return jsonResp({ error: rootRes.error }, rootRes.status);
  if (!rootRes.exists) return jsonResp({ error: 'Page not found.' }, 404);

  const dirRes = inspectChildDir(rootRes.dir, id);
  if (!dirRes.ok) return jsonResp({ error: dirRes.error }, dirRes.status);
  if (!dirRes.exists) return jsonResp({ error: 'Page not found.' }, 404);

  const pageEntry = listPageFiles(dirRes.dir).find((p) => p.page === pageNum);
  if (!pageEntry || !pageEntry.mime) {
    return jsonResp({ error: 'Page not found.' }, 404);
  }
  const pagesDirRes = inspectChildDir(dirRes.dir, 'pages');
  if (!pagesDirRes.ok || !pagesDirRes.exists) {
    return jsonResp({ error: 'Page not found.' }, 404);
  }
  const imgRes = readSafeFile(pagesDirRes.dir, pageEntry.filename, MAX_PAGE_IMAGE_BYTES);
  if (!imgRes.ok) return jsonResp({ error: 'Page not found.' }, 404);
  return { status: 200, contentType: pageEntry.mime, body: imgRes.bytes };
}

function handleGetPdf(url) {
  const id = (url.searchParams.get('id') || '').trim();
  if (!SAFE_ID_RE.test(id)) return jsonResp({ error: 'Invalid id.' }, 400);
  const rootRes = getReviewsRoot({ create: false });
  if (!rootRes.ok) return jsonResp({ error: rootRes.error }, rootRes.status);
  if (!rootRes.exists) return jsonResp({ error: 'PDF not found.' }, 404);

  const dirRes = inspectChildDir(rootRes.dir, id);
  if (!dirRes.ok) return jsonResp({ error: dirRes.error }, dirRes.status);
  if (!dirRes.exists) return jsonResp({ error: 'PDF not found.' }, 404);

  const pdfRes = readSafeFile(dirRes.dir, 'manuscript.pdf', MAX_PDF_BYTES);
  if (!pdfRes.ok) {
    return jsonResp({ error: 'PDF not found.' }, pdfRes.missing ? 404 : 400);
  }
  return {
    status: 200,
    contentType: 'application/pdf',
    body: pdfRes.bytes,
    headers: { 'Content-Security-Policy': PDF_CSP },
  };
}

async function handlePostDismiss(data) {
  const id = typeof data.id === 'string' ? data.id.trim() : '';
  const commentId = typeof data.commentId === 'string' ? data.commentId.trim() : '';
  const dismissed = data.dismissed;
  if (!SAFE_ID_RE.test(id) || !commentId || typeof dismissed !== 'boolean') {
    return jsonResp({ error: 'Invalid dismiss payload.' }, 400);
  }
  return withReviewLock(id, () => {
    const rootRes = getReviewsRoot({ create: false });
    if (!rootRes.ok) return jsonResp({ error: rootRes.error }, rootRes.status);
    if (!rootRes.exists) return jsonResp({ error: 'Review not found.' }, 404);
    const dirRes = inspectChildDir(rootRes.dir, id);
    if (!dirRes.ok) return jsonResp({ error: dirRes.error }, dirRes.status);
    if (!dirRes.exists) return jsonResp({ error: 'Review not found.' }, 404);

    const fileRes = readSafeFile(dirRes.dir, 'review_comments.json', MAX_PAYLOAD_JSON_BYTES);
    if (!fileRes.ok) {
      return jsonResp({ error: 'Review not found.' }, fileRes.missing ? 404 : 400);
    }
    let payload;
    try {
      payload = JSON.parse(fileRes.bytes.toString('utf8'));
    } catch {
      return jsonResp({ error: 'Corrupt review_comments.json.' }, 500);
    }
    if (!isPlainObject(payload) || !Array.isArray(payload.comments)) {
      return jsonResp({ error: 'Corrupt review_comments.json.' }, 500);
    }
    const target = payload.comments.find((c) => isPlainObject(c) && c.comment_id === commentId);
    if (!target) return jsonResp({ error: 'Comment not found.' }, 404);

    target.dismissed = dismissed;
    if (isPlainObject(payload.review)) {
      const active = payload.comments.filter((c) => isPlainObject(c) && !c.dismissed).length;
      payload.review.total_comments = payload.comments.length;
      payload.review.active_comments = active;
      payload.review.dismissed_comments = payload.comments.length - active;
    }
    let nextBytes = Buffer.from(JSON.stringify(payload, null, 2), 'utf8');
    if (nextBytes.length > MAX_PAYLOAD_JSON_BYTES) {
      nextBytes = Buffer.from(JSON.stringify(payload), 'utf8');
    }
    if (nextBytes.length > MAX_PAYLOAD_JSON_BYTES) {
      return jsonResp({ error: 'Updated review exceeds size limit.' }, 413);
    }
    atomicWriteFile(dirRes.dir, 'review_comments.json', nextBytes);
    return jsonResp({ ok: true, id, commentId, dismissed });
  });
}

async function handlePostImport(data) {
  if (!isPlainObject(data.payload)) {
    return jsonResp({ error: 'payload must be a JSON object.' }, 400);
  }
  const payloadBytes = Buffer.from(JSON.stringify(data.payload, null, 2), 'utf8');
  if (payloadBytes.length > MAX_PAYLOAD_JSON_BYTES) {
    return jsonResp({ error: 'payload exceeds size limit.' }, 413);
  }
  const idRes = deriveImportId(data, data.payload);
  if (!idRes.ok) return jsonResp({ error: idRes.error }, 400);
  const safeId = idRes.id;

  let pdfBytes = null;
  if (data.pdfBase64 !== undefined && data.pdfBase64 !== null) {
    pdfBytes = decodeBase64Strict(data.pdfBase64, MAX_PDF_BYTES);
    if (!pdfBytes || !pdfBytes.subarray(0, PDF_MAGIC.length).equals(PDF_MAGIC)) {
      return jsonResp({ error: 'Invalid PDF data.' }, 400);
    }
  }
  let reportBytes = null;
  if (data.reportMarkdown !== undefined && data.reportMarkdown !== null) {
    if (typeof data.reportMarkdown !== 'string') {
      return jsonResp({ error: 'reportMarkdown must be a string.' }, 400);
    }
    reportBytes = Buffer.from(data.reportMarkdown, 'utf8');
    if (reportBytes.length > MAX_TEXT_BYTES) {
      return jsonResp({ error: 'reportMarkdown too large.' }, 413);
    }
  }
  let textBytes = null;
  if (data.textContent !== undefined && data.textContent !== null) {
    if (typeof data.textContent !== 'string') {
      return jsonResp({ error: 'textContent must be a string.' }, 400);
    }
    textBytes = Buffer.from(data.textContent, 'utf8');
    if (textBytes.length > MAX_TEXT_BYTES) {
      return jsonResp({ error: 'textContent too large.' }, 413);
    }
  }
  const pagesRes = parseImportedPages(data.pages);
  if (!pagesRes.ok) return jsonResp({ error: pagesRes.error }, 400);

  return withReviewLock(safeId, async () => {
    const rootRes = getReviewsRoot({ create: true });
    if (!rootRes.ok) return jsonResp({ error: rootRes.error }, rootRes.status);

    const validateExistingTarget = () => {
      const existingRes = inspectChildDir(rootRes.dir, safeId, { create: false });
      if (!existingRes.ok) {
        return { ok: false, resp: jsonResp({ error: existingRes.error }, existingRes.status) };
      }
      if (existingRes.exists) {
        const checkPages = inspectChildDir(existingRes.dir, 'pages', { create: false });
        if (!checkPages.ok) {
          return { ok: false, resp: jsonResp({ error: checkPages.error }, checkPages.status) };
        }
        try {
          const st = lstatSync(join(existingRes.dir, 'review_comments.json'));
          if (st.isSymbolicLink()) {
            return { ok: false, resp: jsonResp({ error: 'Invalid storage path.' }, 400) };
          }
          if (st.isDirectory()) {
            throw Object.assign(new Error('Target review_comments.json is a directory.'), {
              code: 'EISDIR',
            });
          }
        } catch (err) {
          if (err?.code !== 'ENOENT') throw err;
        }
      }
      return { ok: true, existingRes };
    };

    const preCheck = validateExistingTarget();
    if (!preCheck.ok) return preCheck.resp;

    const stageDir = mkdtempSync(join(rootRes.dir, '.stage-'));
    let committed = false;
    try {
      chmodSync(stageDir, 0o700);
      atomicWriteFile(stageDir, 'review_comments.json', payloadBytes);
      if (reportBytes !== null) {
        atomicWriteFile(stageDir, 'review_report.md', reportBytes);
      }
      if (textBytes !== null) {
        atomicWriteFile(stageDir, 'manuscript.txt', textBytes);
      }
      if (pdfBytes) {
        atomicWriteFile(stageDir, 'manuscript.pdf', pdfBytes);
      }

      const stagePagesDir = join(stageDir, 'pages');
      if (pagesRes.pages.length > 0) {
        mkdirSync(stagePagesDir, { mode: 0o700 });
        for (const page of pagesRes.pages) {
          atomicWriteFile(stagePagesDir, `page-${page.page}.${page.ext}`, page.bytes);
        }
      } else if (pdfBytes) {
        await rasterizePdfToPages(join(stageDir, 'manuscript.pdf'), stagePagesDir);
      }

      const postCheck = validateExistingTarget();
      if (!postCheck.ok) return postCheck.resp;

      const targetDir = join(rootRes.dir, safeId);
      replaceDir(stageDir, targetDir, { hasExisting: postCheck.existingRes.exists });
      committed = true;

      const finalPages = listPageFiles(targetDir);
      return jsonResp({ ok: true, id: safeId, pageCount: finalPages.length });
    } finally {
      if (!committed) {
        try {
          rmSync(stageDir, { recursive: true, force: true });
        } catch {
          // Ignore cleanup errors.
        }
      }
    }
  });
}

async function handleApiRequest(req, res, url) {
  if (req.method === 'GET' && hasNonEmptyBodyHeaders(req)) {
    req.resume();
    sendResp(res, jsonResp({ error: 'Request body not allowed' }, 413), {
      closeConnection: true,
    });
    return;
  }
  if (req.method === 'GET' && url.pathname === '/api/config') {
    req.resume();
    sendResp(res, jsonResp({ ok: true, hasStaticUi: STATIC_ROUTES.has('/') }));
    return;
  }
  if (req.method === 'GET' && url.pathname === '/api/reviews') {
    req.resume();
    sendResp(res, jsonResp({ reviews: listAllReviews() }));
    return;
  }
  if (req.method === 'GET' && url.pathname === '/api/review') {
    req.resume();
    sendResp(res, handleGetReview(url));
    return;
  }
  if (req.method === 'GET' && url.pathname === '/api/page') {
    req.resume();
    sendResp(res, handleGetPage(url));
    return;
  }
  if (req.method === 'GET' && url.pathname === '/api/pdf') {
    req.resume();
    sendResp(res, handleGetPdf(url));
    return;
  }
  if (req.method === 'POST' && url.pathname === '/api/dismiss') {
    const body = await readJsonBody(req, MAX_DISMISS_BODY_BYTES);
    sendResp(res, await handlePostDismiss(body));
    return;
  }
  if (req.method === 'POST' && url.pathname === '/api/import') {
    const body = await readJsonBody(req, MAX_IMPORT_BODY_BYTES);
    sendResp(res, await handlePostImport(body));
    return;
  }
  req.resume();
  sendResp(res, jsonResp({ error: 'Not found' }, 404));
}

async function forwardSidecarRpc(server, sdkListeners, req, res) {
  const raw = await readRawBodyBounded(req, MAX_SIDECAR_RPC_BODY_BYTES);
  const replay = new PassThrough();
  replay.url = req.url;
  replay.method = req.method;
  replay.headers = { ...req.headers, 'content-length': String(raw.length) };
  delete replay.headers['transfer-encoding'];
  replay.socket = req.socket;
  replay.end(raw);
  for (const listener of sdkListeners) {
    listener.call(server, replay, res);
  }
}

function installSecurityMiddleware() {
  const origListen = Server.prototype.listen;
  let wrappedServer = null;
  Server.prototype.listen = function hookedListen(...args) {
    Server.prototype.listen = origListen;
    wrappedServer = this;
    const sdkListeners = this.listeners('request');
    this.removeAllListeners('request');
    this.on('request', (req, res) => {
      for (const [k, v] of Object.entries(SECURITY_HEADERS)) {
        res.setHeader(k, v);
      }
      let url;
      try {
        url = new URL(req.url || '/', 'http://127.0.0.1');
      } catch {
        req.resume();
        sendResp(res, jsonResp({ error: 'Bad request' }, 400), { closeConnection: true });
        return;
      }

      const isProtected =
        url.pathname === '/api' ||
        url.pathname.startsWith('/api/') ||
        url.pathname === '/_sidecar' ||
        url.pathname.startsWith('/_sidecar/');
      if (isProtected) {
        if (!UI_TOKEN_DIGEST) {
          req.resume();
          sendResp(res, jsonResp({ error: 'Sidecar UI token is not configured' }, 503), {
            closeConnection: hasNonEmptyBodyHeaders(req),
          });
          return;
        }
        const headerToken = req.headers['x-sidecar-token'];
        const queryToken = req.method === 'GET' ? url.searchParams.get('token') : null;
        const provided = typeof headerToken === 'string' ? headerToken : queryToken;
        if (!isTokenValid(provided)) {
          req.resume();
          sendResp(res, jsonResp({ error: 'unauthorized' }, 401), {
            closeConnection: hasNonEmptyBodyHeaders(req),
          });
          return;
        }
      }

      if (url.pathname === '/api' || url.pathname.startsWith('/api/')) {
        handleApiRequest(req, res, url).catch((err) => {
          if (err?.code === 'ECLIENTABORT') return;
          const status = err?.status || 500;
          const msg = status < 500 ? err.message : 'Internal server error';
          sendResp(res, jsonResp({ error: msg }, status), {
            closeConnection: status === 413,
          });
        });
        return;
      }

      const staticResp = STATIC_ROUTES.get(url.pathname);
      if (staticResp) {
        if (req.method !== 'GET' && req.method !== 'HEAD') {
          req.resume();
          sendResp(res, jsonResp({ error: 'Method Not Allowed' }, 405), {
            closeConnection: hasNonEmptyBodyHeaders(req),
          });
          return;
        }
        if (hasNonEmptyBodyHeaders(req)) {
          req.resume();
          sendResp(res, jsonResp({ error: 'Request body not allowed' }, 413), {
            closeConnection: true,
          });
          return;
        }
        req.resume();
        sendResp(res, staticResp, { headOnly: req.method === 'HEAD' });
        return;
      }

      if (url.pathname === '/preload.js') {
        if (req.method !== 'GET') {
          req.resume();
          sendResp(res, jsonResp({ error: 'Method Not Allowed' }, 405), {
            closeConnection: hasNonEmptyBodyHeaders(req),
          });
          return;
        }
        if (hasNonEmptyBodyHeaders(req)) {
          req.resume();
          sendResp(res, jsonResp({ error: 'Request body not allowed' }, 413), {
            closeConnection: true,
          });
          return;
        }
        for (const listener of sdkListeners) listener.call(this, req, res);
        return;
      }

      if (url.pathname === '/_sidecar' || url.pathname.startsWith('/_sidecar/')) {
        forwardSidecarRpc(this, sdkListeners, req, res).catch((err) => {
          if (err?.code === 'ECLIENTABORT') return;
          const status = err?.status || 500;
          sendResp(res, jsonResp({ error: status === 413 ? 'Payload too large' : 'Internal server error' }, status), {
            closeConnection: true,
          });
        });
        return;
      }

      req.resume();
      sendResp(res, jsonResp({ error: 'Not found' }, 404), {
        closeConnection: hasNonEmptyBodyHeaders(req),
      });
    });
    return origListen.apply(this, args);
  };
  return {
    restore() {
      if (Server.prototype.listen !== origListen) {
        Server.prototype.listen = origListen;
      }
    },
    getWrappedServer() {
      return wrappedServer;
    },
  };
}

const app = new SidecarApp();
app.page('/', () => new Response('Not found', { status: 404 }));

const hook = installSecurityMiddleware();
let server;
try {
  server = await app.run();
} finally {
  hook.restore();
}
if (!server || hook.getWrappedServer() !== server) {
  if (server && typeof server.close === 'function') {
    await new Promise((done) => server.close(() => done()));
  } else {
    await app.close();
  }
  console.error('[deep-review-sidecar] Security middleware hook failed; refusing to serve.');
  process.exit(1);
}
