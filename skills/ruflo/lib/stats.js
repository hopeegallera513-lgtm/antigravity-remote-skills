'use strict';

const fs = require('fs');
const path = require('path');
const { GEMINI_DIR } = require('./providers');

const STATS_PATH = path.join(GEMINI_DIR, 'ruflo-stats.json');

function loadStats() {
  try {
    if (fs.existsSync(STATS_PATH)) {
      const s = JSON.parse(fs.readFileSync(STATS_PATH, 'utf8'));
      if (s && typeof s === 'object') return s;
    }
  } catch (_) {}
  return { totalRuns: 0, externalTokens: 0, compressionSaved: 0, hostOverhead: 0, netSaved: 0, cacheHits: 0, byProvider: {} };
}

function recordStats({ providerBreakdown = {}, promptTokens = 0, completionTokens = 0, compressionSaved = 0, hostOverhead = 0, cacheHits = 0 }) {
  const s = loadStats();
  const ext = promptTokens + completionTokens;
  const net = Math.max(0, ext + compressionSaved - hostOverhead);
  s.totalRuns += 1;
  s.externalTokens += ext;
  s.compressionSaved += compressionSaved;
  s.hostOverhead += hostOverhead;
  s.netSaved += net;
  s.cacheHits += cacheHits;
  for (const [pid, v] of Object.entries(providerBreakdown)) {
    if (!s.byProvider[pid]) s.byProvider[pid] = { calls: 0, tokens: 0 };
    s.byProvider[pid].calls += v.calls || 0;
    s.byProvider[pid].tokens += v.tokens || 0;
  }
  try {
    fs.mkdirSync(path.dirname(STATS_PATH), { recursive: true });
    const tmp = `${STATS_PATH}.${process.pid}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(s, null, 2), 'utf8');
    fs.renameSync(tmp, STATS_PATH);
  } catch (_) {}
  return s;
}

function formatFooter({ elapsedMs, providerBreakdown = {}, promptTokens = 0, completionTokens = 0, compressionSaved = 0, hostOverhead = 0, cacheHits = 0, verifyInfo = null }, totals) {
  const ext = promptTokens + completionTokens;
  const denom = ext + hostOverhead;
  const pct = denom > 0 ? ((ext / denom) * 100).toFixed(1) : '0.0';
  const provStr = Object.entries(providerBreakdown).map(([k, v]) => `${k}×${v.calls}`).join('+') || 'cache';
  const cmpStr = compressionSaved > 0 ? ` +${compressionSaved.toLocaleString()}cmp` : '';
  const cacheStr = cacheHits > 0 ? ` cache×${cacheHits}` : '';
  const verStr = verifyInfo ? (verifyInfo.passed ? ' verify:PASS' : ' verify:FAIL') : '';
  return `[RUFLO] ${(elapsedMs / 1000).toFixed(1)}s | ${provStr}${cacheStr}${verStr} | ${ext.toLocaleString()} tok (${promptTokens}in/${completionTokens}out${cmpStr}, host~${hostOverhead}, ${pct}%) | Lifetime: ${totals.netSaved.toLocaleString()} net saved (${totals.totalRuns} runs)`;
}

module.exports = {
  STATS_PATH,
  loadStats,
  recordStats,
  formatFooter,
};
