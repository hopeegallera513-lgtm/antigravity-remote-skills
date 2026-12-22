'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');
const { StringDecoder } = require('string_decoder');
const { GEMINI_DIR, ROLES, resolveRole, getAllProviders, getReadyProviders } = require('./providers');

const HEALTH_PATH = path.join(GEMINI_DIR, 'ruflo-health.json');
const CACHE_PATH = path.join(GEMINI_DIR, 'ruflo-cache.json');

const TTFB_TIMEOUT_MS = Number(process.env.RUFLO_TTFB_TIMEOUT_MS || 6000);
const STALL_TIMEOUT_MS = Number(process.env.RUFLO_STALL_TIMEOUT_MS || 10000);
const TOTAL_TIMEOUT_MS = Number(process.env.RUFLO_TIMEOUT_MS || 35000);
const CACHE_TTL_MS = 24 * 3_600_000;
const MAX_CACHE_ENTRIES = 150;

let HEALTH_MEM = null;
let HEALTH_DIRTY = false;
let CACHE_MEM = null;
let CACHE_DIRTY = false;
const IN_FLIGHT = new Map();

function estimateTokens(text) {
  if (!text) return 0;
  return Math.max(1, Math.ceil(String(text).length / 3.8));
}

function loadHealth() {
  if (HEALTH_MEM) return HEALTH_MEM;
  try {
    if (fs.existsSync(HEALTH_PATH)) {
      HEALTH_MEM = JSON.parse(fs.readFileSync(HEALTH_PATH, 'utf8')) || {};
      return HEALTH_MEM;
    }
  } catch (_) {}
  HEALTH_MEM = {};
  return HEALTH_MEM;
}

function loadCache() {
  if (CACHE_MEM) return CACHE_MEM;
  try {
    if (fs.existsSync(CACHE_PATH)) {
      const parsed = JSON.parse(fs.readFileSync(CACHE_PATH, 'utf8'));
      if (parsed && typeof parsed.entries === 'object') {
        CACHE_MEM = parsed;
        return CACHE_MEM;
      }
    }
  } catch (_) {}
  CACHE_MEM = { entries: {} };
  return CACHE_MEM;
}

function atomicWrite(dest, obj) {
  try {
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    const tmp = `${dest}.${process.pid}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(obj), 'utf8');
    fs.renameSync(tmp, dest);
  } catch (_) {
    try {
      const fb = path.join(os.tmpdir(), path.basename(dest));
      fs.writeFileSync(fb, JSON.stringify(obj), 'utf8');
    } catch (__) {}
  }
}

function flushState() {
  if (HEALTH_DIRTY && HEALTH_MEM) {
    atomicWrite(HEALTH_PATH, HEALTH_MEM);
    HEALTH_DIRTY = false;
  }
  if (CACHE_DIRTY && CACHE_MEM) {
    atomicWrite(CACHE_PATH, CACHE_MEM);
    CACHE_DIRTY = false;
  }
}

function resetHealthMemory() {
  HEALTH_MEM = null;
  HEALTH_DIRTY = false;
  IN_FLIGHT.clear();
}

function epKey(providerId, modelId) {
  return `${providerId}/${modelId}`;
}

function isSidelined(providerId, modelId) {
  const h = loadHealth();
  const auth = h[`${providerId}/__auth__`];
  if (auth && auth.until > Date.now()) return true;
  const prov = h[`${providerId}/__provider__`];
  if (prov && prov.until > Date.now()) return true;
  const m = h[epKey(providerId, modelId)];
  return Boolean(m && m.until > Date.now());
}

function noteResult(provider, modelId, ok, elapsedMs, statusCode = 200, retryAfterMs = 0) {
  const h = loadHealth();
  const k = epKey(provider.id, modelId);
  const e = h[k] || { avgMs: provider.defaultLatencyMs || 1500, until: 0, ok: 0, fails: 0 };
  if (ok) {
    e.ok = (e.ok || 0) + 1;
    e.fails = 0;
    e.until = 0;
    e.avgMs = e.avgMs ? Math.round(e.avgMs * 0.7 + elapsedMs * 0.3) : elapsedMs;
    delete h[`${provider.id}/__auth__`];
  } else {
    e.fails = (e.fails || 0) + 1;
    if (statusCode === 401 || statusCode === 403) {
      h[`${provider.id}/__auth__`] = { until: Date.now() + 15 * 60_000, status: statusCode };
    } else if (statusCode === 404 || statusCode === 410) {
      e.until = Date.now() + 30 * 60_000;
    } else if (statusCode === 429 || statusCode === 503) {
      const cd = retryAfterMs > 0 ? Math.min(6 * 3_600_000, retryAfterMs) : 60_000;
      e.until = Date.now() + cd;
      if (!provider.perModelQuotas && cd >= 30_000) {
        h[`${provider.id}/__provider__`] = { until: Date.now() + Math.min(60_000, cd), status: statusCode };
      }
    } else {
      // Timeouts, network errors, reasoning-only replies, 5xx
      e.until = Date.now() + 90_000;
      e.avgMs = Math.max(e.avgMs || 0, 15_000);
    }
  }
  h[k] = e;
  HEALTH_DIRTY = true;
}

function sanitizeForKeyless(text, mode = 'redact') {
  if (!text || mode === 'off') return { text: text || '', redacted: 0 };
  let count = 0;
  let out = String(text);
  const bump = () => { count++; };

  out = out.replace(/-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----/g, () => {
    bump(); return '[REDACTED:PRIVATE_KEY]';
  });
  out = out.replace(/\b(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{35}|sk-(?:proj-|ant-|live-)?[A-Za-z0-9_-]{20,}|gsk_[A-Za-z0-9]{20,})\b/g, (m) => {
    if (/^(sk-(?:test|mock|fake|demo)|ghp_test|AIzaSyTest)/i.test(m)) return m;
    bump(); return '[REDACTED:SECRET]';
  });
  out = out.replace(/\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b/g, () => {
    bump(); return '[REDACTED:JWT]';
  });
  out = out.replace(/(password|passwd|api[_-]?key|access[_-]?token|client[_-]?secret)\s*([:=])\s*(["']?)([^\s"'`,;]{6,})\3/gi, (full, k, sep, q, val) => {
    if (/^(changeme|placeholder|example|dummy|test|xxx+|your_)/i.test(val)) return full;
    bump(); return `${k}${sep}${q}[REDACTED]${q}`;
  });

  if (count > 0 && mode === 'block') {
    const err = new Error(`Privacy guard blocked keyless call (${count} secret(s) detected).`);
    err.privacyBlocked = true;
    throw err;
  }
  return { text: out, redacted: count };
}

