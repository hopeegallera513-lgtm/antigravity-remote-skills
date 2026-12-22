'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');

const RUFLO_VERSION = '1.0.0';
const GEMINI_DIR = path.join(os.homedir(), '.gemini');
const ENV_FILE_PATH = path.join(GEMINI_DIR, 'ruflo.env');

function loadRufloEnvFile(envPath = ENV_FILE_PATH) {
  try {
    if (!envPath || !fs.existsSync(envPath)) return false;
    const raw = fs.readFileSync(envPath, 'utf8');
    for (const line of raw.split(/\r?\n/)) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith('#')) continue;
      const cleaned = trimmed.startsWith('export ') ? trimmed.slice(7).trim() : trimmed;
      const eq = cleaned.indexOf('=');
      if (eq <= 0) continue;
      const key = cleaned.slice(0, eq).trim();
      if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(key)) continue;
      let val = cleaned.slice(eq + 1).trim();
      if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
        val = val.slice(1, -1);
      }
      if (!process.env[key]) process.env[key] = val;
    }
    return true;
  } catch (_) {
    return false;
  }
}

loadRufloEnvFile();

// Keyed-first providers ordered by live-verified speed & reliability, followed by keyless fallbacks.
const PROVIDERS = [
  {
    id: 'nvidia',
    name: 'NVIDIA NIM',
    envKey: 'NVIDIA_API_KEY',
    baseUrl: 'https://integrate.api.nvidia.com/v1/chat/completions',
    models: [
      { id: 'nvidia/nemotron-3.5-lightning-30b-a3b', cls: 'fast' },
      { id: 'qwen/qwen4-35b-a3b', cls: 'coding' },
      { id: 'nvidia/nemotron-3.5-super-vl-120b-a12b', cls: 'reasoning' },
    ],
    disableThinking: true,
    maxInputTokens: 60000,
    maxConcurrency: 6,
    defaultLatencyMs: 600,
    keyless: false,
  },
  {
    id: 'gemini',
    name: 'Google Gemini',
    envKey: 'GEMINI_API_KEY',
    baseUrl: 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
    models: [
      { id: 'gemini-3.1-flash-lite', cls: 'fast' },
      { id: 'gemini-3.5-flash-lite', cls: 'fast' },
      { id: 'gemini-3-flash-preview', cls: 'coding' },
    ],
    perModelQuotas: true,
    maxInputTokens: 250000,
    maxConcurrency: 6,
    defaultLatencyMs: 700,
    keyless: false,
  },
  {
    id: 'groq',
    name: 'Groq',
    envKey: 'GROQ_API_KEY',
    baseUrl: 'https://api.groq.com/openai/v1/chat/completions',
    models: [
      { id: 'llama-3.1-8b-instant', cls: 'fast' },
      { id: 'llama-3.3-70b-versatile', cls: 'reasoning' },
    ],
    maxInputTokens: 12000,
    maxConcurrency: 4,
    defaultLatencyMs: 900,
    keyless: false,
  },
  {
    id: 'openrouter',
    name: 'OpenRouter (:free)',
    envKey: 'OPENROUTER_API_KEY',
    baseUrl: 'https://openrouter.ai/api/v1/chat/completions',
    models: [
      { id: 'google/gemma-4-31b-it:free', cls: 'fast' },
      { id: 'nvidia/nemotron-3.5-lightning:free', cls: 'reasoning' },
    ],
    maxInputTokens: 60000,
    maxConcurrency: 3,
    defaultLatencyMs: 2500,
    keyless: false,
  },
  {
    id: 'cerebras',
    name: 'Cerebras',
    envKey: 'CEREBRAS_API_KEY',
    baseUrl: 'https://api.cerebras.ai/v1/chat/completions',
    models: [
      { id: 'llama3.1-8b', cls: 'fast' },
      { id: 'llama-3.3-70b', cls: 'reasoning' },
    ],
    maxInputTokens: 60000,
    maxConcurrency: 4,
    defaultLatencyMs: 800,
    keyless: false,
  },
  // Keyless fallback pool (used only when keyed providers are unavailable or exhausted)
  {
    id: 'kilo',
    name: 'Kilo Gateway (Keyless Fallback)',
    envKey: 'KILO_API_KEY',
    baseUrl: 'https://api.kilo.ai/api/gateway/chat/completions',
    models: [
      { id: 'upstage/solar-mini-4-5-free', cls: 'fast' },
      { id: 'nvidia/nemotron-3.5-super-vl:free', cls: 'reasoning' },
      { id: 'recursive/flint-v1.1:free', cls: 'fast' },
    ],
    maxInputTokens: 60000,
    maxConcurrency: 2,
    defaultLatencyMs: 2000,
    keyless: true,
    noBearerWhenEmpty: true,
  },
  {
    id: 'ovhcloud',
    name: 'OVHcloud (Keyless Fallback)',
    envKey: 'OVH_AI_ENDPOINTS_ACCESS_TOKEN',
    baseUrl: 'https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions',
    models: [
      { id: 'Mistral-Small-3.2-24B-Instruct-2506', cls: 'fast' },
      { id: 'gemma-4-26b-a4b', cls: 'fast' },
    ],
    maxInputTokens: 28000,
    maxConcurrency: 1,
    defaultLatencyMs: 2000,
    keyless: true,
    noBearerWhenEmpty: true,
  },
];

