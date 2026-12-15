---
name: retire
kind: decide
does: Keep or retire a piece by three witnesses: wired, proven, pays over time. Retire only when all three say no.
in: goal
out: retire.md
exits: keep, retire
cost: 2
---
Goal: {goal}. The piece: the one named by `piece=` in the step line.

Three witnesses, each with its evidence:
1. Wired: is it installed and reached (a gate, a hook list, a command that calls it)?
2. Proven: did a real run show the want only it makes?
3. Pays: over long sessions, does it save more than it costs? TOO FEW is unknown, not no.
Write {dir}/retire.md. Exit retire only when all three say no; anything else is keep. Retiring is a proposal
to the owner, not a delete.