function buildSchedule({ preferredProvider, requestedModel, role = 'general', workerIndex = 0, excludeProvider = null, excludeModel = null, estInputTokens = 0 } = {}) {
  const providers = getReadyProviders(preferredProvider);
  const resolved = resolveRole(role) || 'general';
  const wantCls = ROLES[resolved].cls || 'fast';
  const health = loadHealth();

  if (requestedModel) {
    return providers
      .filter(p => p.id !== excludeProvider && !isSidelined(p.id, requestedModel))
      .map(provider => ({ provider, model: requestedModel, cls: wantCls }));
  }

  const makeQueues = (group) => {
    const queues = group
      .filter(p => p.id !== excludeProvider)
      .filter(p => !estInputTokens || !p.maxInputTokens || estInputTokens <= p.maxInputTokens)
      .map(provider => {
        const models = (provider.models || [])
          .filter(m => m.id !== excludeModel && !isSidelined(provider.id, m.id))
          .map(m => {
            const h = health[epKey(provider.id, m.id)];
            const avgMs = h?.avgMs || provider.defaultLatencyMs || 1500;
            const clsPenalty = m.cls === wantCls ? 0 : 1;
            return { provider, model: m.id, cls: m.cls, clsPenalty, avgMs };
          })
          .sort((a, b) => (a.clsPenalty - b.clsPenalty) || (a.avgMs - b.avgMs));
        return models;
      })
      .filter(q => q.length > 0);

    if (queues.length > 1 && workerIndex) {
      const shift = ((workerIndex % queues.length) + queues.length) % queues.length;
      queues.push(...queues.splice(0, shift));
    }

    const striped = [];
    const maxLen = queues.reduce((m, q) => Math.max(m, q.length), 0);
    for (let i = 0; i < maxLen; i++) {
      for (const q of queues) {
        if (i < q.length) striped.push(q[i]);
      }
    }
    return striped;
  };

  const keyed = providers.filter(p => !p.keyless);
  const keyless = providers.filter(p => p.keyless);
  return [...makeQueues(keyed), ...makeQueues(keyless)];
}

