'use strict';

const fs = require('fs');
const path = require('path');
const { ROLES, resolveRole } = require('./providers');
const { callLLM } = require('./client');
const { readFiles, extractAndWriteFiles, sanitizeRelativeTarget, verifyFiles, runVerifyCmd } = require('./files');

async function runPool(items, concurrency, fn) {
  const results = new Array(items.length);
  let cursor = 0;
  await Promise.all(Array.from({ length: Math.min(concurrency, items.length) }, async () => {
    while (true) {
      const idx = cursor++;
      if (idx >= items.length) break;
      results[idx] = await fn(items[idx], idx);
    }
  }));
  return results;
}

function extractJsonArray(text) {
  const s = String(text || '');
  const fence = s.match(/```(?:json)?\s*\n([\s\S]*?)```/i);
  if (fence) {
    try {
      const parsed = JSON.parse(fence[1].trim());
      if (Array.isArray(parsed)) return parsed;
    } catch (_) {}
  }
  const start = s.indexOf('[');
  const end = s.lastIndexOf(']');
  if (start !== -1 && end > start) {
    try {
      const parsed = JSON.parse(s.slice(start, end + 1));
      if (Array.isArray(parsed)) return parsed;
    } catch (_) {}
  }
  return null;
}

function parseTasksFlag(tasksStr, maxNodes = 12) {
  return String(tasksStr)
    .split(/\|\||;;/)
    .map(s => s.trim())
    .filter(Boolean)
    .slice(0, maxNodes)
    .map((raw, i) => {
      let task = raw;
      let role = 'coder';
      const rm = task.match(/\[([a-zA-Z0-9_-]+)\]/);
      if (rm && resolveRole(rm[1])) {
        role = resolveRole(rm[1]);
        task = task.replace(rm[0], '').trim();
      }
      let targetFile = null;
      const fm = task.match(/`([^`]+)`/);
      if (fm) targetFile = sanitizeRelativeTarget(fm[1]);
      return { id: `t${i + 1}`, role, task, deps: [], targetFile };
    });
}

function routeAuto(prompt, fileList = []) {
  const p = String(prompt || '').trim();
  const lower = p.toLowerCase();
  if (fileList.length >= 4 || /\b(across all files|every file|scan repo|map-reduce)\b/i.test(lower)) {
    return { mode: 'map', role: 'researcher' };
  }
  if (/\b(full[- ]stack|end[- ]to[- ]end|multi[- ]file|build a complete|create a web app|swarm)\b/i.test(lower) || (p.length > 350 && /\b(and|also|plus|with tests)\b/i.test(lower))) {
    return { mode: 'swarm', role: 'planner' };
  }
  if (/\b(security audit|vulnerability|cve|code review|review this|find bugs)\b/i.test(lower)) {
    return { mode: 'agent', role: 'reviewer' };
  }
  if (/\b(unit test|integration test|write tests|jest|vitest|pytest)\b/i.test(lower)) {
    return { mode: 'agent', role: 'tester' };
  }
  if (/\b(architect|system design|schema design)\b/i.test(lower)) {
    return { mode: 'agent', role: 'architect' };
  }
  if (/\b(implement|refactor|write a function|write a script|fix bug|debug|optimize)\b/i.test(lower) || fileList.length > 0) {
    return { mode: 'agent', role: 'coder' };
  }
  return { mode: 'ask', role: 'general' };
}

async function runSingle({ role = 'general', prompt, files = [], compress = 'auto', extractCode = null, verify = null, out = null, provider, model, maxTokens, timeoutMs, useCache = true, think = false, privacyMode = 'redact' }) {
  const resolvedRole = resolveRole(role) || 'general';
  const { content: filesContent, rawTokens, compressedTokens } = readFiles(files, { compress });
  const compressionSaved = Math.max(0, rawTokens - compressedTokens);
  const fullPrompt = filesContent ? `${prompt}\n\n### Attached Files\n${filesContent}` : prompt;

  let res = await callLLM({
    preferredProvider: provider,
    requestedModel: model,
    role: resolvedRole,
    userPrompt: fullPrompt,
    maxTokens,
    useCache,
    timeoutMs,
    think,
    privacyMode,
  });

  let writtenFiles = extractCode ? extractAndWriteFiles(res.output, extractCode) : [];
  let verifyInfo = null;

  if (writtenFiles.length > 0 || verify) {
    let check = writtenFiles.length > 0 ? await verifyFiles(writtenFiles) : { ok: true };
    if (check.ok && verify) check = await runVerifyCmd(verify);
    if (!check.ok) {
      res = await callLLM({
        preferredProvider: provider,
        requestedModel: model,
        role: resolvedRole,
        userPrompt: `${fullPrompt}\n\nVerification failed:\n${check.error}\nFix and return complete output.`,
        maxTokens,
        useCache: false,
        excludeProvider: res.provider.id,
        timeoutMs,
        think,
        privacyMode,
      });
      if (extractCode) writtenFiles = extractAndWriteFiles(res.output, extractCode);
      check = writtenFiles.length > 0 ? await verifyFiles(writtenFiles) : { ok: true };
      if (check.ok && verify) check = await runVerifyCmd(verify);
    }
    verifyInfo = { passed: check.ok, error: check.error || null };
  }

  let outputText = res.output;
  if (out) {
    const outPath = path.resolve(out);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, res.output, 'utf8');
    outputText = `Saved ${res.output.length.toLocaleString()} chars to ${outPath}`;
  } else if (writtenFiles.length > 0) {
    outputText = `Wrote ${writtenFiles.length} file(s): ${writtenFiles.map(f => path.basename(f)).join(', ')}`;
  }

  return {
    output: res.output,
    display: outputText,
    providerBreakdown: { [res.provider.id]: { calls: 1, tokens: res.promptTokens + res.completionTokens } },
    promptTokens: res.promptTokens,
    completionTokens: res.completionTokens,
    compressionSaved,
    cacheHits: res.cacheHit ? 1 : 0,
    verifyInfo,
    writtenFiles,
  };
}

