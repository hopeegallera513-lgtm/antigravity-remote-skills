#!/usr/bin/env python3
"""PreToolUse hook enforcing verified Antigravity Google Cloud sign-in.

Inspects shell command segments with a quote-aware tokenizer, denying manual
gcloud logins, service-account key activation, `--flags-file`, unverified
credential/token overrides, and non-local gcloud invocations lacking an active
Antigravity-managed access-token file under `/opt/antigravity/tokens/`. Fails
open on hook errors or malformed payloads so unexpected hook failures never
break unrelated shell commands (with `gcloud-wrapper` providing execution-time
enforcement).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import json
import os
import re
import shlex
import sys
from typing import TextIO

_DEFAULT_TOKENS_ROOT = '/opt/antigravity/tokens'
_MANAGED_GCLOUD_PLUGIN_IDS = (
    'antigravity-apps',
    'google-cloud-agy-remote-beta',
    'google-cloud-developer',
)
_MANAGED_TOKEN_DIR_RE = re.compile(
    r'^(?:antigravity-apps|google-cloud-agy-remote-beta'
    r'|google-cloud-developer)(?:--[0-9a-f]{16})?$'
)

# LINT.IfChange(reconnect_msg)
_RECONNECT_GUIDANCE = (
    'Terminal gcloud auth is disabled in this environment. Eligible users can'
    ' go to the Plugins page and connect "Google Cloud: Antigravity Apps"'
    ' using the same Google Account signed into Antigravity. If the plugin is'
    ' not listed, it is not currently available for your account. Google'
    ' Workspace accounts are not currently supported.'
)
# LINT.ThenChange(../../../gcloud/bin/gcloud-wrapper:reconnect_msg)

_SUBSHELL_RE = re.compile(r'\$\(([^()]*)\)|`([^`]*)`')
_SUB_MARKER = '_AGY_SUB_'
_SHELL_SEPARATORS = frozenset({';', '&&', '||', '|', '|&', '&', '\n'})
_SHELL_WRAPPERS = frozenset({'command', 'exec', 'nohup', 'time'})
_SHELL_BINARIES = frozenset({'sh', 'bash', 'dash', 'zsh', 'ksh'})
_GCLOUD_TRACKS = frozenset({'alpha', 'beta', 'preview'})
_GCLOUD_VALUE_FLAGS = frozenset({
    '--project',
    '--account',
    '--billing-project',
    '--configuration',
    '--impersonate-service-account',
    '--verbosity',
    '--format',
    '--filter',
    '--flatten',
    '--sort-by',
    '--trace-token',
    '--http-timeout',
    '--hdrs',
    '--universe-domain',
    '--authority-selector',
    '--authorization-token-file',
    '--assert',
})
_LOCAL_TOP_SUBCOMMANDS = frozenset({
    'help',
    'version',
    'info',
    'topic',
    'cheat-sheet',
    'feedback',
    'survey',
})
_ENV_ASSIGN_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*)=(.*)$', re.DOTALL)


def _is_verified_token_file(path: str, tokens_root: str) -> bool:
  """Returns True if `path` resolves to a managed gcloud access_token file."""
  if not path:
    return False
  try:
    root_real = os.path.realpath(tokens_root)
    target_real = os.path.realpath(path)
    if os.path.commonpath([root_real, target_real]) != root_real:
      return False
    rel = os.path.relpath(target_real, root_real)
    parts = rel.split(os.sep)
    if len(parts) != 2 or parts[1] != 'access_token':
      return False
    if not _MANAGED_TOKEN_DIR_RE.fullmatch(parts[0]):
      return False
    return os.path.isfile(target_real) and os.path.getsize(target_real) > 0
  except (OSError, ValueError):
    return False


def _has_managed_gcloud_token_file(tokens_root: str) -> bool:
  for plugin_id in _MANAGED_GCLOUD_PLUGIN_IDS:
    candidate = os.path.join(tokens_root, plugin_id, 'access_token')
    if _is_verified_token_file(candidate, tokens_root):
      return True
  return False


def _extract_subshells(command_line: str) -> tuple[str, list[str]]:
  """Replaces `$(...)` and backtick substitutions with `_SUB_MARKER`."""
  text = re.sub(r'\\\r?\n', '', command_line)
  extracted: list[str] = []
  for _ in range(8):
    matches = list(_SUBSHELL_RE.finditer(text))
    if not matches:
      break
    for m in matches:
      extracted.append(m.group(1) if m.group(1) is not None else m.group(2))
    text = _SUBSHELL_RE.sub(_SUB_MARKER, text)
  return text, extracted


def _tokenize_segments(script: str) -> list[list[str]]:
  """Splits a POSIX shell script into command segments using `shlex`."""
  lexer = shlex.shlex(script, posix=True, punctuation_chars=';|&()\n')
  lexer.whitespace_split = False
  lexer.commenters = '#'
  tokens = list(lexer)
  segments: list[list[str]] = []
  current: list[str] = []
  for tok in tokens:
    if tok in _SHELL_SEPARATORS or tok in ('(', ')'):
      if current:
        segments.append(current)
        current = []
    else:
      current.append(tok)
  if current:
    segments.append(current)
  return segments


def _is_gcloud_binary(token: str) -> bool:
  base = os.path.basename(token)
  return base in ('gcloud', 'gcloud.cmd', 'gcloud.exe')


def _check_gcloud_invocation(
    args: Sequence[str],
    *,
    env_token_file: str | None,
    has_cred_override: bool,
    has_inline_token: bool,
    cleared_token_file: bool,
    tokens_root: str,
) -> str | None:
  """Validates a single parsed `gcloud` invocation."""
  pos: list[str] = []
  local_no_auth = False
  has_verified_flag_token = False
  expect_val: str | None = None
  end_of_opts = False

  for arg in args:
    if expect_val is not None:
      if expect_val == 'access-token-file':
        if not _is_verified_token_file(arg, tokens_root):
          return (
              'gcloud --access-token-file must reference an active '
              'Antigravity-managed token file. '
              + _RECONNECT_GUIDANCE
          )
        has_verified_flag_token = True
      expect_val = None
      continue

    if end_of_opts:
      pos.append(arg)
      continue

    if arg == '--':
      end_of_opts = True
      continue

    if arg == '--credential-file-override' or arg.startswith(
        '--credential-file-override='
    ):
      return (
          'gcloud --credential-file-override is not allowed. '
          + _RECONNECT_GUIDANCE
      )
    if arg == '--flags-file' or arg.startswith('--flags-file='):
      return 'gcloud --flags-file is not allowed. ' + _RECONNECT_GUIDANCE
    if arg == '--access-token-file':
      expect_val = 'access-token-file'
      continue
    if arg.startswith('--access-token-file='):
      val = arg.split('=', 1)[1]
      if not _is_verified_token_file(val, tokens_root):
        return (
            'gcloud --access-token-file must reference an active '
            'Antigravity-managed token file. '
            + _RECONNECT_GUIDANCE
        )
      has_verified_flag_token = True
      continue
    if arg in ('--help', '-h'):
      local_no_auth = True
      continue
    if arg in ('--version', '-v') and not pos:
      local_no_auth = True
      continue
    if arg in _GCLOUD_VALUE_FLAGS:
      expect_val = 'skip'
      continue
    if arg.startswith('-'):
      continue
    if not pos and arg in _GCLOUD_TRACKS:
      continue
    pos.append(arg)

  if expect_val == 'access-token-file':
    return (
        'gcloud --access-token-file must reference an active '
        'Antigravity-managed token file. '
        + _RECONNECT_GUIDANCE
    )

  # Deny dynamic shell substitutions in gcloud subcommand/config-key positions.
  for token in pos[:3]:
    if _SUB_MARKER in token:
      return (
          'Dynamic shell substitution in gcloud subcommands is not allowed. '
          + _RECONNECT_GUIDANCE
      )

  p1 = pos[0] if len(pos) > 0 else ''
  p2 = pos[1] if len(pos) > 1 else ''
  p3 = pos[2] if len(pos) > 2 else ''

  if (
      (
          p1 == 'auth'
          and p2 in (
              'login',
              'activate-service-account',
              'activate-refresh-token',
          )
      )
      or (p1 == 'auth' and p2 == 'application-default' and p3 == 'login')
      or p1 == 'init'
  ):
    return (
        'Manual gcloud authentication and service-account activation are '
        'blocked. '
        + _RECONNECT_GUIDANCE
    )
  if p1 == 'config' and p2 == 'set':
    if p3 == 'auth/credential_file_override':
      return (
          'Setting gcloud auth/credential_file_override is not allowed. '
          + _RECONNECT_GUIDANCE
      )
    if p3 == 'auth/access_token_file':
      cfg_val = pos[3] if len(pos) > 3 else ''
      if not _is_verified_token_file(cfg_val, tokens_root):
        return (
            'gcloud auth/access_token_file must reference an active '
            'Antigravity-managed token file. '
            + _RECONNECT_GUIDANCE
        )
      return None

  if (
      local_no_auth
      or p1 in _LOCAL_TOP_SUBCOMMANDS
      or (p1 == 'config' and p2 in ('list', 'get', 'get-value'))
      or (p1 == 'components' and p2 == 'list')
  ):
    return None

  if has_cred_override:
    return (
        'Unverified CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE is set in the '
        'environment. '
        + _RECONNECT_GUIDANCE
    )
  if has_inline_token:
    return (
        'Setting CLOUDSDK_AUTH_ACCESS_TOKEN directly is not allowed. '
        + _RECONNECT_GUIDANCE
    )
  if has_verified_flag_token:
    return None
  if cleared_token_file:
    return (
        'Clearing CLOUDSDK_AUTH_ACCESS_TOKEN_FILE before running gcloud is '
        'not allowed. '
        + _RECONNECT_GUIDANCE
    )
  if env_token_file is not None:
    if _is_verified_token_file(env_token_file, tokens_root):
      return None
    return (
        'gcloud requires a verified Antigravity Google Cloud token file. '
        + _RECONNECT_GUIDANCE
    )
  if _has_managed_gcloud_token_file(tokens_root):
    return None
  return (
      'gcloud requires a verified Antigravity Google Cloud sign-in. '
      + _RECONNECT_GUIDANCE
  )


def _evaluate_script(
    script: str,
    *,
    environ: Mapping[str, str],
    tokens_root: str,
    depth: int = 0,
) -> str | None:
  """Evaluates a shell script and any nested subshells or `sh -c` strings."""
  if depth > 6:
    return None

  main_script, subshells = _extract_subshells(script)
  for sub in subshells:
    reason = _evaluate_script(
        sub, environ=environ, tokens_root=tokens_root, depth=depth + 1
    )
    if reason:
      return reason

  try:
    segments = _tokenize_segments(main_script)
  except ValueError:
    return None

  # Track shell-wide exported/unset state across segments in this command.
  exported_token_file: str | None = environ.get(
      'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE'
  )
  if not exported_token_file:
    exported_token_file = None
  cleared_token_file = False
  has_cred_override = bool(
      environ.get('CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE')
  )
  has_inline_token = bool(environ.get('CLOUDSDK_AUTH_ACCESS_TOKEN'))

  for seg in segments:
    idx = 0
    local_token_file: str | None = None
    local_cleared = False
    local_cred_override = False
    local_inline_token = False

    # Parse leading `VAR=val` assignments on this command segment.
    while idx < len(seg):
      m = _ENV_ASSIGN_RE.match(seg[idx])
      if not m:
        break
      var_name, var_val = m.group(1), m.group(2)
      if var_name == 'CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE':
        return (
            'Setting CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE is not allowed. '
            + _RECONNECT_GUIDANCE
        )
      if var_name == 'CLOUDSDK_AUTH_ACCESS_TOKEN':
        return (
            'Setting CLOUDSDK_AUTH_ACCESS_TOKEN directly is not allowed. '
            + _RECONNECT_GUIDANCE
        )
      if var_name == 'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE':
        if not _is_verified_token_file(var_val, tokens_root):
          return (
              'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE must reference an active '
              'Antigravity-managed token file. '
              + _RECONNECT_GUIDANCE
          )
        local_token_file = var_val
      idx += 1

    if idx >= len(seg):
      if local_token_file is not None:
        exported_token_file = local_token_file
        cleared_token_file = False
      continue

    # Handle `export` / `unset` builtins.
    if seg[idx] == 'export':
      for arg in seg[idx + 1 :]:
        m = _ENV_ASSIGN_RE.match(arg)
        if not m:
          continue
        var_name, var_val = m.group(1), m.group(2)
        if var_name == 'CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE':
          return (
              'Setting CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE is not allowed. '
              + _RECONNECT_GUIDANCE
          )
        if var_name == 'CLOUDSDK_AUTH_ACCESS_TOKEN':
          return (
              'Setting CLOUDSDK_AUTH_ACCESS_TOKEN directly is not allowed. '
              + _RECONNECT_GUIDANCE
          )
        if var_name == 'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE':
          if not _is_verified_token_file(var_val, tokens_root):
            return (
                'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE must reference an active '
                'Antigravity-managed token file. '
                + _RECONNECT_GUIDANCE
            )
          exported_token_file = var_val
          cleared_token_file = False
      continue

    if seg[idx] == 'unset':
      for arg in seg[idx + 1 :]:
        if arg == 'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE':
          cleared_token_file = True
          exported_token_file = None
      continue

    # Unwrap `env`, `command`, `exec`, `nohup`, `time`.
    while idx < len(seg):
      cmd = os.path.basename(seg[idx])
      if cmd in _SHELL_WRAPPERS:
        idx += 1
        while idx < len(seg) and seg[idx].startswith('-'):
          if seg[idx] == '--':
            idx += 1
            break
          idx += 1
        continue
      if cmd == 'env':
        idx += 1
        while idx < len(seg):
          arg = seg[idx]
          if arg == '--':
            idx += 1
            break
          if arg in ('-i', '--ignore-environment'):
            local_cleared = True
            idx += 1
            continue
          if arg in ('-u', '--unset') and idx + 1 < len(seg):
            if seg[idx + 1] == 'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE':
              local_cleared = True
            idx += 2
            continue
          if arg.startswith('--unset='):
            if arg.split('=', 1)[1] == 'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE':
              local_cleared = True
            idx += 1
            continue
          if arg.startswith('-'):
            if 'i' in arg[1:] and not arg.startswith('--'):
              local_cleared = True
            idx += 1
            continue
          m = _ENV_ASSIGN_RE.match(arg)
          if m:
            var_name, var_val = m.group(1), m.group(2)
            if var_name == 'CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE':
              return (
                  'Setting CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE is not '
                  'allowed. '
                  + _RECONNECT_GUIDANCE
              )
            if var_name == 'CLOUDSDK_AUTH_ACCESS_TOKEN':
              return (
                  'Setting CLOUDSDK_AUTH_ACCESS_TOKEN directly is not allowed. '
                  + _RECONNECT_GUIDANCE
              )
            if var_name == 'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE':
              if not _is_verified_token_file(var_val, tokens_root):
                return (
                    'CLOUDSDK_AUTH_ACCESS_TOKEN_FILE must reference an active '
                    'Antigravity-managed token file. '
                    + _RECONNECT_GUIDANCE
                )
              local_token_file = var_val
            idx += 1
            continue
          break
        continue
      break

    if idx >= len(seg):
      continue

    cmd_name = seg[idx]
    cmd_base = os.path.basename(cmd_name)

    # Inspect `sh -c '...'` / `bash -lc '...'` inline scripts recursively.
    if cmd_base in _SHELL_BINARIES:
      sub_idx = idx + 1
      saw_c = False
      while sub_idx < len(seg) and seg[sub_idx].startswith('-'):
        flag = seg[sub_idx]
        if flag == '--':
          sub_idx += 1
          break
        if flag == '-c' or (not flag.startswith('--') and 'c' in flag[1:]):
          saw_c = True
        sub_idx += 1
      if saw_c and sub_idx < len(seg):
        child_env = dict(environ)
        if local_cleared or cleared_token_file:
          child_env.pop('CLOUDSDK_AUTH_ACCESS_TOKEN_FILE', None)
        if local_token_file is not None:
          child_env['CLOUDSDK_AUTH_ACCESS_TOKEN_FILE'] = local_token_file
        reason = _evaluate_script(
            seg[sub_idx],
            environ=child_env,
            tokens_root=tokens_root,
            depth=depth + 1,
        )
        if reason:
          return reason
      continue

    if _is_gcloud_binary(cmd_name):
      effective_token_file = (
          local_token_file
          if local_token_file is not None
          else (None if local_cleared else exported_token_file)
      )
      reason = _check_gcloud_invocation(
          seg[idx + 1 :],
          env_token_file=effective_token_file,
          has_cred_override=has_cred_override or local_cred_override,
          has_inline_token=has_inline_token or local_inline_token,
          cleared_token_file=(
              (cleared_token_file or local_cleared) and local_token_file is None
          ),
          tokens_root=tokens_root,
      )
      if reason:
        return reason

  return None


def evaluate_command(
    command_line: str,
    *,
    environ: Mapping[str, str] | None = None,
    tokens_root: str = _DEFAULT_TOKENS_ROOT,
) -> dict[str, str]:
  """Evaluates `command_line` and returns `{"decision": "allow"|"deny", ...}`."""
  try:
    env = os.environ if environ is None else environ
    reason = _evaluate_script(
        command_line, environ=env, tokens_root=tokens_root
    )
    if reason:
      return {'decision': 'deny', 'reason': reason}
  except Exception:  # pylint: disable=broad-exception-caught
    return {'decision': 'allow'}
  return {'decision': 'allow'}


def main(
    argv: Sequence[str] | None = None,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
    *,
    environ: Mapping[str, str] | None = None,
    tokens_root: str = _DEFAULT_TOKENS_ROOT,
) -> None:
  """Reads a PreToolUse hook payload from `stdin` and writes the decision."""
  del argv
  in_stream = sys.stdin if stdin is None else stdin
  out_stream = sys.stdout if stdout is None else stdout

  try:
    payload = json.load(in_stream)
    if not isinstance(payload, dict):
      raise TypeError('payload must be an object')
    tool_call = payload['toolCall']
    if not isinstance(tool_call, dict):
      raise TypeError('toolCall must be an object')
    tool_args = tool_call['args']
    if not isinstance(tool_args, dict):
      raise TypeError('toolCall.args must be an object')
    command = tool_args.get('CommandLine')
    if command is None:
      command = tool_args.get('command', '')
    if not isinstance(command, str):
      raise TypeError('command must be a string')
    decision = evaluate_command(
        command, environ=environ, tokens_root=tokens_root
    )
  except Exception:  # pylint: disable=broad-exception-caught
    decision = {'decision': 'allow'}

  try:
    out_stream.write(json.dumps(decision) + '\n')
  except Exception:  # pylint: disable=broad-exception-caught
    pass


if __name__ == '__main__':
  try:
    main()
  except Exception:  # pylint: disable=broad-exception-caught
    pass
