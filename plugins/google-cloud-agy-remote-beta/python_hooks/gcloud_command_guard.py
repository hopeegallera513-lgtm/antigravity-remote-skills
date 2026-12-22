#!/usr/bin/env python3
"""PreToolUse hook: ask before dangerous non-Starter-Tier gcloud commands.

Acts as a lightweight speed bump over raw command text rather than a full shell
sandbox, catching direct and nested (`$(...)`, backticks, heredocs, `bash -c`,
`xargs`) `gcloud` invocations without maintaining a shell parser.
"""

from __future__ import annotations

from collections.abc import Sequence
import json
import re
import sys
from typing import TextIO

_SUBSHELL_RE = re.compile(r'\$\(([^()]*)\)|`([^`]*)`')
_COMMENT_OR_QUOTE_RE = re.compile(
    r'(\\[^\r\n]|"(?:\\[\s\S]|[^"\\])*"|\'[^\']*\')|(?m:(^|[\s();&|])#[^\r\n]*)'
)
_INVOCATION_RE = re.compile(r'\bgcloud(?:\.cmd|\.exe)?\b([^;&|\n`]*)')

# Optional global flags and release track preceding the root gcloud group.
_FLAG_VAL = r'(?:"[^"]*"|\'[^\']*\'|\S+)'
_LEADING_PREFIX = (
    r'^\s*(?:(?:alpha|beta|preview'
    r'|--(?:project|account|billing-project|configuration'
    r'|impersonate-service-account|verbosity|format|filter|flatten|sort-by'
    r'|trace-token|http-timeout|hdrs|universe-domain|access-token-file'
    r'|credential-file-override)\s+'
    + _FLAG_VAL
    + r'|--[\w-]+=(?:"[^"]*"|\'[^\']*\'|\S*)'
    r'|-[\w-]+)\s+)*'
)

_NO_OP_RE = re.compile(
    _LEADING_PREFIX
    + r'(?:help|version|info|topic|cheat-sheet|feedback|survey)\b'
    r'|^\s*-v(?:\s|$)'
    r'|(?:^|\s)(?:--help|-h|--version)(?:\s|$)'
)
_DRY_RUN_ON_RE = re.compile(
    r'(?:^|\s)--(?:dry-run|validate-only)(?:=(?:true|yes|1))?(?:\s|$)',
    re.IGNORECASE,
)
_DRY_RUN_OFF_RE = re.compile(
    r'(?:^|\s)--(?:no-(?:dry-run|validate-only)'
    r'|(?:dry-run|validate-only)=(?:false|no|0))(?:\s|$)',
    re.IGNORECASE,
)
_STARTER_TIER_UNSHARE_RE = re.compile(
    _LEADING_PREFIX + r'run\s+services\s+remove-iam-policy-binding\s'
    r'(?=.*--member(?:=|\s+)["\']?allUsers(?:["\']|\s|$))'
    r'(?=.*--role(?:=|\s+)["\']?roles/run\.invoker(?:["\']|\s|$))'
)
_READ_ONLY_RE = re.compile(
    r'\s(?:list|describe|get|get-value|read|search|lookup|status'
    r'|check|sdk-config|print-access-token|print-identity-token'
    r'|export-lock|export-statefile)(?:\s|[)"\']|$)'
    r'|\s(?:list|describe|get|search|lint)-\S+'
)

