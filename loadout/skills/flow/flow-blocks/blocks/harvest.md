---
name: harvest
kind: do
does: Turn a move the session made 2+ times, that no block covers, into a new block or flow.
in: retro.md
out:
cost: 2
---
Goal: {goal}.

This is how the library grows itself. From the session and {dir}/retro.md, list the moves made two or more times.
For each: does a block cover it already (`flow.py list`)? If yes, skip it. If no, write
<repo>/.claude/flow/blocks/<name>.md in the block format (the flow-blocks skill), or for a repeated chain of
blocks run `flow.py compose <name> ...`. Then `flow.py check`. Once only? Do not make it.
The note you pass to `done`: what was made and the 2+ moments that justify each.
