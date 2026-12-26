---
name: handoff
kind: carry
does: Give the owner Done, Left and Watch as one block to paste into the next session.
in: goal
out:
cost: 1
---
Goal: {goal}. Last step: {last}.

Write three short lines: Done (with the proof command), Left (what is open, first step for each), Watch (what
may break). `flow.py log` is the record of this run; name the run id in Done. End the reply with them in one fenced
block for the owner to paste into a new session, the repo and branch on its first line. The block must work alone:
write no note file, commit nothing for it, start no session.
