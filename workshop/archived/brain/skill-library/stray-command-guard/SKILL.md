---
name: stray-command-guard
description: Check background shell commands for mistakes that hang: a stray cat, two stdin redirects, or a heredoc with a redirect. Use before running a long unattended command.
---

# stray-command-guard

1. Scan for `cat` with no file, and `<<` combined with `<`.
2. Prefer a written script with `< /dev/null`.
3. Put a `timeout` on anything that could wait on input.

Parents: This session's two hangs x windows-gotchas

Status: Method only: not yet tested on this project.