const ROLES = {
  general: {
    cls: 'fast',
    maxTokens: 2048,
    temperature: 0.2,
    prompt: 'You are a concise, high-precision engineering assistant. Return only actionable output, code, or structured findings without filler.',
  },
  coder: {
    cls: 'coding',
    maxTokens: 6144,
    temperature: 0.15,
    prompt: 'You are a senior software engineer. Write clean, production-ready code with proper error handling. When writing files, emit tagged code blocks (```lang:rel/path) with zero unnecessary prose.',
  },
  architect: {
    cls: 'reasoning',
    maxTokens: 4096,
    temperature: 0.15,
    prompt: 'You are a system architect. Design clean modular architecture, explicit interfaces, and edge-case handling. Be concise and concrete.',
  },
  reviewer: {
    cls: 'reasoning',
    maxTokens: 4096,
    temperature: 0.1,
    prompt: 'You are a security and code reviewer. Audit for bugs, edge cases, security issues, and regressions. Output prioritized findings with exact fixes.',
  },
  tester: {
    cls: 'coding',
    maxTokens: 4096,
    temperature: 0.15,
    prompt: 'You are a QA/test engineer. Write focused, runnable unit/integration tests matching the project module format and covering edge cases.',
  },
  researcher: {
    cls: 'fast',
    maxTokens: 4096,
    temperature: 0.2,
    prompt: 'You are a technical researcher. Analyze the provided files/context and return a dense, structured brief with exact file and symbol references.',
  },
  planner: {
    cls: 'coding',
    maxTokens: 2048,
    temperature: 0.1,
    prompt: 'Decompose the goal into parallelizable tasks. Output ONLY a raw JSON array with zero prose: [{"id":"n1","role":"coder|architect|researcher|tester|reviewer|writer","task":"...","deps":[],"targetFile":"rel/path.ext"}]. Keep tasks independent where possible, never assign the same targetFile to two nodes without a deps edge, and keep deps acyclic.',
  },
  writer: {
    cls: 'fast',
    maxTokens: 4096,
    temperature: 0.2,
    prompt: 'Synthesize the provided worker outputs into one clean, direct final deliverable. Keep code blocks intact; no meta commentary.',
  },
};

const ROLE_ALIASES = {
  reply: 'general',
  reducer: 'writer',
  rewriter: 'writer',
  designer: 'coder',
  clarifier: 'researcher',
};

function resolveRole(name = 'general') {
  const key = String(name || 'general').toLowerCase().trim();
  const mapped = ROLE_ALIASES[key] || key;
  return ROLES[mapped] ? mapped : null;
}

function isUsableCredentialValue(val) {
  const s = String(val || '').trim();
  if (!s) return false;
  return !/^(your[_-]|changeme|replace[_-]?me|placeholder|example|dummy|none$|null$|undefined$|<[^>]+>$|\$\{[^}]+\}$|sk-xxx+|xxx+$)/i.test(s);
}

function hasProviderCredentials(p) {
  if (p.isLocalProxy) return true;
  return isUsableCredentialValue(process.env[p.envKey]);
}

function getAllProviders() {
  const proxyUrl = (process.env.RUFLO_PROXY_URL || '').trim();
  if (!proxyUrl) return PROVIDERS;
  const clean = proxyUrl.replace(/\/+$/, '');
  const baseUrl = clean.endsWith('/chat/completions') ? clean : `${clean}/chat/completions`;
  const model = process.env.RUFLO_PROXY_MODEL || 'default';
  const localProxy = {
    id: 'local_proxy',
    name: 'Local Proxy (RUFLO_PROXY_URL)',
    envKey: 'RUFLO_PROXY_KEY',
    baseUrl,
    models: [{ id: model, cls: 'fast' }],
    maxInputTokens: 60000,
    maxConcurrency: 8,
    defaultLatencyMs: 200,
    isLocalProxy: true,
    keyless: false,
    noBearerWhenEmpty: true,
  };
  return [localProxy, ...PROVIDERS];
}

function getReadyProviders(preferredId = null) {
  const all = getAllProviders();
  if (preferredId) {
    const exact = all.find(p => p.id === String(preferredId).toLowerCase());
    if (!exact) throw new Error(`Unknown provider "${preferredId}". Valid: ${all.map(p => p.id).join(', ')}`);
    return [exact];
  }
  const proxies = all.filter(p => p.isLocalProxy);
  const keyed = all.filter(p => !p.keyless && !p.isLocalProxy && hasProviderCredentials(p));
  const keyless = all.filter(p => p.keyless);
  return [...proxies, ...keyed, ...keyless];
}

module.exports = {
  RUFLO_VERSION,
  GEMINI_DIR,
  ENV_FILE_PATH,
  PROVIDERS,
  ROLES,
  ROLE_ALIASES,
  resolveRole,
  loadRufloEnvFile,
  hasProviderCredentials,
  getAllProviders,
  getReadyProviders,
};
