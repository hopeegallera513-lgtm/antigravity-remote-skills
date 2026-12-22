#!/usr/bin/env python3
"""SessionStart hook that injects plugin rules into Claude Code sessions.

Antigravity loads `rules/*.md` natively via `plugin.json`. Claude Code does not
have a native `rules/` plugin component, but injects plain-text stdout from
`SessionStart` hooks directly into the session context.
"""

from __future__ import annotations

import os
import re
import sys

_PRIMARY_RULE_FILE = 'system-instructions.md'
_FRONTMATTER_RE = re.compile(r'\A---\r?\n.*?\r?\n---\r?\n*', re.DOTALL)


def strip_frontmatter(content: str) -> str:
  """Strips leading YAML frontmatter from a markdown string."""
  return _FRONTMATTER_RE.sub('', content, count=1).strip()


def resolve_plugin_root(plugin_root: str | None = None) -> str:
  """Resolves the plugin root directory from env or script location.

  Args:
    plugin_root: Explicit plugin root directory. When `None` or empty, resolves
      from the `$CLAUDE_PLUGIN_ROOT` environment variable, falling back to the
      parent directory of `python_hooks/`.

  Returns:
    The resolved plugin root directory path.
  """
  if plugin_root:
    return plugin_root
  env_root = os.environ.get('CLAUDE_PLUGIN_ROOT')
  if env_root:
    return env_root
  return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_rules_context(plugin_root: str | None = None) -> str:
  """Loads and concatenates markdown rule bodies from the plugin.

  Reads `<plugin_root>/rules/*.md` (excluding `README*`), strips YAML
  frontmatter, and concatenates the bodies with `system-instructions.md` first.

  Args:
    plugin_root: Explicit plugin root directory. When `None`, resolved via
      `resolve_plugin_root()`.

  Returns:
    The concatenated rule bodies, or an empty string if no rules are found.
  """
  root = resolve_plugin_root(plugin_root)
  rules_dir = os.path.join(root, 'rules')
  if not os.path.isdir(rules_dir):
    return ''

  try:
    entries = [
        name
        for name in os.listdir(rules_dir)
        if name.endswith('.md') and not name.upper().startswith('README')
    ]
  except OSError:
    return ''

  ordered_names: list[str] = []
  if _PRIMARY_RULE_FILE in entries:
    ordered_names.append(_PRIMARY_RULE_FILE)
  ordered_names.extend(
      sorted(name for name in entries if name != _PRIMARY_RULE_FILE)
  )

  sections: list[str] = []
  for name in ordered_names:
    path = os.path.join(rules_dir, name)
    try:
      with open(path, 'r', encoding='utf-8') as f:
        body = strip_frontmatter(f.read())
      if body:
        sections.append(body)
    except OSError:
      continue

  return '\n\n'.join(sections)


def main() -> None:
  try:
    sys.stdin.read()
  except OSError:
    pass

  context = load_rules_context()
  if context:
    print(context)


if __name__ == '__main__':
  main()
