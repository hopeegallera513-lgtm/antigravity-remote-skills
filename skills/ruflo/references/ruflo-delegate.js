#!/usr/bin/env node
'use strict';

const fs = require('fs');
const { RUFLO_VERSION, ROLES, getAllProviders, hasProviderCredentials, getReadyProviders } = require('../lib/providers');
const { HEALTH_PATH, estimateTokens, flushState, isSidelined, callLLM, clearCache } = require('../lib/client');
const { STATS_PATH, loadStats, recordStats, formatFooter } = require('../lib/stats');
const { routeAuto, runSingle, runMap, runSwarm } = require('../lib/swarm');

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) args[key] = true;
      else { args[key] = next; i++; }
    } else {
      args._.push(a);
    }
  }
  return args;
}

function getCompressMode(args) {
  if (args.signatures) return 'signatures';
  if (args.compact) return 'compact';
  if (args.compress) return String(args.compress);
  return 'auto';
}

function printHelp() {
  console.log(`Ruflo v${RUFLO_VERSION} — Fast, Token-Saving Delegation & Parallel Swarming

Usage:
  node ruflo-delegate.js auto "<prompt>" [--files "a,b"] [--out file]
  node ruflo-delegate.js ask "<prompt>" [--files "a,b"] [--out file]
  node ruflo-delegate.js agent <role> --task "<prompt>" [--files "a,b"] [--extract-code file] [--verify cmd]
  node ruflo-delegate.js swarm ["<goal>"] [--tasks "A;;B;;C"] [--tasks-file plan.json] [--files "src/"] [--out-dir dir] [--max-nodes 6] [--concurrency 6] [--raw]
  node ruflo-delegate.js map --task "<prompt>" --files "src/" [--signatures|--compact] [--no-reduce]
  node ruflo-delegate.js doctor | providers | stats | reset-stats | clear-cache

Roles: ${Object.keys(ROLES).join(' | ')}`);
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const cmd = args._[0];
  if (!cmd || cmd === 'help' || args.help) { printHelp(); return; }

  if (cmd === 'providers') {
    console.log(`\nRuflo v${RUFLO_VERSION} Providers:\n`);
    for (const p of getAllProviders()) {
      const status = p.isLocalProxy ? 'READY (Proxy)' : (p.keyless ? 'FALLBACK (Keyless)' : (hasProviderCredentials(p) ? 'READY (Keyed)' : `Needs ${p.envKey}`));
      const active = p.models.filter(m => !isSidelined(p.id, m.id)).length;
      console.log(`- ${p.id.padEnd(12)} | ${status.padEnd(18)} | ${active}/${p.models.length} active | conc ${p.maxConcurrency}`);
    }
    return;
  }

  if (cmd === 'doctor') {
    try { if (fs.existsSync(HEALTH_PATH)) fs.unlinkSync(HEALTH_PATH); } catch (_) {}
    const ready = getReadyProviders();
    console.log(`\nRuflo v${RUFLO_VERSION} Doctor (6s timeout, parallel probe):\n`);
    const results = await Promise.all(ready.map(async p => {
      try {
        const res = await callLLM({
          preferredProvider: p.id,
          role: 'general',
          userPrompt: 'Reply with: OK',
          maxTokens: 32,
          useCache: false,
          timeoutMs: 6000,
          maxAttempts: 2,
        });
        return { ok: true, line: `- [OK]   ${p.id.padEnd(12)} | ${res.model.padEnd(38)} | ${res.elapsedMs}ms` };
      } catch (err) {
        return { ok: false, line: `- [FAIL] ${p.id.padEnd(12)} | ${err.message.split('\n')[0].slice(0, 80)}` };
      }
    }));
    for (const r of results) console.log(r.line);
    if (!results.some(r => r.ok)) process.exitCode = 1;
    return;
  }

  if (cmd === 'stats') {
    const s = loadStats();
    console.log(`\nRuflo v${RUFLO_VERSION} Stats: ${s.totalRuns} runs | ${s.externalTokens.toLocaleString()} offloaded | ${s.netSaved.toLocaleString()} net saved | ${s.cacheHits} cache hits`);
    for (const [k, v] of Object.entries(s.byProvider)) {
      console.log(`- ${k.padEnd(12)} | ${v.calls} calls | ${v.tokens.toLocaleString()} tok`);
    }
    return;
  }

  if (cmd === 'reset-stats') {
    try { if (fs.existsSync(STATS_PATH)) fs.unlinkSync(STATS_PATH); } catch (_) {}
    console.log('Ruflo stats reset.');
    return;
  }

  if (cmd === 'clear-cache') {
    clearCache();
    console.log('Ruflo cache cleared.');
    return;
  }

  const t0 = Date.now();
  const fileList = args.files ? String(args.files).split(',').filter(Boolean) : [];
  const common = {
    files: fileList,
    compress: getCompressMode(args),
    provider: args.provider,
    model: args.model,
    maxTokens: args['max-tokens'] ? Number(args['max-tokens']) : undefined,
    timeoutMs: args.timeout ? Number(args.timeout) : undefined,
    useCache: !args['no-cache'],
    think: Boolean(args.think),
    privacyMode: args['strict-privacy'] ? 'block' : (args['no-redact'] ? 'off' : 'redact'),
    out: args.out || null,
  };

  let res;
  let promptLabel = '';

  if (cmd === 'auto') {
    const prompt = args.task || args._.slice(1).join(' ');
    if (!prompt && !args.tasks && !args['tasks-file']) { console.error('Error: auto "<prompt>" required.'); process.exit(1); }
    promptLabel = prompt;
    if (args.tasks || args['tasks-file']) {
      res = await runSwarm({ ...common, goal: prompt, tasks: args.tasks, tasksFile: args['tasks-file'], outDir: args['out-dir'], maxNodes: Number(args['max-nodes'] || 6), concurrency: Number(args.concurrency || 6), raw: Boolean(args.raw), verify: args.verify });
    } else {
      const route = routeAuto(prompt, fileList);
      if (route.mode === 'swarm') {
        res = await runSwarm({ ...common, goal: prompt, outDir: args['out-dir'], maxNodes: Number(args['max-nodes'] || 6), concurrency: Number(args.concurrency || 6), raw: Boolean(args.raw), verify: args.verify });
      } else if (route.mode === 'map' && fileList.length > 0) {
        res = await runMap({ ...common, task: prompt, role: route.role, concurrency: Number(args.concurrency || 6), reduce: args['no-reduce'] ? false : true });
      } else {
        res = await runSingle({ ...common, role: route.role, prompt, extractCode: args['extract-code'], verify: args.verify });
      }
    }
  } else if (cmd === 'ask' || cmd === 'reply') {
    const prompt = args.task || args._.slice(1).join(' ');
    if (!prompt) { console.error('Error: ask "<prompt>" required.'); process.exit(1); }
    promptLabel = prompt;
    res = await runSingle({ ...common, role: 'general', prompt: args.context ? `${args.context}\n\n${prompt}` : prompt });
  } else if (cmd === 'agent' || cmd === 'run') {
    const role = cmd === 'agent' ? (args._[1] || 'general') : (args.role || 'general');
    const prompt = args.task || (cmd === 'agent' ? args._.slice(2).join(' ') : args._.slice(1).join(' '));
    if (!prompt) { console.error('Error: agent <role> --task "<prompt>" required.'); process.exit(1); }
    promptLabel = prompt;
    res = await runSingle({ ...common, role, prompt, extractCode: args['extract-code'], verify: args.verify });
  } else if (cmd === 'map') {
    const task = args.task || args._.slice(1).join(' ');
    if (!task || fileList.length === 0) { console.error('Error: map --task "<prompt>" --files "src/" required.'); process.exit(1); }
    promptLabel = task;
    res = await runMap({ ...common, task, role: args.role || 'researcher', concurrency: Number(args.concurrency || 6), reduce: args['no-reduce'] ? false : true });
  } else if (cmd === 'swarm') {
    const goal = args.task || args._.slice(1).join(' ');
    if (!goal && !args.tasks && !args['tasks-file']) { console.error('Error: swarm "<goal>" or --tasks "A;;B" required.'); process.exit(1); }
    promptLabel = goal || String(args.tasks || args['tasks-file']);
    res = await runSwarm({ ...common, goal, tasks: args.tasks, tasksFile: args['tasks-file'], outDir: args['out-dir'], maxNodes: Number(args['max-nodes'] || 6), concurrency: Number(args.concurrency || 6), raw: Boolean(args.raw), verify: args.verify });
  } else {
    console.error(`Unknown command: ${cmd}`);
    printHelp();
    process.exit(1);
  }

  const hostOverhead = estimateTokens(promptLabel) + estimateTokens(res.display) + 40;
  const totals = recordStats({ ...res, hostOverhead });
  console.log(res.display);
  console.log(formatFooter({ elapsedMs: Date.now() - t0, ...res, hostOverhead }, totals));
  if (res.verifyInfo && !res.verifyInfo.passed) process.exitCode = 2;
}

main()
  .catch(err => {
    console.error(`[ruflo error] ${err.message}`);
    process.exitCode = 1;
  })
  .finally(() => {
    flushState();
  });
