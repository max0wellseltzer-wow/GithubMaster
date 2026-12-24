---
name: walk-handoff
kind: decide
does: A clean copy walks the handoff: every done line is run where only the commits are.
in: HANDOFF.md
exits: pass, fail
run: works safe_handoff walk
cost: 0
---
The runner does this one. Exit pass: every check holds in a clean copy, and nothing the next session cannot see goes unsaid.
