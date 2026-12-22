#!/usr/bin/env python3
"""Runs a plugin hook script in a subprocess and fails open if it fails.

Usage (from hooks.json):

    python3 ./python_hooks/run_hook.py ./python_hooks/<hook>.py [hook args]

A hook that exits non-zero can block every tool call it matches. That includes
a hook that can't be compiled or imported on the user's Python, crashes, or
hits an argparse error. This launcher runs the hook with the same interpreter,
stdin and arguments. If the hook exits 0, the launcher passes its stdout and
stderr through unchanged. Otherwise, it discards the hook's stdout, forwards
its stderr plus a warning, and exits 0 with no output. Both Antigravity and
Claude Code treat that as "no decision" for every hook event.

hooks.json appends `|| exit 0` to every command, so if `python3` is missing or
can't start this launcher (for example a stub that only offers to install
Python), the command also exits 0 with no output. Not covered: hook timeouts
(the harness kills the launcher too).

This file must run on any Python 3, so it avoids type annotations, f-strings
and other newer syntax.
"""

import os
import subprocess
import sys


def _write(stream, data):
  """Writes hook output bytes to `stream` without re-encoding them.

  Real stdio streams have a `.buffer`, so bytes go through unchanged even when
  the console encoding (e.g. cp1252 on Windows) can't encode them. Text-only
  streams such as `io.StringIO` get the bytes decoded as UTF-8.

  Args:
    stream: Text stream to write to.
    data: Bytes to write.
  """
  buffer = getattr(stream, 'buffer', None)
  if buffer is not None:
    stream.flush()
    buffer.write(data)
    buffer.flush()
  else:
    stream.write(data.decode('utf-8', 'replace'))


def _fail_open(hook_path, problem, stderr):
  """Logs a warning for a hook that could not run, and returns exit code 0."""
  message = (
      'Warning: plugin hook {} failed under Python {}.{} ({}) and was'
      ' skipped.\n'
  ).format(
      os.path.basename(hook_path) or '<none>',
      sys.version_info[0],
      sys.version_info[1],
      problem,
  )
  _write(stderr, message.encode('utf-8', 'replace'))
  return 0


def run(argv, stdin=None, stdout=None, stderr=None, python_command=None):
  """Runs the hook script at `argv[0]` and returns the exit code to use.

  Args:
    argv: Sequence of command-line tokens: the path to the hook script, followed
      by the arguments to pass to it.
    stdin: Binary stream with the hook input. Defaults to `sys.stdin.buffer`; if
      stdin is closed, the hook gets empty input.
    stdout: Text stream for hook output. Defaults to `sys.stdout`.
    stderr: Text stream for warnings and hook stderr. Defaults to `sys.stderr`.
    python_command: Sequence of command-line tokens that runs the Python script
      given as the next argument. Defaults to the current interpreter.

  Returns:
    The exit code to exit with. Always 0.
  """
  if stdin is None:
    stdin = getattr(sys.stdin, 'buffer', None)
  stdout = stdout if stdout is not None else sys.stdout
  stderr = stderr if stderr is not None else sys.stderr
  if python_command is None:
    python_command = [sys.executable or 'python3']
  if not argv:
    return _fail_open('', 'no hook script given', stderr)
  hook_path, hook_args = argv[0], list(argv[1:])
  if not os.path.isfile(hook_path):
    return _fail_open(hook_path, 'script not found', stderr)

  try:
    hook_input = stdin.read() if stdin is not None else b''
  except OSError:
    # An unreadable stdin is not the hook's fault; let it decide with no input.
    hook_input = b''
  try:
    process = subprocess.Popen(
        list(python_command) + [hook_path] + hook_args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    hook_stdout, hook_stderr = process.communicate(hook_input)
  except OSError as e:
    return _fail_open(hook_path, 'could not start: {}'.format(e), stderr)

  if hook_stderr:
    _write(stderr, hook_stderr)
  if process.returncode != 0:
    return _fail_open(
        hook_path, 'exit code {}'.format(process.returncode), stderr
    )
  _write(stdout, hook_stdout)
  return 0


def main():
  sys.exit(run(sys.argv[1:]))


if __name__ == '__main__':
  main()
