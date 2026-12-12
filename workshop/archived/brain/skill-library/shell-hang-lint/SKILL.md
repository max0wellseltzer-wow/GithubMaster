---
name: shell-hang-lint
description: Scan a shell command or script for things that hang or misfire on this PC - a stray cat, two stdin redirects, unbounded waiting, bare check.bat. Use before an unattended or background command.
---

# shell-hang-lint

`python -I -B scripts/hang.py FILE`, or pipe the command in with `-`.

Parents: This session's two hangs x CLAUDE.md's machine facts

Status: Tool: its selftest passes; its usefulness here is not yet measured.
