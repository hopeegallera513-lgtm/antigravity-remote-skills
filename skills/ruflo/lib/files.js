'use strict';

const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');
const { estimateTokens } = require('./client');

const SKIP_DIRS = new Set(['node_modules', '.git', 'dist', 'build', '.next', 'coverage', '__pycache__', '.venv', 'venv', 'target']);
const BINARY_EXTS = new Set(['.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.pdf', '.zip', '.tar', '.gz', '.woff', '.woff2', '.mp4', '.mp3', '.wasm', '.so', '.exe', '.pyc', '.db', '.sqlite']);
const SENSITIVE_RE = /^(\.env(\..+)?|id_rsa(\.pub)?|id_ed25519(\.pub)?|credentials\.json|token\.json|secrets?\.(json|ya?ml|toml)|\.npmrc|\.netrc)$/i;

function compactText(text, ext) {
  let out = text;
  if (['.js', '.ts', '.jsx', '.tsx', '.mjs', '.cjs', '.java', '.c', '.cpp', '.go', '.rs', '.css'].includes(ext)) {
    out = out.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  } else if (['.py', '.sh', '.bash', '.yml', '.yaml', '.toml'].includes(ext)) {
    out = out.replace(/^\s*#(?!\!.*).*$/gm, '');
  }
  return out.split('\n').map(l => l.replace(/\s+$/, '')).join('\n').replace(/\n{2,}/g, '\n').trim();
}

function extractSignatures(text, ext) {
  if (ext === '.json') {
    try {
      const obj = JSON.parse(text);
      return Array.isArray(obj)
        ? `JSON Array (${obj.length} items)`
        : `JSON keys: ${Object.keys(obj).join(', ')}`;
    } catch (_) {}
  }
  const rx = /^\s*(?:export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let|interface|type|enum)|(?:async\s+)?function\s+|class\s+|module\.exports\b|import\s+|(?:async\s+)?def\s+|func\s+|pub\s+(?:async\s+)?(?:fn|struct|enum|trait))/;
  const lines = text.split('\n').map((l, i) => (rx.test(l) ? `L${i + 1}: ${l.trim().replace(/\s*\{\s*$/, '')}` : null)).filter(Boolean);
  return lines.length > 0 ? lines.join('\n') : compactText(text, ext).slice(0, 1200);
}

function expandFiles(rawList) {
  const out = [];
  const walk = (abs, rel) => {
    if (!fs.existsSync(abs)) return;
    const st = fs.statSync(abs);
    if (st.isDirectory()) {
      for (const e of fs.readdirSync(abs, { withFileTypes: true })) {
        if (!SKIP_DIRS.has(e.name) && !e.name.startsWith('.git')) {
          walk(path.join(abs, e.name), path.join(rel, e.name));
        }
      }
      return;
    }
    const ext = path.extname(abs).toLowerCase();
    const base = path.basename(abs);
    if (BINARY_EXTS.has(ext) || SENSITIVE_RE.test(base) || /\.(pem|key|p12|pfx)$/i.test(ext) || st.size > 2 * 1024 * 1024) return;
    out.push({ fullPath: abs, displayPath: rel, ext, size: st.size });
  };
  for (const item of rawList || []) {
    const t = String(item || '').trim();
    if (t) walk(path.resolve(t), t);
  }
  return out;
}

function readFiles(fileList, { compress = 'auto', maxBudgetTokens = 16000 } = {}) {
  if (!fileList || fileList.length === 0) {
    return { content: '', files: [], rawTokens: 0, compressedTokens: 0 };
  }
  const resolved = expandFiles(fileList);
  const rawList = resolved.map(f => {
    const raw = fs.readFileSync(f.fullPath, 'utf8');
    return { ...f, raw, rawTokens: estimateTokens(raw) };
  });
  const rawTokens = rawList.reduce((s, f) => s + f.rawTokens, 0);
  const mode = compress === 'auto' ? (rawTokens > maxBudgetTokens ? 'compact' : 'none') : compress;

  let compressedTokens = 0;
  const files = rawList.map(f => {
    const body = mode === 'signatures' ? extractSignatures(f.raw, f.ext) : (mode === 'compact' ? compactText(f.raw, f.ext) : f.raw);
    const estTokens = estimateTokens(body);
    compressedTokens += estTokens;
    const chunk = `--- FILE: ${f.displayPath} ---\n${body}\n--- END FILE ---`;
    return { ...f, body, estTokens, chunk };
  });

  return {
    content: files.map(f => f.chunk).join('\n\n'),
    files,
    rawTokens,
    compressedTokens,
  };
}