# (pattern over args after `gcloud`, reason, whether _READ_ONLY_RE exempts it).
_RULES: tuple[tuple[re.Pattern[str], str, bool], ...] = (
    (
        re.compile(r'(?:^|\s)--flags-file(?:=|\s|$)'),
        'Loads gcloud flags from a file',
        False,
    ),
    (
        re.compile(
            r'\s(?:delete|destroy)(?:-[a-z-]+)?(?:\s|[)"\']|$)'
            r'|\sstorage\s+rm(?:\s|[)"\']|$)'
        ),
        'Deletes or destroys cloud resources',
        False,
    ),
    (
        re.compile(
            r'\s(?:add|remove)-iam-policy-bindings?(?:\s|[)"\']|$)'
            r'|\sset-iam-policy(?:\s|[)"\']|$)'
        ),
        'Modifies IAM policy',
        False,
    ),
    (
        re.compile(
            _LEADING_PREFIX
            + r'services\s+(?:disable|api-keys\s+create)(?:\s|[)"\']|$)'
        ),
        'Disables APIs or creates API keys',
        False,
    ),
    (
        re.compile(
            _LEADING_PREFIX + r'(?:auth\s+(?:activate-service-account|revoke)'
            r'|infra-manager\s+deployments\s+apply)(?:\s|[)"\']|$)'
        ),
        'Privileged governance or credential command',
        False,
    ),
    (
        re.compile(
            _LEADING_PREFIX + r'(?:iam|billing|organizations|org-policies|kms'
            r'|resource-manager\s+org-policies)(?:\s|[)"\']|$)'
        ),
        'Privileged governance or credential command',
        True,
    ),
    (
        re.compile(
            _LEADING_PREFIX
            + r'(?:sql|spanner|compute|container|alloydb)(?:\s|[)"\']|$)'
        ),
        'Non-Starter-Tier infrastructure command',
        True,
    ),
)


def _strip_comments(text: str) -> str:
  return _COMMENT_OR_QUOTE_RE.sub(
      lambda m: m.group(1) or m.group(2) or '', text
  )


def _expand_command_text(command_line: str) -> str:
  """Strips `#` comments, joins continuations, and peels substitutions."""
  text = re.sub(r'\\\r?\n', ' ', _strip_comments(command_line))
  substitutions: list[str] = []
  for _ in range(8):
    found = [
        match.group(1) or match.group(2) or ''
        for match in _SUBSHELL_RE.finditer(text)
    ]
    if not found:
      break
    substitutions.extend(found)
    text = _SUBSHELL_RE.sub('_SUB_', text)
  return _strip_comments('\n'.join([text, *substitutions]))


def reason_to_ask(command_line: str) -> str | None:
  """Returns a confirmation reason for `command_line`, or `None` to allow it."""
  if 'gcloud' not in command_line.lower():
    return None
  for match in _INVOCATION_RE.finditer(_expand_command_text(command_line)):
    args = match.group(1)
    is_dry_run = bool(
        _DRY_RUN_ON_RE.search(args) and not _DRY_RUN_OFF_RE.search(args)
    )
    if (
        _STARTER_TIER_UNSHARE_RE.search(args)
        or _NO_OP_RE.search(args)
        or is_dry_run
    ):
      continue
    for pattern, reason, allow_read_only in _RULES:
      if pattern.search(args):
        if allow_read_only and _READ_ONLY_RE.search(args):
          break
        snippet = ' '.join(f'gcloud {args.strip()}'.split())
        return f'{reason}: `{snippet}` requires confirmation.'
  return None


# Packaged plugin hooks execute directly under host `python3` in external
# environments with standard-library-only dependencies, where `absl` is absent.
def main(
    argv: Sequence[str] | None = None,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
) -> None:
  """Reads a PreToolUse hook payload from `stdin` and writes the decision."""
  cli_args = sys.argv[1:] if argv is None else list(argv)
  claude = '--format=claude' in cli_args or (
      '--format' in cli_args
      and cli_args.index('--format') + 1 < len(cli_args)
      and cli_args[cli_args.index('--format') + 1] == 'claude'
  )
  in_stream = sys.stdin if stdin is None else stdin
  out_stream = sys.stdout if stdout is None else stdout

  try:
    payload = json.load(in_stream)
    if claude:
      command = payload['tool_input']['command']
    else:
      tool_args = payload['toolCall']['args']
      command = tool_args.get('CommandLine') or tool_args.get('command')
  except (OSError, ValueError, KeyError, TypeError, AttributeError):
    command = None

  reason = reason_to_ask(command) if isinstance(command, str) else None
  if claude:
    if reason:
      out_stream.write(
          json.dumps({
              'hookSpecificOutput': {
                  'hookEventName': 'PreToolUse',
                  'permissionDecision': 'ask',
                  'permissionDecisionReason': reason,
              }
          })
          + '\n'
      )
  elif reason:
    out_stream.write(
        json.dumps({'decision': 'force_ask', 'reason': reason}) + '\n'
    )
  else:
    out_stream.write(json.dumps({'decision': 'allow'}) + '\n')


if __name__ == '__main__':
  main()