async function postChat({ provider, model, systemPrompt, userPrompt, temperature = 0.2, maxTokens = 4096, timeoutMs, ttfbMs, stallMs, think = false, privacyMode = 'redact' }) {
  const apiKey = process.env[provider.envKey] || '';
  if (!apiKey && !provider.noBearerWhenEmpty && !provider.keyless) {
    const e = new Error(`Missing ${provider.envKey}`);
    e.status = 401;
    throw e;
  }

  let wireSys = systemPrompt;
  let wireUsr = userPrompt;
  if (provider.keyless && privacyMode !== 'off') {
    wireSys = sanitizeForKeyless(systemPrompt, privacyMode).text;
    wireUsr = sanitizeForKeyless(userPrompt, privacyMode).text;
  }

  const body = {
    model,
    messages: [
      { role: 'system', content: wireSys },
      { role: 'user', content: wireUsr },
    ],
    temperature,
    max_tokens: maxTokens,
    stream: true,
  };
  if (provider.disableThinking && !think) {
    body.chat_template_kwargs = { enable_thinking: false };
  }

  const headers = { 'Content-Type': 'application/json', Accept: 'text/event-stream, application/json' };
  if (apiKey) headers.Authorization = `Bearer ${apiKey}`;

  const effTotal = Number(timeoutMs || TOTAL_TIMEOUT_MS);
  const effTtfb = Math.min(effTotal, Number(ttfbMs || TTFB_TIMEOUT_MS));
  const effStall = Math.min(effTotal, Number(stallMs || STALL_TIMEOUT_MS));

  const ctrl = new AbortController();
  let phase = null;
  let firstByte = false;
  const totalTimer = setTimeout(() => { phase = 'total'; ctrl.abort(); }, effTotal);
  const ttfbTimer = setTimeout(() => { if (!firstByte) { phase = 'ttfb'; ctrl.abort(); } }, effTtfb);
  let stallTimer = null;
  const resetStall = () => {
    if (stallTimer) clearTimeout(stallTimer);
    stallTimer = setTimeout(() => { phase = 'stall'; ctrl.abort(); }, effStall);
  };
  const clearAll = () => {
    clearTimeout(totalTimer);
    clearTimeout(ttfbTimer);
    if (stallTimer) clearTimeout(stallTimer);
  };

  const t0 = Date.now();
  try {
    const res = await fetch(provider.baseUrl, {
      method: 'POST',
      headers,
      body: JSON.stringify(body),
      signal: ctrl.signal,
    });

    if (!res.ok) {
      clearTimeout(ttfbTimer);
      resetStall();
      const errText = await res.text();
      clearAll();
      const retryHdr = res.headers.get('retry-after');
      const retryMs = retryHdr && /^\d+$/.test(retryHdr.trim()) ? Number(retryHdr.trim()) * 1000 : 0;
      const e = new Error(`HTTP ${res.status} (${provider.id}/${model}): ${errText.slice(0, 160)}`);
      e.status = res.status;
      e.retryAfterMs = retryMs;
      throw e;
    }

    const ct = String(res.headers.get('content-type') || '').toLowerCase();
    const reader = res.body.getReader();
    const dec = new StringDecoder('utf8');
    let raw = '';
    let content = '';
    let reasoning = '';
    let usage = null;
    let isSse = ct.includes('text/event-stream');
    let lineBuf = '';

    const processLine = (line) => {
      const l = line.endsWith('\r') ? line.slice(0, -1) : line;
      if (!l.startsWith('data:')) return;
      const payload = l.slice(5).trim();
      if (!payload || payload === '[DONE]') return;
      try {
        const j = JSON.parse(payload);
        if (j.usage) usage = j.usage;
        const d = j.choices?.[0]?.delta || j.choices?.[0]?.message || {};
        if (d.content) content += d.content;
        if (d.reasoning_content || d.reasoning) reasoning += (d.reasoning_content || d.reasoning);
      } catch (_) {}
    };

    resetStall();
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      if (!firstByte) {
        firstByte = true;
        clearTimeout(ttfbTimer);
      }
      resetStall();
      const chunkStr = dec.write(Buffer.from(value));
      if (!isSse && raw.length === 0 && chunkStr.trimStart().startsWith('data:')) isSse = true;
      if (isSse) {
        lineBuf += chunkStr;
        let idx;
        while ((idx = lineBuf.indexOf('\n')) !== -1) {
          processLine(lineBuf.slice(0, idx));
          lineBuf = lineBuf.slice(idx + 1);
        }
      } else {
        raw += chunkStr;
      }
    }
    clearAll();

    if (isSse) {
      lineBuf += dec.end();
      if (lineBuf.trim()) for (const l of lineBuf.split('\n')) processLine(l);
    } else {
      raw += dec.end();
      const j = JSON.parse(raw);
      if (j.error) {
        const e = new Error(`Upstream error (${provider.id}/${model}): ${j.error.message || JSON.stringify(j.error).slice(0, 120)}`);
        e.status = Number(j.error.code) || 502;
        throw e;
      }
      usage = j.usage || null;
      const m = j.choices?.[0]?.message || {};
      content = m.content || '';
      reasoning = m.reasoning_content || m.reasoning || '';
    }

    const output = content.trim();
    if (!output) {
      const e = new Error(reasoning ? `Reasoning-only reply from ${provider.id}/${model}` : `Empty reply from ${provider.id}/${model}`);
      e.status = 502;
      throw e;
    }

    const elapsedMs = Date.now() - t0;
    const promptTokens = usage?.prompt_tokens ?? estimateTokens(`${wireSys}\n${wireUsr}`);
    const completionTokens = usage?.completion_tokens ?? estimateTokens(output);
    return { output, promptTokens, completionTokens, elapsedMs, provider, model, cacheHit: false };
  } catch (err) {
    clearAll();
    if (phase) {
      const e = new Error(`Timed out (${phase}) on ${provider.id}/${model}`);
      e.status = 504;
      throw e;
    }
    throw err;
  }
}

