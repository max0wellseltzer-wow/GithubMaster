---
name: inventory
kind: check
does: List what is unused, untested or never played with, each line with the evidence that says so.
in: goal
out: inventory.md
cost: 2
---
Goal: {goal}.

List every item in scope (pieces, commands, hooks, files) that is unused, untested, or never run for real.
One line each: the item, which of the three, and the evidence (the search or command that showed it).
No evidence, no line. Write the list to {dir}/inventory.md, one item per line starting with `- [ ] `.
The note you pass to `done`: how many items, and how many of each kind.
