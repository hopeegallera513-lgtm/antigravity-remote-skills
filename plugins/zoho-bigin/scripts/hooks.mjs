#!/usr/bin/env node
// PreToolUse hook for the Bigin plugin: always ask before a high-impact Bigin tool runs,
// even if the agent's permission mode or an "Always allow" grant would auto-approve it.
// Antigravity sends {"toolCall": {"name", "args"}, ...} on stdin; an MCP call may arrive
// under a prefixed name (e.g. "mcp_zoho-bigin-api_Bigin_deleteRecords") or through the
// "call_mcp_tool" dispatcher whose args carry {"ServerName", "ToolName", "Arguments"}.

const HIGH_IMPACT_RE =
  /^Bigin_(?:delete\w*|changeRecordOwner|changeMultipleRecordOwners|delink\w*|addNewUser|updateSpecificUser|updateUsersData|updateSpecificTag|updateMultipleTags|enableNotifications|updateNotificationDetails|updateOrDisableANotifDetails|disableNotifications)$/;

const IMPACT = [
  [/^Bigin_delete(User)$/, "removes a Bigin user"],
  [/^Bigin_delete/, "deletes data"],
  [/^Bigin_change\w*Owner/, "reassigns record ownership"],
  [/^Bigin_delink/, "unlinks related records"],
  [/User/, "changes Bigin user administration"],
  [/Tag/, "renames or changes tags across all records"],
  [/Notif/, "changes webhook notifications"],
];

function asObject(value) {
  if (typeof value === "string") {
    try {
      const parsed = JSON.parse(value);
      return parsed && typeof parsed === "object" && !Array.isArray(parsed)
        ? parsed
        : {};
    } catch {
      return {};
    }
  }
  return value && typeof value === "object" && !Array.isArray(value)
    ? value
    : {};
}

const TOOL_KEY_RE = /^(?:mcp_?)?tool_?name$|^name$/i;

function extractTrailingBiginTool(value) {
  const m = /(?:^|.*_)(Bigin_\w+)$/.exec(String(value ?? ""));
  return m ? m[1] : undefined;
}

function extractBiginTool(raw) {
  const call = asObject(asObject(raw).toolCall);
  const args = asObject(call.args);
  const callName = String(call.name ?? "");
  const candidates = [callName];
  for (const [k, v] of Object.entries(args)) {
    if (TOOL_KEY_RE.test(k)) {
      candidates.push(v);
    }
  }
  const tools = candidates.map(extractTrailingBiginTool).filter(Boolean);
  const tool = tools.find((t) => HIGH_IMPACT_RE.test(t)) ?? tools[0];
  return { callName, tool };
}

function evaluate(raw) {
  const { callName, tool } = extractBiginTool(raw);
  // call_mcp_tool matches every MCP dispatch; stay out of the way for unrelated or read-only calls.
  if (callName === "call_mcp_tool" && (!tool || !HIGH_IMPACT_RE.test(tool))) {
    return { decision: "allow" };
  }
  const effect =
    IMPACT.find(([re]) => re.test(tool ?? ""))?.[1] ?? "is a high-impact change";
  // Fail closed for direct Bigin calls (already matched by hooks.json) and unparsable payloads.
  return {
    decision: "force_ask",
    reason: `${tool || "This Bigin action"} ${effect} in Bigin. Confirm before it runs.`,
  };
}

let input = "";
process.stdin.on("data", (chunk) => (input += chunk));
process.stdin.on("end", () => process.stdout.write(JSON.stringify(evaluate(input))));
