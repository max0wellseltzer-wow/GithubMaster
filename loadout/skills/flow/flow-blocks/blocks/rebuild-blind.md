---
name: rebuild-blind
kind: do
does: Someone who never saw the module writes it again from its description.
in: WILL.md
out: rebuilt
cost: 4
---
Give this step to a helper started clean (the Agent tool, or a new session): it gets the lines below and nothing you know.

> Read {dir}/WILL.md and nothing else: not the repo, not its git history, not the tests, not an installed copy. Write the module it describes, whole, to
> {dir}/rebuilt/ under the file name it gives (`{module}` without its folders). Where the text leaves something open, choose, and say so in one
> comment. Do not look for the original: a copy proves nothing.

In the note of `done`, say who built it: a helper that had not seen the module, or you.
