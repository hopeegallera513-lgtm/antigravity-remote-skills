#!/usr/bin/env python3
"""PreToolUse hook warning before a Maps server key loses its IP restriction.

In Starter Tier projects, prompts (`force_ask` / `ask`) before `gcloud services
api-keys update` clears `--allowed-ips` (without `--append`) or sets it to a
wildcard on a Maps server key (required only when deploying a backend to Cloud
Run, which has no static outbound IP).

Threat model & limitations: acts as a best-effort confirmation speed bump
against accidental agent or user mistakes over raw shell text, not a security
boundary against adversarial obfuscation. Standard projects, failed `gcloud`
lookups, malformed stdin, non-`gcloud` API calls, nested sub-interpreters (such
as `bash -c`), chained `gcloud config set project` state changes,
client-restriction flag switches without `--allowed-ips`, and unresolved shell
expansions (such as `--allowed-ips="${TRUSTED_IPS}"`) intentionally fail open
(`allow`).
"""

from __future__ import annotations

# Packaged plugin hooks run under host `python3` (which can be as old as Python
# 3.8/3.9 on external machines) with standard-library-only dependencies, where
# internal runners such as `absl` are unavailable.
import argparse
from collections.abc import Mapping, Sequence
import enum
import json
import re
import shlex
import subprocess
import sys
from typing import Union


class HookFormat(enum.Enum):
  """Supported hook input/output wire formats."""

  AGY = 'agy'
  CLAUDE = 'claude'


class Status(enum.Enum):
  """Canonical hook permission decision status across agent harnesses."""

  ALLOW = 'allow'
  ASK = 'ask'
  DENY = 'deny'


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

# Evaluated at import time under the user's system `python3`, so this uses
# `typing.Union` and string forward references instead of 3.10+ `TypeAlias`/`|`.
JsonValue = Union[
    'Mapping[str, JsonValue]',
    'Sequence[JsonValue]',
    str,
    int,
    float,
    bool,
    None,
]

# APIs of the Maps Platform Demo API Server Key.
GMP_SERVER_APIS = frozenset({
    'addressvalidation.googleapis.com',
    'aerialview.googleapis.com',
    'airquality.googleapis.com',
    'areainsights.googleapis.com',
    'directions-backend.googleapis.com',
    'distance-matrix-backend.googleapis.com',
    'elevation-backend.googleapis.com',
    'geocoding-backend.googleapis.com',
    'geolocation.googleapis.com',
    'isochrones.googleapis.com',
    'mapstools.googleapis.com',
    'places-backend.googleapis.com',
    'places.googleapis.com',
    'pollen.googleapis.com',
    'roads.googleapis.com',
    'routes.googleapis.com',
    'solar.googleapis.com',
    'static-maps-backend.googleapis.com',
    'street-view-image-backend.googleapis.com',
    'tile.googleapis.com',
    'timezone-backend.googleapis.com',
    'weather.googleapis.com',
})

_HELP_OR_VERSION_FLAGS = frozenset({'--help', '-h', '--version', '-v'})
_WILDCARD_IPS = frozenset({'0.0.0.0/0', '::/0', '*'})
_STARTER_TIER_TAG = 'google/system:managedBy/GCP-SaaS'
_PROJECT_RE = re.compile(r'[a-z0-9][a-z0-9.:-]*')
_KEY_NAME_RE = re.compile(r'projects/([^/]+)/locations/[^/]+/keys/[^/]+')
_SERVICE_TARGET_RE = re.compile(r'service=([^,]*)')
_GCLOUD_TIMEOUT_SECONDS = 8

_WARNING_REASON = (
    '⚠️ This command removes IP restrictions from your Maps Server Key'
    ' (backend-only, not the browser Client Key), letting anyone with this key'
    " use your project's quota.\n"
    '- Approve only for a Cloud Run backend (no static outbound IP on Starter'
    ' Tier) when the key stays server-side and scoped with --api-target.\n'
    '- Deny for local development (use --append --allowed-ips instead).'
)