async function runMap({ task, files = [], role = 'researcher', compress = 'auto', concurrency = 6, reduce = true, out = null, provider, model, maxTokens, timeoutMs, useCache = true, think = false, privacyMode = 'redact' }) {
  const { files: loaded, rawTokens, compressedTokens } = readFiles(files, { compress });
  if (loaded.length === 0) throw new Error('No readable files matched for map.');
  const compressionSaved = Math.max(0, rawTokens - compressedTokens);

  const perFile = await runPool(loaded, concurrency, async (f, idx) => {
    const res = await callLLM({
      preferredProvider: provider,
      requestedModel: model,
      role,
      userPrompt: `${task}\n\n${f.chunk}`,
      maxTokens,
      useCache,
      workerIndex: idx,
      timeoutMs,
      think,
      privacyMode,
    });
    return { file: f.displayPath, ...res };
  });

  const breakdown = {};
  let promptTokens = 0;
  let completionTokens = 0;
  let cacheHits = 0;
  for (const r of perFile) {
    promptTokens += r.promptTokens;
    completionTokens += r.completionTokens;
    if (r.cacheHit) cacheHits++;
    breakdown[r.provider.id] = breakdown[r.provider.id] || { calls: 0, tokens: 0 };
    breakdown[r.provider.id].calls += 1;
    breakdown[r.provider.id].tokens += r.promptTokens + r.completionTokens;
  }

  let body = perFile.map(r => `### ${r.file} (${r.provider.id}/${r.model})\n${r.output}`).join('\n\n');
  if (reduce && perFile.length > 1) {
    const red = await callLLM({
      preferredProvider: provider,
      requestedModel: model,
      role: 'writer',
      userPrompt: `Task: ${task}\n\nMerge these ${perFile.length} file analyses into one concise report:\n\n${body}`,
      maxTokens,
      useCache,
      timeoutMs,
      think,
      privacyMode,
    });
    promptTokens += red.promptTokens;
    completionTokens += red.completionTokens;
    if (red.cacheHit) cacheHits++;
    breakdown[red.provider.id] = breakdown[red.provider.id] || { calls: 0, tokens: 0 };
    breakdown[red.provider.id].calls += 1;
    breakdown[red.provider.id].tokens += red.promptTokens + red.completionTokens;
    body = red.output;
  }

  let display = body;
  if (out) {
    const outPath = path.resolve(out);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, body, 'utf8');
    display = `Map-reduce (${loaded.length} files) saved to ${outPath}`;
  }

  return { output: body, display, providerBreakdown: breakdown, promptTokens, completionTokens, compressionSaved, cacheHits };
}