function sanitizeRelativeTarget(relPath) {
  const cleaned = String(relPath || '').trim().replace(/^['"]|['"]$/g, '').replace(/\\/g, '/').replace(/^\/+/, '');
  if (!cleaned || /[\s,;|`$&<>]/.test(cleaned) || /^(none|null|n\/a)$/i.test(cleaned)) return null;
  const norm = path.posix.normalize(cleaned);
  if (!norm || norm === '.' || norm.startsWith('..') || norm.includes('/../') || !/\.[A-Za-z0-9]+$/.test(norm)) return null;
  return norm;
}

function extractAndWriteFiles(markdownText, targetPath) {
  if (!targetPath) return [];
  const target = path.resolve(targetPath);
  const isDir = targetPath.endsWith('/') || targetPath.endsWith(path.sep) || (fs.existsSync(target) && fs.statSync(target).isDirectory());
  const re = /```([a-zA-Z0-9_+.-]*)(?::([^\s\n]+))?(?:[ \t]+([^\n]*))?\n([\s\S]*?)```/g;
  const blocks = [];
  let m;
  while ((m = re.exec(markdownText)) !== null) {
    const lang = (m[1] || '').toLowerCase();
    const colonPath = m[2] ? sanitizeRelativeTarget(m[2]) : null;
    const metaPath = !colonPath && m[3] ? (m[3].match(/(?:file|path)=([^\s]+)/i)?.[1] || null) : null;
    blocks.push({ lang, filename: colonPath || (metaPath ? sanitizeRelativeTarget(metaPath) : null), code: m[4] || '' });
  }

  if (blocks.length === 0) {
    if (isDir) return [];
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, markdownText, 'utf8');
    return [target];
  }
  if (blocks.length === 1 && !isDir) {
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, blocks[0].code, 'utf8');
    return [target];
  }

  const baseDir = isDir ? target : path.dirname(target);
  const written = [];
  for (let i = 0; i < blocks.length; i++) {
    const b = blocks[i];
    let outPath = null;
    if (b.filename) {
      const cand = path.resolve(baseDir, b.filename);
      if (cand === baseDir || cand.startsWith(baseDir + path.sep)) outPath = cand;
    } else if (!isDir && i === 0) {
      outPath = target;
    }
    if (!outPath) continue;
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, b.code, 'utf8');
    if (!written.includes(outPath)) written.push(outPath);
  }
  return written;
}

function runVerifyCmd(cmdStr, timeoutMs = 15000) {
  return new Promise(resolve => {
    const child = spawn('sh', ['-c', cmdStr], { stdio: ['ignore', 'pipe', 'pipe'] });
    let out = '';
    let settled = false;
    const timer = setTimeout(() => {
      if (settled) return;
      settled = true;
      try { child.kill('SIGKILL'); } catch (_) {}
      resolve({ ok: false, error: `Timed out after ${timeoutMs}ms` });
    }, timeoutMs);
    child.stdout.on('data', d => { out += d.toString(); });
    child.stderr.on('data', d => { out += d.toString(); });
    child.on('close', code => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve(code === 0 ? { ok: true, stdout: out } : { ok: false, error: out.trim().slice(0, 1500) || `Exit ${code}` });
    });
  });
}

async function verifyFiles(filePaths) {
  for (const fp of filePaths || []) {
    if (!fp || !fs.existsSync(fp)) continue;
    const ext = path.extname(fp).toLowerCase();
    if (ext === '.js' || ext === '.mjs' || ext === '.cjs') {
      const r = await runVerifyCmd(`node --check ${JSON.stringify(fp)}`, 8000);
      if (!r.ok) return r;
    } else if (ext === '.py') {
      const r = await runVerifyCmd(`python3 -m py_compile ${JSON.stringify(fp)}`, 8000);
      if (!r.ok) return r;
    } else if (ext === '.sh' || ext === '.bash') {
      const r = await runVerifyCmd(`sh -n ${JSON.stringify(fp)}`, 8000);
      if (!r.ok) return r;
    } else if (ext === '.json') {
      try { JSON.parse(fs.readFileSync(fp, 'utf8')); } catch (e) { return { ok: false, error: `${fp}: ${e.message}` }; }
    }
  }
  return { ok: true };
}

module.exports = {
  compactText,
  extractSignatures,
  expandFiles,
  readFiles,
  sanitizeRelativeTarget,
  extractAndWriteFiles,
  runVerifyCmd,
  verifyFiles,
};