# `shlex.split` tokenizes a single command, so normalize and split shell syntax
# outside quotes/escapes that `shlex` does not handle like bash:
# 1. `_split_substitutions`: peels unescaped `$(...)` command substitutions
#    (outside `'...'`, including nested quotes and `$(...)` inside `"..."`) into
#    separate command scripts while substituting `${_SUB}` in the outer command.
# 2. `_SHELL_CLEANUP_RE` (single pass): preserves `'...'` verbatim, folds
#    `\<newline>` continuations inside `"..."` and unquoted text (`shlex` turns
#    them into literal `\n`), strips `#` comments after whitespace or `; & | ()`
#    (`shlex` `comments=True` truncates mid-word `#` like `--set-env-vars=^##^`,
#    while `comments=False` fails on apostrophes inside comments), and spaces
#    out unquoted `()` subshell parens so `(gcloud ...)` detaches cleanly.
# 3. `_COMMAND_CHUNK_RE`: splits chained/multi-line commands on unquoted `;`,
#    `&`, `|`, and newlines without splitting quoted values (`"Maps & Cloud"`).
_QUOTED_PATTERN = r'"(?:\\[\s\S]|[^"\\])*"|\'[^\']*\''
_DOUBLE_QUOTE_ESCAPE_RE = re.compile(r'\\(\r?\n|[\s\S])')
_SHELL_CLEANUP_RE = re.compile(
    rf'{_QUOTED_PATTERN}|\\(?:\r?\n|[\s\S])|(?<![^\s;&|()])#[^\r\n]*|[()]'
)
_COMMAND_CHUNK_RE = re.compile(rf'(?:{_QUOTED_PATTERN}|\\[\s\S]|[^;&|\r\n])+')
_ENV_ASSIGNMENT_RE = re.compile(r'([A-Za-z_][A-Za-z0-9_]*)=(.*)', re.DOTALL)
_COMMENT_PREFIX_CHARS = frozenset(' \t\r\n;&|()')
_MAX_SUBSTITUTION_DEPTH = 16
_COMMAND_PREFIX_WORDS = frozenset({
    '!',
    '{',
    'command',
    'do',
    'elif',
    'else',
    'exec',
    'if',
    'nohup',
    'then',
    'time',
    'until',
    'while',
})


def _split_substitutions(
    text: str,
    start: int = 0,
    in_subshell: bool = False,
    depth: int = 0,
) -> tuple[str, list[str], int]:
  """Replaces `$(...)` with `${_SUB}` and extracts inner command scripts.

  Args:
    text: Raw shell command string being scanned.
    start: Index in `text` where scanning begins.
    in_subshell: Whether scanning inside an open `$(` awaiting its matching `)`.
    depth: Current `$(...)` nesting depth, bounded by `_MAX_SUBSTITUTION_DEPTH`.

  Returns:
    A `(rewritten, extracted, next_index)` tuple containing the current command
    level with `$(...)` spans replaced by `${_SUB}`, extracted inner command
    strings in encounter order, and the index immediately after the scanned
    region.
  """
  out: list[str] = []
  extracted: list[str] = []
  paren_depth = 1 if in_subshell else 0
  in_single = False
  in_double = False
  at_word_start = True
  i = start
  while i < len(text):
    ch = text[i]
    if in_single:
      out.append(ch)
      if ch == "'":
        in_single = False
      i += 1
    elif ch == '\\':
      if text.startswith(('\\\n', '\\\r\n'), i):
        eol = 3 if text.startswith('\\\r\n', i) else 2
        out.append(text[i : i + eol])
        i += eol
      else:
        out.append(text[i : i + 2])
        at_word_start = False
        i += 2
    elif text.startswith('$$', i):
      out.append('$$')
      at_word_start = False
      i += 2
    elif depth < _MAX_SUBSTITUTION_DEPTH and text.startswith('$(', i):
      inner, inner_subs, next_i = _split_substitutions(
          text, i + 2, in_subshell=True, depth=depth + 1
      )
      out.append('${_SUB}')
      extracted.append(inner)
      extracted.extend(inner_subs)
      at_word_start = False
      i = next_i
    elif in_double:
      out.append(ch)
      if ch == '"':
        in_double = False
      i += 1
    elif ch == "'":
      in_single = True
      at_word_start = False
      out.append(ch)
      i += 1
    elif ch == '"':
      in_double = True
      at_word_start = False
      out.append(ch)
      i += 1
    elif ch == '#' and at_word_start:
      newline = text.find('\n', i)
      end = len(text) if newline == -1 else newline
      out.append(text[i:end])
      i = end
    elif in_subshell and ch == '(':
      paren_depth += 1
      at_word_start = True
      out.append(ch)
      i += 1
    elif in_subshell and ch == ')':
      paren_depth -= 1
      if paren_depth == 0:
        return ''.join(out), extracted, i + 1
      at_word_start = True
      out.append(ch)
      i += 1
    else:
      at_word_start = ch in _COMMENT_PREFIX_CHARS
      out.append(ch)
      i += 1
  return ''.join(out), extracted, len(text)


