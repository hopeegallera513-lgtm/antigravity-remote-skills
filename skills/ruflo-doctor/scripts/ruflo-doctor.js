#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const RUFLO_ROOT = path.resolve(__dirname, '../../ruflo');
const { RUFLO_VERSION, ENV_FILE_PATH, ROLES, getAllProviders, hasProviderCredentials } = require(path.join(RUFLO_ROOT, 'lib/providers'));
const { HEALTH_PATH, loadHealth, isSidelined, callLLM, flushState } = require(path.join(RUFLO_ROOT, 'lib/client'));
const { loadStats } = require(path.join(RUFLO_ROOT, 'lib/stats'));

function parseArgs(argv) {
  const args = {};
  for (const a of argv) {
    if (a.startsWith('--')) args[a.slice(2)] = true;
  }
  return args;
}

function checkSyntax() {
  const files = [
    path.join(RUFLO_ROOT, 'references/ruflo-delegate.js'),
    ...fs.readdirSync(path.join(RUFLO_ROOT, 'lib')).filter(f => f.endsWith('.js')).map(f => path.join(RUFLO_ROOT, 'lib', f)),
  ];
  const failures = [];
  for (const f of files) {
    const r = spawnSync(process.execPath, ['--check', f], { encoding: 'utf8' });
    if (r.status !== 0) failures.push({ file: path.basename(f), error: (r.stderr || '').trim() });
  }
  return { checked: files.length, ok: failures.length === 0, failures };
}

function runTests() {
  const testFile = path.join(RUFLO_ROOT, 'tests/ruflo.test.js');
  if (!fs.existsSync(testFile)) return { skipped: true };
  const r = spawnSync(process.execPath, ['--test', testFile], { encoding: 'utf8', timeout: 30000 });
  const out = `${r.stdout || ''}\n${r.stderr || ''}`;
  const pass = out.match(/# pass (\d+)/)?.[1];
  const fail = out.match(/# fail (\d+)/)?.[1];
  return { skipped: false, ok: r.status === 0, passed: Number(pass || 0), failed: Number(fail || 0) };
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.fix) {
    try { if (fs.existsSync(HEALTH_PATH)) fs.unlinkSync(HEALTH_PATH); } catch (_) {}
  }

  const allProviders = getAllProviders();
  const health = loadHealth();
  const stats = loadStats();
  const syntax = checkSyntax();
  const tests = args.quick ? { skipped: true } : runTests();

  const providerReport = await Promise.all(allProviders.map(async p => {
    const ready = p.isLocalProxy || p.keyless || hasProviderCredentials(p);
    const activeModels = p.models.filter(m => !isSidelined(p.id, m.id)).length;
    let probe = null;
    if (args.probe && ready) {
      try {
        const r = await callLLM({
          preferredProvider: p.id,
          role: 'general',
          userPrompt: 'Reply: OK',
          maxTokens: 16,
          useCache: false,
          timeoutMs: 6000,
          maxAttempts: 2,
        });
        probe = `OK (${r.model}, ${r.elapsedMs}ms)`;
      } catch (e) {
        probe = `FAIL (${e.message.split('\n')[0].slice(0, 60)})`;
      }
    }
    return {
      id: p.id,
      status: p.keyless ? 'FALLBACK (Keyless)' : (ready ? 'READY (Keyed)' : `MISSING (${p.envKey})`),
      activeModels,
      totalModels: p.models.length,
      probe,
    };
  }));

  flushState();

  const report = {
    rufloVersion: RUFLO_VERSION,
    envFile: { path: ENV_FILE_PATH, exists: fs.existsSync(ENV_FILE_PATH) },
    stats,
    providers: providerReport,
    roles: Object.keys(ROLES),
    activeBreakers: Object.entries(health).filter(([, v]) => v?.until > Date.now()).map(([k, v]) => ({ endpoint: k, remainingSec: Math.ceil((v.until - Date.now()) / 1000) })),
    codeHealth: { syntax, tests },
  };

  if (args.json) {
    console.log(JSON.stringify(report, null, 2));
    return;
  }

  console.log(`\n=== Ruflo Doctor (v${RUFLO_VERSION}) ===`);
  console.log(`Stats  : ${stats.totalRuns} runs | ${stats.externalTokens.toLocaleString()} offloaded | ${stats.netSaved.toLocaleString()} net saved`);
  console.log(`Syntax : ${syntax.ok ? `PASS (${syntax.checked} files)` : `FAIL (${syntax.failures.length})`}`);
  console.log(`Tests  : ${tests.skipped ? 'SKIPPED' : (tests.ok ? `PASS (${tests.passed} passed)` : `FAIL (${tests.failed} failed)`)}`);
  console.log('\n--- Providers ---');
  for (const p of providerReport) {
    console.log(`- ${p.id.padEnd(12)} | ${p.status.padEnd(20)} | ${p.activeModels}/${p.totalModels} active${p.probe ? ` | ${p.probe}` : ''}`);
  }
  console.log(`\n--- Roles (${report.roles.length}) ---\n${report.roles.join(', ')}`);
}

main().catch(err => {
  console.error(`[ruflo-doctor error] ${err.message}`);
  process.exit(1);
});