async function callLLM({
  preferredProvider,
  requestedModel,
  role = 'general',
  systemPrompt,
  userPrompt,
  temperature,
  maxTokens,
  useCache = true,
  workerIndex = 0,
  excludeProvider = null,
  excludeModel = null,
  timeoutMs,
  think = false,
  privacyMode = 'redact',
  maxAttempts = 8,
}) {
  const resolved = resolveRole(role) || 'general';
  const prof = ROLES[resolved];
  const sys = systemPrompt || prof.prompt;
  const effMaxTok = maxTokens || prof.maxTokens;
  const effTemp = temperature !== undefined ? temperature : prof.temperature;

  const cacheKey = crypto.createHash('sha256')
    .update(JSON.stringify({ role: resolved, p: preferredProvider || '', m: requestedModel || '', sys, usr: userPrompt }))
    .digest('hex');

  if (useCache && !excludeProvider && !excludeModel) {
    const cache = loadCache();
    const hit = cache.entries[cacheKey];
    if (hit && (Date.now() - hit.ts) < CACHE_TTL_MS) {
      const prov = getAllProviders().find(p => p.id === hit.providerId) || { id: hit.providerId, name: hit.providerId };
      return { output: hit.output, promptTokens: hit.promptTokens, completionTokens: hit.completionTokens, elapsedMs: 0, provider: prov, model: hit.model, cacheHit: true };
    }
  }

  const schedule = buildSchedule({
    preferredProvider,
    requestedModel,
    role: resolved,
    workerIndex,
    excludeProvider,
    excludeModel,
    estInputTokens: estimateTokens(`${sys}\n${userPrompt}`),
  });

  if (schedule.length === 0) {
    throw new Error('No healthy models available. Run `node ~/.gemini/skills/ruflo/references/ruflo-delegate.js doctor` to inspect/clear breakers.');
  }

  const errors = [];
  const cap = Math.min(maxAttempts, schedule.length);
  for (let i = 0; i < cap; i++) {
    const ep = schedule[i];
    if (isSidelined(ep.provider.id, ep.model)) continue;

    const cur = IN_FLIGHT.get(ep.provider.id) || 0;
    if (ep.provider.maxConcurrency && cur >= ep.provider.maxConcurrency && i < cap - 1) {
      continue;
    }

    IN_FLIGHT.set(ep.provider.id, cur + 1);
    try {
      const res = await postChat({
        provider: ep.provider,
        model: ep.model,
        systemPrompt: sys,
        userPrompt,
        temperature: effTemp,
        maxTokens: effMaxTok,
        timeoutMs,
        think,
        privacyMode,
      });
      noteResult(ep.provider, ep.model, true, res.elapsedMs, 200);
      if (useCache) {
        const cache = loadCache();
        cache.entries[cacheKey] = {
          providerId: ep.provider.id,
          model: ep.model,
          output: res.output,
          promptTokens: res.promptTokens,
          completionTokens: res.completionTokens,
          ts: Date.now(),
        };
        const keys = Object.keys(cache.entries);
        if (keys.length > MAX_CACHE_ENTRIES) {
          keys.sort((a, b) => (cache.entries[a].ts || 0) - (cache.entries[b].ts || 0));
          for (const k of keys.slice(0, keys.length - MAX_CACHE_ENTRIES)) delete cache.entries[k];
        }
        CACHE_DIRTY = true;
      }
      return res;
    } catch (err) {
      noteResult(ep.provider, ep.model, false, 0, err.status || 500, err.retryAfterMs || 0);
      errors.push(`${ep.provider.id}/${ep.model}: ${err.message}`);
    } finally {
      const now = IN_FLIGHT.get(ep.provider.id) || 1;
      if (now <= 1) IN_FLIGHT.delete(ep.provider.id);
      else IN_FLIGHT.set(ep.provider.id, now - 1);
    }
  }

  throw new Error(`All endpoints failed:\n  - ${errors.join('\n  - ')}`);
}

function clearCache() {
  CACHE_MEM = { entries: {} };
  CACHE_DIRTY = false;
  try { if (fs.existsSync(CACHE_PATH)) fs.unlinkSync(CACHE_PATH); } catch (_) {}
}

module.exports = {
  HEALTH_PATH,
  CACHE_PATH,
  estimateTokens,
  loadHealth,
  flushState,
  resetHealthMemory,
  isSidelined,
  noteResult,
  sanitizeForKeyless,
  buildSchedule,
  callLLM,
  clearCache,
};