def _clean_shell_match(match: re.Match[str]) -> str:
  """Normalizes one matched shell token for `_SHELL_CLEANUP_RE.sub`."""
  token = match[0]
  if token.startswith('#') or token in ('\\\n', '\\\r\n'):
    return ''
  if token in ('(', ')'):
    return ' '
  if token.startswith('"') and '\\' in token:
    return _DOUBLE_QUOTE_ESCAPE_RE.sub(
        lambda m: '' if m[1] in ('\n', '\r\n') else m[0], token
    )
  return token


def _strip_command_prefixes(
    words: Sequence[str],
) -> tuple[list[str], str | None]:
  """Strips leading shell keywords, `env`, and `VAR=val` assignments.

  Args:
    words: Tokenized words of a single shell command chunk.

  Returns:
    A `(remaining_words, env_project)` tuple where `remaining_words` starts at
    the invoked command (if any) and `env_project` holds any active inline
    `CLOUDSDK_CORE_PROJECT` value, reset to `None` when cleared by `env` (`-`,
    `-i`, `--ignore-environment`, `-u`, or `--unset`).
  """
  env_project: str | None = None
  in_env_opts = False
  idx = 0
  while idx < len(words):
    word = words[idx]
    if word == 'env' or word.endswith('/env'):
      in_env_opts = True
      idx += 1
    elif in_env_opts and word.startswith('-'):
      idx += 1
      if word == '--':
        in_env_opts = False
      elif word in ('-', '--ignore-environment'):
        env_project = None
      elif word == '--unset' and idx < len(words):
        if words[idx] == 'CLOUDSDK_CORE_PROJECT':
          env_project = None
        idx += 1
      elif word.startswith('--unset='):
        if word.partition('=')[2] == 'CLOUDSDK_CORE_PROJECT':
          env_project = None
      elif word == '--chdir' and idx < len(words):
        idx += 1
      elif not word.startswith('--'):
        opts = word[1:]
        for pos, flag in enumerate(opts):
          if flag == 'i':
            env_project = None
          elif flag == 'u':
            rest = opts[pos + 1 :]
            if rest:
              if rest == 'CLOUDSDK_CORE_PROJECT':
                env_project = None
            elif idx < len(words):
              if words[idx] == 'CLOUDSDK_CORE_PROJECT':
                env_project = None
              idx += 1
            break
          elif flag == 'C':
            if not opts[pos + 1 :] and idx < len(words):
              idx += 1
            break
    elif word in _COMMAND_PREFIX_WORDS:
      in_env_opts = False
      idx += 1
      if (
          word in ('command', 'time')
          and idx < len(words)
          and words[idx] == '-p'
      ):
        idx += 1
      if (
          word in ('command', 'exec', 'nohup', 'time')
          and idx < len(words)
          and words[idx] == '--'
      ):
        idx += 1
    elif env_match := _ENV_ASSIGNMENT_RE.fullmatch(word):
      if env_match[1] == 'CLOUDSDK_CORE_PROJECT':
        env_project = env_match[2]
      idx += 1
    else:
      break
  return list(words[idx:]), env_project


