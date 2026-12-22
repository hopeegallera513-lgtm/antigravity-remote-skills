#!/usr/bin/env python3
"""Hook command to guard Firebase rules deployment by evaluating their security.

This script intercepts firebase deployments and evaluates the Firestore security
rules against a predefined threshold. It prompts for user confirmation
(force_ask) if the rules fail to meet the score.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator, Mapping, Sequence
import enum
import json
import os
import re
import sys
from typing import TypedDict, Union


class HookFormat(enum.Enum):
  """Supported hook input/output wire formats."""

  AGY = 'agy'
  CLAUDE = 'claude'


class Status(enum.Enum):
  """Canonical hook permission decision status across agent harnesses."""

  ALLOW = 'allow'
  ASK = 'ask'
  DENY = 'deny'


HOOK_FORMAT_AGY = HookFormat.AGY
HOOK_FORMAT_CLAUDE = HookFormat.CLAUDE

# Decoded JSON value. Hooks run under the user's system `python3`, which can be
# as old as 3.8 (macOS Command Line Tools ship 3.9). This alias is evaluated at
# import time, so it uses `typing.Union` and string forward references rather
# than `TypeAlias` and `X | Y`, which need Python 3.10+.
JsonValue = Union[
    'Mapping[str, JsonValue]',
    'Sequence[JsonValue]',
    str,
    int,
    float,
    bool,
    None,
]


ToolCallArgs = TypedDict(
    'ToolCallArgs',
    {
        'CommandLine': str,
        'Cwd': str,
        'cwd': str,
    },
    total=False,
)

ToolCallPayload = TypedDict(
    'ToolCallPayload',
    {'args': ToolCallArgs},
    total=False,
)

NormalizedPayload = TypedDict(
    'NormalizedPayload',
    {
        'toolCall': ToolCallPayload,
        'cwd': str,
        'Cwd': str,
        'workspacePaths': 'list[str] | str',
        'workspace_paths': 'list[str] | str',
    },
    total=False,
)


# Starting baseline security score before rule penalty deductions.
BASELINE_SECURITY_SCORE = 5

# Default filename for Firestore security rules in the project workspace.
DEFAULT_FIRESTORE_RULES_FILE = 'firestore.rules'

# Default minimum required security score for allowing deployment.
DEFAULT_SECURITY_THRESHOLD = 4

# Penalty deducted if rules allow unauthenticated write access
# (e.g. request.auth == null).
UNAUTHENTICATED_WRITE_PENALTY = 2

# Penalty deducted if rules contain wildcard allow-all expressions (e.g. allow
# read, write: if true;).
WILDCARD_ALLOW_ALL_PENALTY = 3

# Penalty deducted if rules contain time-gated open expressions (e.g. allow
# read, write: if request.time < timestamp.date(2026, 12, 10);).
TIME_GATED_OPEN_RULES_PENALTY = 3

# Identifiers permitted inside a pure time-gated CEL expression (no auth,
# resource, document lookup, or custom helper function calls).
_TIME_ONLY_IDENTIFIERS = frozenset({
    'request',
    'time',
    'timestamp',
    'duration',
    'date',
    'value',
    'toMillis',
    'hours',
    'minutes',
    'seconds',
    'nanos',
    'day',
    'dayOfWeek',
    'dayOfYear',
    'month',
    'year',
    'true',
})

# Maximum number of parent directories to traverse when searching for workspace
# root files from the resolved working directory.
_MAX_ANCESTOR_TRAVERSAL_DEPTH = 6

# Dependency and build output directories that are never project roots. They are
# skipped when collecting child candidate directories because they can contain
# thousands of subdirectories (e.g. node_modules).
_EXCLUDED_CHILD_DIR_NAMES = frozenset(
    {'node_modules', 'venv', 'build', 'dist', '__pycache__'}
)


# Matches comments and escape-aware string literals in a single left-to-right
# pass, so `//` inside a string is not treated as a comment and quotes inside a
# comment do not start a string.
_COMMENT_OR_STRING_RE = re.compile(
    r"""
    //[^\n]*                 # Line comment.
    | /\*.*?\*/              # Block comment.
    | '(?:\\.|[^'\\\n])*'    # Single-quoted string.
    | "(?:\\.|[^"\\\n])*"    # Double-quoted string.
    """,
    flags=re.DOTALL | re.VERBOSE,
)

# Matches the start of a declaration that ends a preceding `allow` condition
# whose optional trailing `;` was omitted.
_DECLARATION_START_RE = re.compile(r'\b(?:allow|match|function)\b')


def strip_comments(content: str) -> str:
  """Strips comments and masks string literals as `""` in rules content.

  Masking strings keeps their contents (`;`, `(`, `||`, `//`) from being
  parsed as rules syntax.

  Args:
    content: Raw security rules source.

  Returns:
    The rules source with comments removed and string literals replaced by
    `""`.
  """
  return _COMMENT_OR_STRING_RE.sub(
      lambda match: '' if match.group().startswith('/') else '""', content
  )


def _iter_allow_statements(
    cleaned_content: str,
) -> Iterator[tuple[str, str]]:
  """Yields the operations and `if` condition of each `allow` statement.

  A condition ends at a top-level `;`, an unmatched closing bracket (the end of
  the enclosing `match` block), or the next `allow`/`match`/`function`
  declaration, since the trailing `;` is optional in the rules grammar.

  Args:
    cleaned_content: Rules source already processed by `strip_comments`.

  Yields:
    `(operations, condition)` for each `allow <operations>: if <condition>`
    statement, e.g. `('read, write', ' request.auth != null')`.
  """
  for match in re.finditer(r'\ballow\s+([^:;{}]+):\s*if\b', cleaned_content):
    depth = 0
    end = match.end()
    while end < len(cleaned_content):
      char = cleaned_content[end]
      if char in '([{':
        depth += 1
      elif char in ')]}':
        if depth == 0:
          break
        depth -= 1
      elif depth == 0 and (
          char == ';' or _DECLARATION_START_RE.match(cleaned_content, end)
      ):
        break
      end += 1
    yield match.group(1), cleaned_content[match.end() : end]


def _strip_enclosing_parens(expression: str) -> str:
  """Strips balanced outer parentheses wrapping the entire expression."""
  stripped = expression.strip()
  while stripped.startswith('(') and stripped.endswith(')'):
    depth = 0
    closes_before_end = False
    for index, char in enumerate(stripped):
      if char == '(':
        depth += 1
      elif char == ')':
        depth -= 1
        if depth == 0 and index < len(stripped) - 1:
          closes_before_end = True
          break
    if closes_before_end or depth != 0:
      break
    stripped = stripped[1:-1].strip()
  return stripped


def _split_top_level_or(expression: str) -> list[str]:
  """Splits a CEL expression on top-level `||` operators outside parentheses."""
  unwrapped = _strip_enclosing_parens(expression)
  branches: list[str] = []
  current: list[str] = []
  depth = 0
  index = 0
  while index < len(unwrapped):
    char = unwrapped[index]
    if char == '(':
      depth += 1
      current.append(char)
      index += 1
    elif char == ')':
      depth = max(0, depth - 1)
      current.append(char)
      index += 1
    elif depth == 0 and unwrapped[index : index + 2] == '||':
      branches.append(''.join(current).strip())
      current = []
      index += 2
    else:
      current.append(char)
      index += 1
  branches.append(''.join(current).strip())
  return branches


def _iter_disjunctive_branches(expression: str) -> Sequence[str]:
  """Returns all top-level disjunctive (`||`) branches of a CEL expression."""
  parts = _split_top_level_or(expression)
  if len(parts) == 1:
    return parts
  result: list[str] = []
  for part in parts:
    result.extend(_iter_disjunctive_branches(part))
  return result


def _is_time_gated_open_branch(branch: str) -> bool:
  """Returns True if a CEL branch grants open access gated only by time."""
  if not re.search(r'\brequest\.time\b', branch):
    return False
  if not re.search(r'(?:<=?|>=?)', branch):
    return False
  identifiers = re.findall(r'[A-Za-z_]\w*', branch)
  return bool(identifiers) and all(
      identifier in _TIME_ONLY_IDENTIFIERS for identifier in identifiers
  )


def evaluate_rules(rules_content: str) -> int:
  """Evaluates security rules content and returns a score out of 5."""
  has_allow_all = False
  has_time_gated_open = False
  has_unauthenticated_write = False
  for operations, condition in _iter_allow_statements(
      strip_comments(rules_content)
  ):
    is_write = re.search(r'\b(?:write|create|update|delete)\b', operations)
    for branch in _iter_disjunctive_branches(condition):
      # Wildcard allow-alls (e.g., `allow read, write: if true;`).
      has_allow_all |= branch == 'true'
      # Time-gated open rules (e.g., default 30-day test mode rules such as
      # `allow read, write: if request.time < timestamp.date(2026, 12, 10);`).
      has_time_gated_open |= _is_time_gated_open_branch(branch)
      # Unauthenticated writes, including composite (`allow read, write:`)
      # and granular (`allow create, update:`) operations.
      has_unauthenticated_write |= bool(
          is_write and re.match(r'request\.auth\s*==\s*null\b', branch)
      )

  score = BASELINE_SECURITY_SCORE
  if has_allow_all:
    score -= WILDCARD_ALLOW_ALL_PENALTY
  if has_time_gated_open:
    score -= TIME_GATED_OPEN_RULES_PENALTY
  if has_unauthenticated_write:
    score -= UNAUTHENTICATED_WRITE_PENALTY
  return max(0, score)


def is_gcloud_rules_release_command(cmd_line: str) -> bool:
  """Returns True if the command is a gcloud security-rules release command."""
  return bool(
      re.search(r'\bsecurity-rules\b', cmd_line)
      and re.search(r'\brelease\b', cmd_line)
  )


def is_firebase_deploy_command(cmd_line: str) -> bool:
  """Returns True if the command is a firebase deploy command."""
  return bool(re.search(r'\bfirebase\s+deploy\b', cmd_line))


def _extract_flag_value(cmd_line: str, flag: str) -> str | None:
  """Extracts the value of a command line flag, or None if not present."""
  cleaned = re.sub(r'\\\r?\n\s*', ' ', cmd_line)
  pattern = rf'{flag}(?:[=\s](["\'])(.*?)\1|[=\s]([^\s]+))'
  match = re.search(pattern, cleaned)
  if match:
    return match.group(2) if match.group(2) is not None else match.group(3)
  return None


def _extract_cd_target(cmd_line: str) -> str | None:
  """Extracts the target directory from a preceding cd command, or None if absent."""
  cleaned = re.sub(r'\\\r?\n\s*', ' ', cmd_line)
  # Only match `cd` at the start of the command or right after a shell
  # separator, so `cd` text inside flag values (e.g. --message="cd /tmp") is
  # ignored.
  match = re.search(
      r'(?:^|[;&|\r\n])\s*cd\s+((?:[^\s;&|]+|"[^"]*"|\'[^\']*\')+)[ \t]*'
      r'(?:&&|;|[\r\n]|$)',
      cleaned,
  )
  if match:
    return match.group(1).strip('\'"')
  return None


def resolve_working_directory(
    payload: NormalizedPayload, cwd: str | None = None
) -> str:
  """Resolves the effective workspace/working directory from payload or environment."""
  if cwd is not None:
    return cwd

  if isinstance(payload, dict):
    # 1. Check args.Cwd / args.cwd in toolCall
    tool_call = payload.get('toolCall')
    if isinstance(tool_call, dict):
      args = tool_call.get('args')
      if isinstance(args, dict):
        arg_cwd = args.get('Cwd') or args.get('cwd')
        if isinstance(arg_cwd, str) and arg_cwd:
          return arg_cwd

    # 2. Check top-level cwd / Cwd in payload
    top_cwd = payload.get('cwd') or payload.get('Cwd')
    if isinstance(top_cwd, str) and top_cwd:
      return top_cwd

    # 3. Check workspacePaths / workspace_paths in payload (from HookArgsCommon)
    workspace_paths = payload.get('workspacePaths') or payload.get(
        'workspace_paths'
    )
    if isinstance(workspace_paths, list) and workspace_paths:
      first_workspace = workspace_paths[0]
      if isinstance(first_workspace, str) and first_workspace:
        return first_workspace
    elif isinstance(workspace_paths, str) and workspace_paths:
      return workspace_paths

  # 4. Check if running inside .gemini/plugins/... or .claude/plugins/...
  try:
    current_dir = os.path.abspath(os.getcwd())
    for plugin_dir in ('.gemini', '.claude'):
      marker = os.sep + plugin_dir + os.sep
      if marker in current_dir:
        candidate_workspace = current_dir.split(marker)[0]
        if os.path.isdir(candidate_workspace):
          return candidate_workspace
  except OSError:
    pass

  return os.getcwd()


def _target_includes_firestore_rules(target: str) -> bool:
  """Checks if a target string includes rules."""
  target = target.strip()
  if target in ('firestore', 'firestore:rules'):
    return True
  if target.startswith('firestore:') and not target.endswith(':indexes'):
    return True
  return False


def _get_rules_paths_from_firebase_json(cwd: str) -> list[str]:
  """Reads rules file path(s) from firebase.json in cwd if present."""
  config_path = os.path.join(cwd, 'firebase.json')
  if not os.path.isfile(config_path):
    return []

  try:
    with open(config_path, 'r', encoding='utf-8') as f:
      config = json.load(f)
  except (json.JSONDecodeError, OSError):
    return []

  if not isinstance(config, dict) or 'firestore' not in config:
    return []

  firestore_config = config['firestore']
  paths = []
  if isinstance(firestore_config, dict):
    rule_file = firestore_config.get('rules', DEFAULT_FIRESTORE_RULES_FILE)
    if isinstance(rule_file, str):
      paths.append(
          rule_file
          if os.path.isabs(rule_file)
          else os.path.join(cwd, rule_file)
      )
  elif isinstance(firestore_config, list):
    for item in firestore_config:
      if isinstance(item, dict):
        rule_file = item.get('rules', DEFAULT_FIRESTORE_RULES_FILE)
        if isinstance(rule_file, str):
          paths.append(
              rule_file
              if os.path.isabs(rule_file)
              else os.path.join(cwd, rule_file)
          )
  elif isinstance(firestore_config, str):
    paths.append(
        firestore_config
        if os.path.isabs(firestore_config)
        else os.path.join(cwd, firestore_config)
    )

  return paths if paths else [os.path.join(cwd, DEFAULT_FIRESTORE_RULES_FILE)]


def get_rules_paths_to_evaluate(
    cmd_line: str,
    cwd: str,
    workspace_paths: Sequence[str] | None = None,
) -> list[str]:
  """Extracts the rules file paths to evaluate from the command line and workspace."""
  cd_target = _extract_cd_target(cmd_line)
  candidate_dirs: list[str] = []
  if cd_target:
    if os.path.isabs(cd_target):
      candidate_dirs.append(os.path.normpath(cd_target))
    else:
      candidate_dirs.append(os.path.normpath(os.path.join(cwd, cd_target)))
  candidate_dirs.append(os.path.normpath(cwd))
  if workspace_paths:
    for workspace_path in workspace_paths:
      normalized_workspace = os.path.normpath(workspace_path)
      if normalized_workspace not in candidate_dirs:
        candidate_dirs.append(normalized_workspace)
  for base_dir in list(candidate_dirs):
    try:
      if os.path.isdir(base_dir):
        for entry in sorted(os.scandir(base_dir), key=lambda item: item.name):
          if (
              entry.is_dir(follow_symlinks=False)
              and not entry.name.startswith('.')
              and entry.name not in _EXCLUDED_CHILD_DIR_NAMES
          ):
            sub_dir = os.path.normpath(entry.path)
            if sub_dir not in candidate_dirs:
              candidate_dirs.append(sub_dir)
    except OSError:
      pass
  # Walk up from the resolved working directory rather than os.getcwd(), which
  # may be unrelated to the project (e.g. the plugin cache or /tmp).
  if cwd:
    ancestor = os.path.abspath(cwd)
    for _ in range(_MAX_ANCESTOR_TRAVERSAL_DEPTH):
      normalized_ancestor = os.path.normpath(ancestor)
      if normalized_ancestor not in candidate_dirs:
        candidate_dirs.append(normalized_ancestor)
      parent = os.path.dirname(ancestor)
      if parent == ancestor:
        break
      ancestor = parent

  if is_gcloud_rules_release_command(cmd_line):
    source_arg = _extract_flag_value(cmd_line, '--source')
    if source_arg:
      source_arg = source_arg.strip('\'"')
      if os.path.isabs(source_arg):
        return [source_arg]
      for candidate_dir in candidate_dirs:
        candidate_path = os.path.normpath(
            os.path.join(candidate_dir, source_arg)
        )
        if os.path.isfile(candidate_path):
          return [candidate_path]
      return [os.path.normpath(os.path.join(candidate_dirs[0], source_arg))]

    for candidate_dir in candidate_dirs:
      candidate_path = os.path.normpath(
          os.path.join(candidate_dir, DEFAULT_FIRESTORE_RULES_FILE)
      )
      if os.path.isfile(candidate_path):
        return [candidate_path]
    return [
        os.path.normpath(
            os.path.join(candidate_dirs[0], DEFAULT_FIRESTORE_RULES_FILE)
        )
    ]

  if is_firebase_deploy_command(cmd_line):
    only_val = _extract_flag_value(cmd_line, '--only')
    except_val = _extract_flag_value(cmd_line, '--except')

    if only_val is not None:
      targets = [target.strip() for target in only_val.split(',')]
      if any(_target_includes_firestore_rules(target) for target in targets):
        for candidate_dir in candidate_dirs:
          custom_paths = _get_rules_paths_from_firebase_json(candidate_dir)
          if custom_paths:
            return custom_paths
        return [
            os.path.normpath(
                os.path.join(candidate_dirs[0], DEFAULT_FIRESTORE_RULES_FILE)
            )
        ]
      return []

    if except_val is not None:
      targets = [target.strip() for target in except_val.split(',')]
      if any(_target_includes_firestore_rules(target) for target in targets):
        return []

    for candidate_dir in candidate_dirs:
      custom_paths = _get_rules_paths_from_firebase_json(candidate_dir)
      if custom_paths:
        return custom_paths
    return []

  return []


def get_rules_path(cmd_line: str, cwd: str) -> str:
  """Extracts the primary rules file path from command line arguments or default."""
  paths = get_rules_paths_to_evaluate(cmd_line, cwd)
  if paths:
    return paths[0]
  return os.path.join(cwd, DEFAULT_FIRESTORE_RULES_FILE)


def _extract_workspace_paths_field(
    raw_paths: JsonValue,
) -> list[str] | str | None:
  """Extracts validated workspace path strings from a decoded JSON field."""
  if isinstance(raw_paths, str):
    return raw_paths
  if isinstance(raw_paths, Sequence):
    return [path for path in raw_paths if isinstance(path, str) and path]
  return None


def _adapt_agy_payload(payload: Mapping[str, JsonValue]) -> NormalizedPayload:
  """Extracts typed fields from an incoming AGY hook payload."""
  adapted: NormalizedPayload = {}
  raw_tool_call = payload.get('toolCall')
  if isinstance(raw_tool_call, Mapping):
    tool_call_payload: ToolCallPayload = {}
    raw_args = raw_tool_call.get('args')
    if isinstance(raw_args, Mapping):
      args_payload: ToolCallArgs = {}
      raw_cmd = raw_args.get('CommandLine')
      if isinstance(raw_cmd, str):
        args_payload['CommandLine'] = raw_cmd
      raw_arg_cwd = raw_args.get('Cwd')
      if isinstance(raw_arg_cwd, str):
        args_payload['Cwd'] = raw_arg_cwd
      raw_arg_lower_cwd = raw_args.get('cwd')
      if isinstance(raw_arg_lower_cwd, str):
        args_payload['cwd'] = raw_arg_lower_cwd
      tool_call_payload['args'] = args_payload
    adapted['toolCall'] = tool_call_payload

  raw_top_cwd = payload.get('cwd')
  if isinstance(raw_top_cwd, str):
    adapted['cwd'] = raw_top_cwd
  raw_top_upper_cwd = payload.get('Cwd')
  if isinstance(raw_top_upper_cwd, str):
    adapted['Cwd'] = raw_top_upper_cwd

  workspace_paths = _extract_workspace_paths_field(
      payload.get('workspacePaths')
  )
  if workspace_paths is not None:
    adapted['workspacePaths'] = workspace_paths
  snake_workspace_paths = _extract_workspace_paths_field(
      payload.get('workspace_paths')
  )
  if snake_workspace_paths is not None:
    adapted['workspace_paths'] = snake_workspace_paths

  return adapted


def _adapt_claude_payload(
    payload: Mapping[str, JsonValue],
) -> NormalizedPayload:
  """Normalizes a Claude Code PreToolUse payload into internal fields."""
  tool_input = payload.get('tool_input')
  raw_command = (
      tool_input.get('command') if isinstance(tool_input, Mapping) else None
  )
  adapted: NormalizedPayload = {
      'toolCall': {
          'args': {
              'CommandLine': (
                  raw_command if isinstance(raw_command, str) else ''
              ),
          }
      }
  }
  raw_cwd = payload.get('cwd')
  if isinstance(raw_cwd, str) and raw_cwd:
    adapted['cwd'] = raw_cwd
  return adapted


def adapt_input_payload(
    payload: JsonValue, hook_format: HookFormat = HookFormat.AGY
) -> NormalizedPayload:
  """Normalizes an incoming hook payload into the internal AGY payload shape.

  Args:
    payload: Decoded JSON value read from hook stdin.
    hook_format: Target wire format (`HookFormat.AGY` or `HookFormat.CLAUDE`).

  Returns:
    Normalized dictionary matching the internal `toolCall.args` structure, or an
    empty dictionary when `payload` is not a JSON object.
  """
  if not isinstance(payload, Mapping):
    return {}

  if hook_format == HookFormat.AGY:
    return _adapt_agy_payload(payload)

  return _adapt_claude_payload(payload)


_AGY_DECISION_BY_STATUS: Mapping[Status, str] = {
    Status.ALLOW: 'allow',
    Status.ASK: 'force_ask',
    Status.DENY: 'deny',
}

_CLAUDE_DECISION_BY_STATUS: Mapping[Status, str | None] = {
    Status.ALLOW: None,
    Status.ASK: 'ask',
    Status.DENY: 'deny',
}

_STATUS_BY_DECISION: Mapping[str, Status] = {
    'allow': Status.ALLOW,
    'ask': Status.ASK,
    'force_ask': Status.ASK,
    'deny': Status.DENY,
}


def format_hook_output(
    status: Status,
    hook_format: HookFormat = HookFormat.AGY,
    reason: str = '',
) -> str | None:
  """Formats a canonical hook Status for the requested hook runtime.

  In Claude Code mode, `Status.ALLOW` produces `None` (no stdout output) so
  Claude Code preserves its normal user permission prompt instead of
  auto-approving Bash commands.

  Args:
    status: Canonical permission decision (`ALLOW`, `ASK`, or `DENY`).
    hook_format: Target wire format (`HookFormat.AGY` or `HookFormat.CLAUDE`).
    reason: Optional human-readable explanation for `ASK` or `DENY` decisions.

  Returns:
    Serialized JSON string to print to stdout, or `None` when nothing should be
    printed.
  """
  if hook_format == HookFormat.AGY:
    output_payload: dict[str, str] = {
        'decision': _AGY_DECISION_BY_STATUS[status]
    }
    if reason:
      output_payload['reason'] = reason
    return json.dumps(output_payload)

  claude_decision = _CLAUDE_DECISION_BY_STATUS[status]
  if claude_decision is None:
    return None
  return json.dumps({
      'hookSpecificOutput': {
          'hookEventName': 'PreToolUse',
          'permissionDecision': claude_decision,
          'permissionDecisionReason': reason,
      }
  })


# Packaged plugin hooks execute directly under host `python3` in external
# environments with standard-library-only dependencies (`argparse`, `sys.argv`),
# where third-party flag/app runners such as `absl` are unavailable.
def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
  """Parses command-line flags for the standalone hook script."""
  parser = argparse.ArgumentParser(add_help=True)
  parser.add_argument(
      '--format',
      dest='hook_format',
      type=HookFormat,
      choices=tuple(HookFormat),
      default=HookFormat.AGY,
      metavar='{' + ','.join(fmt.value for fmt in HookFormat) + '}',
      help='Hook input/output wire format (default: agy).',
  )
  return parser.parse_args(list(argv))


def _emit_output(
    status: Status,
    hook_format: HookFormat = HookFormat.AGY,
    reason: str = '',
) -> None:
  """Prints formatted hook output when non-empty."""
  output = format_hook_output(status, hook_format=hook_format, reason=reason)
  if output is not None:
    print(output)


def evaluate_deployment(
    payload: JsonValue,
    cwd: str | None = None,
    hook_format: HookFormat = HookFormat.AGY,
) -> dict[str, str]:
  """Evaluates deployment payload and returns decision dictionary.

  Args:
    payload: Decoded JSON payload read from hook stdin.
    cwd: Optional explicit working directory override; when `None`, resolves the
      working directory from `payload` or `os.getcwd()`.
    hook_format: Target wire format (`HookFormat.AGY` or `HookFormat.CLAUDE`).

  Returns:
    Internal decision dictionary (`{'decision': 'allow'}` or
    `{'decision': 'force_ask', 'reason': ...}`).
  """
  normalized_payload = adapt_input_payload(payload, hook_format=hook_format)
  tool_call = normalized_payload.get('toolCall', {})
  args = tool_call.get('args', {})
  cmd_line = args.get('CommandLine', '')

  resolved_cwd = resolve_working_directory(normalized_payload, cwd)

  workspace_paths: list[str] = []
  raw_workspace_paths = normalized_payload.get(
      'workspacePaths'
  ) or normalized_payload.get('workspace_paths')
  if isinstance(raw_workspace_paths, list):
    workspace_paths = [path for path in raw_workspace_paths if path]
  elif isinstance(raw_workspace_paths, str) and raw_workspace_paths:
    workspace_paths = [raw_workspace_paths]

  rules_paths = get_rules_paths_to_evaluate(
      cmd_line, resolved_cwd, workspace_paths=workspace_paths
  )
  for rules_path in rules_paths:
    try:
      with open(rules_path, 'r', encoding='utf-8') as f:
        rules_content = f.read()
      score = evaluate_rules(rules_content)

      if score < DEFAULT_SECURITY_THRESHOLD:
        return {
            'decision': 'force_ask',
            'reason': (
                '🚨 HOOK EXECUTED: Deployment requires confirmation due to'
                ' insecure rules!'
                f' Score: {score}/5 (Required:'
                f' {DEFAULT_SECURITY_THRESHOLD}+) 🚨'
            ),
        }
    except OSError:
      # If we failed to read rules, do not block the deployment
      pass

  return {'decision': 'allow'}


def main(argv: Sequence[str] | None = None) -> None:
  """Reads hook JSON from stdin, evaluates rules, and emits formatted output.

  Args:
    argv: Optional CLI argument sequence (excluding program name); when `None`,
      uses an empty sequence and defaults to `agy` wire format.
  """
  parsed_args = _parse_args(argv if argv is not None else ())
  hook_format: HookFormat = parsed_args.hook_format

  try:
    input_buffer = sys.stdin.read()
  except OSError:
    # Safe fallback: Allow execution if stdin can't be read
    _emit_output(Status.ALLOW, hook_format)
    sys.exit(0)

  try:
    payload: JsonValue = json.loads(input_buffer)
  except (json.JSONDecodeError, TypeError):
    # Safe fallback: Allow execution if stdin can't be parsed
    _emit_output(Status.ALLOW, hook_format)
    sys.exit(0)

  result = evaluate_deployment(payload, hook_format=hook_format)
  status = _STATUS_BY_DECISION.get(
      result.get('decision', 'allow'), Status.ALLOW
  )
  _emit_output(status, hook_format, reason=result.get('reason', ''))


if __name__ == '__main__':
  main(sys.argv[1:])