async function runSwarm({ goal = '', tasks = null, tasksFile = null, files = [], compress = 'auto', outDir = null, maxNodes = 6, concurrency = 6, raw = false, verify = null, out = null, provider, model, maxTokens, timeoutMs, useCache = true, think = false, privacyMode = 'redact' }) {
  const { files: loaded, rawTokens, compressedTokens } = readFiles(files, { compress });
  const compressionSaved = Math.max(0, rawTokens - compressedTokens);
  const resolvedOutDir = outDir ? path.resolve(outDir) : null;
  if (resolvedOutDir) fs.mkdirSync(resolvedOutDir, { recursive: true });

  const breakdown = {};
  let promptTokens = 0;
  let completionTokens = 0;
  let cacheHits = 0;
  const track = (res) => {
    promptTokens += res.promptTokens || 0;
    completionTokens += res.completionTokens || 0;
    if (res.cacheHit) cacheHits++;
    if (res.provider?.id) {
      breakdown[res.provider.id] = breakdown[res.provider.id] || { calls: 0, tokens: 0 };
      breakdown[res.provider.id].calls += 1;
      breakdown[res.provider.id].tokens += (res.promptTokens || 0) + (res.completionTokens || 0);
    }
  };

  let nodes = null;
  if (tasks) {
    nodes = parseTasksFlag(tasks, maxNodes);
  } else if (tasksFile) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(tasksFile), 'utf8'));
    nodes = (Array.isArray(parsed) ? parsed : (parsed.nodes || [])).slice(0, maxNodes).map((n, i) => ({
      id: String(n.id || `n${i + 1}`),
      role: resolveRole(n.role) || 'coder',
      task: String(n.task || ''),
      deps: Array.isArray(n.deps) ? n.deps.map(String) : [],
      targetFile: n.targetFile ? sanitizeRelativeTarget(n.targetFile) : null,
    })).filter(n => n.task);
  } else {
    const fileListHint = loaded.length > 0 ? `\nAvailable files: ${loaded.map(f => f.displayPath).join(', ')}` : '';
    const dirHint = resolvedOutDir ? `\nOutput dir: ${resolvedOutDir} (set "targetFile" for code nodes).` : '';
    const planPrompt = `Goal: ${goal}\nMax nodes: ${maxNodes}.${fileListHint}${dirHint}`;
    const pr = await callLLM({ preferredProvider: provider, requestedModel: model, role: 'planner', userPrompt: planPrompt, maxTokens: 2048, useCache, timeoutMs, think, privacyMode });
    track(pr);
    let arr = extractJsonArray(pr.output);
    if (!arr || arr.length === 0) {
      const pr2 = await callLLM({
        preferredProvider: provider, requestedModel: model, role: 'planner',
        userPrompt: `${planPrompt}\nReply ONLY with a valid JSON array.`,
        maxTokens: 2048, useCache: false, excludeProvider: pr.provider.id, timeoutMs, think, privacyMode,
      });
      track(pr2);
      arr = extractJsonArray(pr2.output);
    }
    nodes = (arr && arr.length > 0 ? arr : [{ id: 'n1', role: 'general', task: goal, deps: [], targetFile: null }])
      .slice(0, maxNodes)
      .map((n, i) => ({
        id: String(n.id || `n${i + 1}`),
        role: resolveRole(n.role) || 'general',
        task: String(n.task || goal),
        deps: Array.isArray(n.deps) ? n.deps.map(String) : [],
        targetFile: n.targetFile ? sanitizeRelativeTarget(n.targetFile) : null,
      }));
  }

  const validIds = new Set(nodes.map(n => n.id));
  nodes.forEach(n => { n.deps = n.deps.filter(d => validIds.has(d) && d !== n.id); });

  const results = {};
  const failed = {};
  const pending = new Set(nodes.map(n => n.id));
  const inFlight = new Map();
  const lockedFiles = new Set();
  const writtenFiles = new Set();
  let workerIdx = 0;

  while (pending.size > 0 || inFlight.size > 0) {
    const ready = nodes.filter(n => pending.has(n.id) && n.deps.every(d => d in results));
    if (ready.length === 0 && inFlight.size === 0 && pending.size > 0) {
      const first = nodes.find(n => pending.has(n.id));
      if (first) { first.deps = []; ready.push(first); }
    }

    for (const node of ready) {
      if (inFlight.size >= concurrency) break;
      if (node.targetFile && lockedFiles.has(node.targetFile)) continue;
      pending.delete(node.id);
      if (node.targetFile) lockedFiles.add(node.targetFile);

      const idx = workerIdx++;
      const p = (async () => {
        const depCtx = node.deps.map(d => `[${d}]\n${String(results[d] || '').slice(0, 3500)}`).join('\n\n');
        const fileCtx = loaded.length > 0 ? loaded.map(f => f.chunk).join('\n\n').slice(0, 12000) : '';
        const targetHint = node.targetFile ? `\nTarget file: \`${node.targetFile}\` (emit clean code for this file).` : '';
        const userPrompt = [
          goal ? `Goal: ${goal}` : '',
          `Subtask (${node.id}): ${node.task}${targetHint}`,
          depCtx ? `Upstream outputs:\n${depCtx}` : '',
          fileCtx ? `### Files\n${fileCtx}` : '',
        ].filter(Boolean).join('\n\n');

        const res = await callLLM({
          preferredProvider: provider, requestedModel: model, role: node.role,
          userPrompt, maxTokens, useCache, workerIndex: idx, timeoutMs, think, privacyMode,
        });
        track(res);
        if (node.targetFile && resolvedOutDir) {
          for (const wf of extractAndWriteFiles(res.output, path.join(resolvedOutDir, node.targetFile))) {
            writtenFiles.add(wf);
          }
        }
        return { ok: true, node, output: res.output };
      })().catch(err => ({ ok: false, node, error: err.message }));

      inFlight.set(node.id, p);
    }

    if (inFlight.size === 0) continue;
    const done = await Promise.race(inFlight.values());
    inFlight.delete(done.node.id);
    if (done.node.targetFile) lockedFiles.delete(done.node.targetFile);
    if (done.ok) {
      results[done.node.id] = done.output;
    } else {
      failed[done.node.id] = done.error;
      for (const n of nodes) {
        if (pending.has(n.id) && n.deps.includes(done.node.id)) {
          pending.delete(n.id);
          failed[n.id] = `blocked by ${done.node.id}`;
        }
      }
    }
  }

  if (Object.keys(failed).length > 0 && Object.keys(results).length === 0) {
    throw new Error(`Swarm failed: ${JSON.stringify(failed)}`);
  }

  const materialized = [...writtenFiles];
  let verifyInfo = null;
  if (materialized.length > 0 || verify) {
    let check = materialized.length > 0 ? await verifyFiles(materialized) : { ok: true };
    if (check.ok && verify) check = await runVerifyCmd(verify);
    verifyInfo = { passed: check.ok, error: check.error || null };
  }

  let finalOutput;
  if (resolvedOutDir && materialized.length > 0) {
    finalOutput = `Materialized ${materialized.length} file(s) in ${resolvedOutDir}:\n${materialized.map(f => `- ${path.relative(resolvedOutDir, f)}`).join('\n')}`;
  } else if (raw || nodes.length === 1) {
    finalOutput = nodes.filter(n => n.id in results).map(n => `## ${n.id} (${n.role})\n${results[n.id]}`).join('\n\n');
  } else {
    const bundle = nodes.filter(n => n.id in results).map(n => `## ${n.id} (${n.role}): ${n.task}\n${String(results[n.id]).slice(0, 4500)}`).join('\n\n');
    const syn = await callLLM({
      preferredProvider: provider, requestedModel: model, role: 'writer',
      userPrompt: `Goal: ${goal || 'Synthesize results'}\n\n${bundle}`,
      maxTokens, useCache, timeoutMs, think, privacyMode,
    });
    track(syn);
    finalOutput = syn.output;
  }

  let display = finalOutput;
  if (out) {
    const outPath = path.resolve(out);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, finalOutput, 'utf8');
    display = `Swarm (${nodes.length} nodes) saved to ${outPath}`;
  }

  return {
    output: finalOutput,
    display,
    nodes,
    writtenFiles: materialized,
    verifyInfo,
    providerBreakdown: breakdown,
    promptTokens,
    completionTokens,
    compressionSaved,
    cacheHits,
  };
}

module.exports = {
  runPool,
  extractJsonArray,
  parseTasksFlag,
  routeAuto,
  runSingle,
  runMap,
  runSwarm,
};