def find_gcloud_commands(cmd_line: str) -> list[list[str]]:
  """Returns the arguments that follow `gcloud` in each command of `cmd_line`.

  Inspects both top-level commands and `$(...)` command substitutions, and
  prepends any active inline `CLOUDSDK_CORE_PROJECT=` assignment as
  `--project=<value>` so explicit `--project` flags on `gcloud` still take
  precedence.

  Args:
    cmd_line: Raw shell command string from the hook payload.

  Returns:
    Argument lists (excluding the `gcloud` binary token) for each detected
    `gcloud` invocation.
  """
  outer, substitutions, _ = _split_substitutions(cmd_line)
  commands: list[list[str]] = []
  for segment in (outer, *substitutions):
    script = _SHELL_CLEANUP_RE.sub(_clean_shell_match, segment)
    for chunk in _COMMAND_CHUNK_RE.findall(script):
      try:
        words = shlex.split(chunk)
      except ValueError:
        words = [
            word.replace('"', '').replace("'", '') for word in chunk.split()
        ]
      words, env_project = _strip_command_prefixes(words)
      if words and (words[0] == 'gcloud' or words[0].endswith('/gcloud')):
        gcloud_args = words[1:]
        if env_project is not None:
          gcloud_args = [f'--project={env_project}', *gcloud_args]
        commands.append(gcloud_args)
  return commands


def _is_api_keys_update(args: Sequence[str]) -> bool:
  """Returns True if `args` invokes `gcloud services api-keys update`."""
  words = [arg for arg in args if not arg.startswith('-')]
  if 'services' not in words:
    return False
  services_idx = words.index('services')
  if 'help' in words[:services_idx]:
    return False
  # Single-pass iterator so `'update'` must follow `'api-keys'` in order.
  rest = iter(words[services_idx + 1 :])
  return 'api-keys' in rest and 'update' in rest


def _flag_values(args: Sequence[str], flag: str) -> list[str]:
  """Returns the value of each `--flag=value` or `--flag value` in args."""
  prefix = f'{flag}='
  values: list[str] = []
  for index, arg in enumerate(args):
    if arg.startswith(prefix):
      values.append(arg[len(prefix) :])
    elif arg == flag:
      value = args[index + 1] if index + 1 < len(args) else ''
      values.append('' if value.startswith('-') else value)
  return values


def _command_project(args: Sequence[str]) -> str | None:
  """Returns the literal project ID/number for `args`, or None for default.

  Args:
    args: Arguments following `gcloud` for a single command invocation.

  Returns:
    Literal project ID or number from the key resource name or `--project` flag,
    or `None` when unset or an unresolved shell expansion.
  """
  key_candidates = [arg for arg in args if not arg.startswith('-')]
  key_candidates.extend(_flag_values(args, '--key'))
  for candidate in reversed(key_candidates):
    if (match := _KEY_NAME_RE.fullmatch(candidate)) and _PROJECT_RE.fullmatch(
        match[1]
    ):
      return match[1]
  projects = _flag_values(args, '--project')
  return (
      projects[-1] if projects and _PROJECT_RE.fullmatch(projects[-1]) else None
  )


def _targets_maybe_maps_server_api(args: Sequence[str]) -> bool:
  """Returns True if `--api-target` flags may include a Maps server API."""
  target_flags = _flag_values(args, '--api-target')
  if not target_flags:
    return True
  services: list[str] = []
  for target in target_flags:
    if '$' in target or '`' in target:
      return True
    services.extend(
        cleaned
        for service in _SERVICE_TARGET_RE.findall(target.lower())
        if (cleaned := service.strip().rstrip('.'))
    )
  return not services or any(service in GMP_SERVER_APIS for service in services)


def _removes_ip_restriction(args: Sequence[str]) -> bool:
  """Returns True if `gcloud` args clear or wildcard a Maps server key's IPs."""
  if any(
      arg in _HELP_OR_VERSION_FLAGS or arg.startswith('--help=') for arg in args
  ):
    return False
  if not _is_api_keys_update(args):
    return False
  ip_flags = _flag_values(args, '--allowed-ips')
  if not ip_flags:
    return False
  ips = {ip.strip() for ip in ip_flags[-1].split(',') if ip.strip()}
  has_append = '--append' in args and '--no-append' not in args
  if ips & _WILDCARD_IPS:
    return has_append or _targets_maybe_maps_server_api(args)
  return not ips and not has_append and _targets_maybe_maps_server_api(args)


