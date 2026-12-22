#!/usr/bin/env node
// Pre-tool guard shared by Antigravity and Claude Code: asks for
// confirmation before Zoho Projects tools that permanently remove or detach
// data. Never blocks on bad input; always exits 0.
//
// Usage: node guard-destructive.mjs [--host antigravity|claude]
//
// Cursor ships no hook: its beforeMCPExecution matcher target is undocumented,
// and its neutral reply is an explicit allow that could bypass Cursor's own
// MCP approval. Cursor relies on its built-in approval instead.

import { realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

// Matches Zoho Projects MCP tools (named ZohoProjects_<action>, with any host
// prefix in front) whose action deletes, trashes, removes, unlinks,
// disassociates or deactivates data. Tools from other servers never match.
// Keep in sync with the matcher in hosts/claude/hooks.json.
export const DESTRUCTIVE_TOOL_PATTERN_SOURCE =
  'ZohoProjects_(?:[a-z0-9_]*_)?(?:delete|trash|deactivate|disassociate|dissociate|remove|unlink)_|ZohoProjects_move_entities_to_trash';

export const DESTRUCTIVE_TOOL_PATTERN = new RegExp(DESTRUCTIVE_TOOL_PATTERN_SOURCE);

export const HOSTS = Object.freeze(['antigravity', 'claude']);
export const DEFAULT_HOST = 'antigravity';

const isObject = (value) => typeof value === 'object' && value !== null && !Array.isArray(value);

const nonEmptyString = (value) => (typeof value === 'string' && value.length > 0 ? value : undefined);

const TOOL_KEY_RE = /^(?:mcp_?)?tool_?name$/i;
const NAME_KEY_RE = /^name$/i;

function asObject(value) {
  if (typeof value === 'string') {
    try {
      const parsed = JSON.parse(value);
      return isObject(parsed) ? parsed : {};
    } catch {
      return {};
    }
  }
  return isObject(value) ? value : {};
}

function extractTrailingZohoProjectsTool(value) {
  const name = nonEmptyString(value);
  if (!name) return undefined;
  const match = /(?:^|.*_)(ZohoProjects_[A-Za-z0-9_]+)$/.exec(name);
  return match ? match[1] : undefined;
}

// Antigravity sends MCP calls to PreToolUse either through the "call_mcp_tool"
// dispatcher ({"toolCall": {"name": "call_mcp_tool", "args": {"ServerName",
// "ToolName", "Arguments"}}}) or under a direct/prefixed tool name
// (e.g. "mcp_zoho-projects_mcp_ZohoProjects_delete_issue").
// Claude Code (PreToolUse) documents `tool_name`.
const TOOL_NAME_READERS = {
  antigravity: (event) => {
    const call = event.toolCall;
    if (!isObject(call)) return undefined;
    const callName = nonEmptyString(call.name);
    if (!callName) return undefined;
    if (callName === 'call_mcp_tool') {
      const args = asObject(call.args);
      const toolKeyCandidates = [];
      const fallbackCandidates = [];
      for (const [key, value] of Object.entries(args)) {
        if (TOOL_KEY_RE.test(key)) {
          toolKeyCandidates.push(value);
        } else if (NAME_KEY_RE.test(key)) {
          fallbackCandidates.push(value);
        }
      }
      const candidates = toolKeyCandidates.length > 0 ? toolKeyCandidates : fallbackCandidates;
      const tools = candidates.map(extractTrailingZohoProjectsTool).filter(Boolean);
      return tools.find((t) => DESTRUCTIVE_TOOL_PATTERN.test(t)) ?? tools[0];
    }
    return extractTrailingZohoProjectsTool(callName);
  },
  claude: (event) => nonEmptyString(event.tool_name),
};

const resolveHost = (host) => (HOSTS.includes(host) ? host : DEFAULT_HOST);

export function parseHost(argv) {
  const args = Array.isArray(argv) ? argv : [];
  for (let i = 0; i < args.length; i += 1) {
    const arg = args[i];
    if (arg === '--host') return resolveHost(args[i + 1]);
    if (typeof arg === 'string' && arg.startsWith('--host=')) return resolveHost(arg.slice('--host='.length));
  }
  return DEFAULT_HOST;
}

export function getToolName(event, host = DEFAULT_HOST) {
  if (!isObject(event)) return undefined;
  return TOOL_NAME_READERS[resolveHost(host)](event);
}

// Host-neutral decision: {} to stay out of the way, or { decision, reason }.
export function evaluate(event, host = DEFAULT_HOST) {
  const toolName = getToolName(event, host);
  if (!toolName || !DESTRUCTIVE_TOOL_PATTERN.test(toolName)) return {};
  return {
    decision: 'ask',
    reason:
      `${toolName} permanently removes or detaches Zoho Projects data. ` +
      'Confirm the exact records and the change before allowing it.',
  };
}

const OUTPUT_FORMATTERS = {
  // force_ask always prompts, even when the user chose "Always Allow".
  antigravity: (result) => ({ decision: 'force_ask', reason: result.reason }),
  claude: (result) => ({
    hookSpecificOutput: {
      hookEventName: 'PreToolUse',
      permissionDecision: result.decision,
      permissionDecisionReason: result.reason,
    },
  }),
};

// In Antigravity, "allow" is a true no-op that leaves normal approval policy
// and other hooks' decisions (such as "auto_approve") intact, whereas "ask"
// has higher precedence than "auto_approve" and would disrupt unrelated MCP
// plugins.
const NEUTRAL_OUTPUT = {
  antigravity: () => ({ decision: 'allow' }),
  claude: () => ({}),
};

export function formatOutput(result, host = DEFAULT_HOST) {
  const resolved = resolveHost(host);
  if (!isObject(result) || result.decision !== 'ask') return NEUTRAL_OUTPUT[resolved]();
  return OUTPUT_FORMATTERS[resolved](result);
}

function parseEvent(raw) {
  try {
    return JSON.parse(raw);
  } catch {
    return undefined;
  }
}

async function readStdin() {
  const chunks = [];
  for await (const chunk of process.stdin) chunks.push(chunk);
  return Buffer.concat(chunks).toString('utf8');
}

async function main() {
  const host = parseHost(process.argv.slice(2));
  let result = {};
  try {
    result = evaluate(parseEvent(await readStdin()), host);
  } catch {
    result = {};
  }
  process.stdout.write(`${JSON.stringify(formatOutput(result, host))}\n`);
  process.exitCode = 0;
}

function isDirectRun() {
  try {
    return realpathSync(process.argv[1] ?? '') === realpathSync(fileURLToPath(import.meta.url));
  } catch {
    return false;
  }
}

if (isDirectRun()) {
  main();
}
