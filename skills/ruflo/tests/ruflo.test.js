'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');

const { getReadyProviders, resolveRole } = require('../lib/providers');
const { resetHealthMemory, buildSchedule, callLLM, isSidelined, sanitizeForKeyless, clearCache } = require('../lib/client');
const { compactText, extractSignatures, extractAndWriteFiles } = require('../lib/files');
const { routeAuto, parseTasksFlag, runSwarm, runMap } = require('../lib/swarm');

test('resolveRole maps aliases and known roles', () => {
  assert.equal(resolveRole('reply'), 'general');
  assert.equal(resolveRole('designer'), 'coder');
  assert.equal(resolveRole('coder'), 'coder');
  assert.equal(resolveRole('unknown_role'), null);
});

test('getReadyProviders orders keyed providers before keyless fallbacks', () => {
  const ready = getReadyProviders();
  const firstKeylessIdx = ready.findIndex(p => p.keyless);
  const lastKeyedIdx = ready.map(p => !p.keyless && !p.isLocalProxy).lastIndexOf(true);
  if (firstKeylessIdx !== -1 && lastKeyedIdx !== -1) {
    assert.ok(lastKeyedIdx < firstKeylessIdx, 'Keyed providers must precede keyless fallbacks');
  }
});

test('buildSchedule stripes across providers by workerIndex', () => {
  resetHealthMemory();
  const s0 = buildSchedule({ role: 'coder', workerIndex: 0 });
  const s1 = buildSchedule({ role: 'coder', workerIndex: 1 });
  assert.ok(s0.length > 0 && s1.length > 0);
  if (new Set(s0.map(x => x.provider.id)).size > 1) {
    assert.notEqual(s0[0].provider.id, s1[0].provider.id);
  }
});

test('sanitizeForKeyless redacts real secrets and allows test fixtures', () => {
  const res = sanitizeForKeyless('const k = "ghp_1234567890abcdef1234567890abcdef";', 'redact');
  assert.equal(res.redacted, 1);
  assert.ok(res.text.includes('[REDACTED:SECRET]'));
  assert.throws(() => sanitizeForKeyless('const k = "ghp_1234567890abcdef1234567890abcdef";', 'block'), /Privacy guard/);
  const ok = sanitizeForKeyless('const k = "sk-test-1234567890abcdef1234567890";', 'block');
  assert.ok(ok.text.includes('sk-test-'));
});

test('compactText and extractSignatures reduce token footprint', () => {
  const src = `// comment\n/* block */\nexport function add(a, b) {\n  return a + b;\n}\n\n\nconst x = 1;`;
  const cmp = compactText(src, '.js');
  assert.ok(!cmp.includes('comment') && !cmp.includes('block'));
  const sig = extractSignatures(src, '.js');
  assert.ok(sig.includes('export function add(a, b)'));
});

test('callLLM handles SSE streaming and caching', async () => {
  resetHealthMemory();
  clearCache();
  let calls = 0;
  const server = http.createServer((req, res) => {
    calls++;
    res.writeHead(200, { 'Content-Type': 'text/event-stream' });
    res.write('data: {"choices":[{"delta":{"content":"Hello "}}]}\n\n');
    res.write('data: {"choices":[{"delta":{"content":"World"}}],"usage":{"prompt_tokens":5,"completion_tokens":2}}\n\n');
    res.end('data: [DONE]\n\n');
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  process.env.RUFLO_PROXY_URL = `http://127.0.0.1:${server.address().port}/v1`;
  try {
    const r1 = await callLLM({ preferredProvider: 'local_proxy', role: 'general', userPrompt: 'hi' });
    assert.equal(r1.output, 'Hello World');
    assert.equal(r1.cacheHit, false);

    // Second identical call hits cache (0 HTTP calls)
    const r2 = await callLLM({ preferredProvider: 'local_proxy', role: 'general', userPrompt: 'hi' });
    assert.equal(r2.output, 'Hello World');
    assert.equal(r2.cacheHit, true);
    assert.equal(calls, 1);
  } finally {
    delete process.env.RUFLO_PROXY_URL;
    clearCache();
    server.close();
  }
});

test('callLLM sidelines reasoning-only replies', async () => {
  resetHealthMemory();
  const server = http.createServer((req, res) => {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ choices: [{ message: { content: '', reasoning_content: 'thinking...' } }] }));
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  process.env.RUFLO_PROXY_URL = `http://127.0.0.1:${server.address().port}/v1`;
  try {
    await assert.rejects(
      () => callLLM({ preferredProvider: 'local_proxy', requestedModel: 'm-reason', role: 'general', userPrompt: 'hi', useCache: false, maxAttempts: 1 }),
      /Reasoning-only/
    );
    assert.equal(isSidelined('local_proxy', 'm-reason'), true);
  } finally {
    delete process.env.RUFLO_PROXY_URL;
    server.close();
  }
});

test('runSwarm --tasks skips planner, runs in parallel, writes --out-dir, and verifies syntax', async () => {
  resetHealthMemory();
  const tmpOut = fs.mkdtempSync(path.join(os.tmpdir(), 'ruflo-v1-swarm-'));
  let calls = 0;
  const server = http.createServer((req, res) => {
    let body = '';
    req.on('data', c => { body += c; });
    req.on('end', () => {
      calls++;
      const parsed = JSON.parse(body);
      const usr = parsed.messages[1].content;
      res.writeHead(200, { 'Content-Type': 'application/json' });
      if (usr.includes('a.js')) {
        res.end(JSON.stringify({ choices: [{ message: { content: '```js\nexports.a = 1;\n```' } }] }));
      } else {
        res.end(JSON.stringify({ choices: [{ message: { content: '```js\nexports.b = 2;\n```' } }] }));
      }
    });
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  process.env.RUFLO_PROXY_URL = `http://127.0.0.1:${server.address().port}/v1`;
  try {
    const sw = await runSwarm({
      tasks: '[coder] Write a.js `a.js`;;[coder] Write b.js `b.js`',
      outDir: tmpOut,
      provider: 'local_proxy',
      useCache: false,
    });
    assert.equal(calls, 2);
    assert.equal(sw.verifyInfo.passed, true);
    assert.ok(fs.existsSync(path.join(tmpOut, 'a.js')));
    assert.ok(fs.existsSync(path.join(tmpOut, 'b.js')));
  } finally {
    delete process.env.RUFLO_PROXY_URL;
    server.close();
    fs.rmSync(tmpOut, { recursive: true, force: true });
  }
});

test('routeAuto and parseTasksFlag are deterministic', () => {
  assert.equal(routeAuto('Explain event loop', []).mode, 'ask');
  assert.equal(routeAuto('Review this for CVEs', ['a.js']).mode, 'agent');
  assert.equal(routeAuto('Review this for CVEs', ['a.js']).role, 'reviewer');
  assert.equal(routeAuto('Scan all files', ['a.js', 'b.js', 'c.js', 'd.js']).mode, 'map');
  const nodes = parseTasksFlag('[tester] Test x `x.test.js`;;[coder] Build y `y.js`');
  assert.equal(nodes.length, 2);
  assert.equal(nodes[0].role, 'tester');
  assert.equal(nodes[0].targetFile, 'x.test.js');
});