def _run_gcloud(args: Sequence[str]) -> str:
  """Returns the output of a gcloud command, or '' if the command fails."""
  try:
    completed = subprocess.run(
        ['gcloud', *args, '--quiet'],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=_GCLOUD_TIMEOUT_SECONDS,
        check=False,
    )
  except (OSError, subprocess.SubprocessError, ValueError):
    return ''
  return completed.stdout if completed.returncode == 0 else ''


def is_starter_tier(project: str | None) -> bool:
  """Returns True if a project has the Starter Tier effective tag.

  Args:
    project: GCP project ID or number; when `None` or empty, queries the active
      `gcloud config get project` default.

  Returns:
    True if the project carries `_STARTER_TIER_TAG`, or False otherwise.
  """
  if not project:
    project = _run_gcloud(['config', 'get', 'project']).strip()
  if not _PROJECT_RE.fullmatch(project):
    return False
  tags = _run_gcloud([
      'resource-manager',
      'tags',
      'bindings',
      'list',
      f'--parent=//cloudresourcemanager.googleapis.com/projects/{project}',
      '--effective',
      '--format=value(namespacedTagValue)',
  ])
  return _STARTER_TIER_TAG in tags.splitlines()


def _extract_command(payload: JsonValue, hook_format: HookFormat) -> str:
  """Extracts the shell command string from a hook stdin payload."""
  if not isinstance(payload, Mapping):
    return ''
  if hook_format == HookFormat.CLAUDE:
    tool_input = payload.get('tool_input')
    command = (
        tool_input.get('command') if isinstance(tool_input, Mapping) else None
    )
    return command if isinstance(command, str) else ''
  tool_call = payload.get('toolCall')
  args = tool_call.get('args') if isinstance(tool_call, Mapping) else None
  if not isinstance(args, Mapping):
    return ''
  for key in ('CommandLine', 'command'):
    if isinstance(command := args.get(key), str) and command:
      return command
  return ''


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


def process_payload(
    payload: JsonValue,
    hook_format: HookFormat = HookFormat.AGY,
) -> tuple[Status, str]:
  """Evaluates a PreToolUse payload for Maps server key IP-removal updates.

  Args:
    payload: Decoded JSON payload read from hook stdin.
    hook_format: Input wire format (`HookFormat.AGY` or `HookFormat.CLAUDE`).

  Returns:
    Tuple of `(status, reason)` with `Status.ASK` and a warning message when a
    command removes IP restrictions on a Starter Tier Maps server key, or
    `(Status.ALLOW, '')` otherwise.
  """
  cmd_line = _extract_command(payload, hook_format)
  if not cmd_line:
    return Status.ALLOW, ''
  tier_by_project: dict[str | None, bool] = {}
  for args in find_gcloud_commands(cmd_line):
    if not _removes_ip_restriction(args):
      continue
    project = _command_project(args)
    starter_tier = tier_by_project.get(project)
    if starter_tier is None:
      starter_tier = is_starter_tier(project)
      tier_by_project[project] = starter_tier
    if starter_tier:
      return Status.ASK, _WARNING_REASON
  return Status.ALLOW, ''


def main(argv: Sequence[str] | None = None) -> None:
  """Reads hook JSON from stdin, checks API key updates, and prints output.

  Args:
    argv: Optional CLI arguments (excluding program name); when `None`, uses an
      empty sequence and defaults to `agy` wire format.
  """
  parser = argparse.ArgumentParser()
  parser.add_argument(
      '--format',
      dest='hook_format',
      type=HookFormat,
      choices=tuple(HookFormat),
      default=HookFormat.AGY,
  )
  parsed_argv = list(argv) if argv is not None else []
  hook_format: HookFormat = parser.parse_args(parsed_argv).hook_format
  try:
    payload: JsonValue = json.loads(sys.stdin.read())
  except (OSError, ValueError, TypeError):
    payload = None
  status, reason = process_payload(payload, hook_format=hook_format)
  output = format_hook_output(status, hook_format=hook_format, reason=reason)
  if output is not None:
    print(output)


if __name__ == '__main__':
  main(sys.argv[1:])
