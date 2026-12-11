---
name: handoff
kind: carry
does: Leave the next session Done, Left and Watch, where it will read them.
in: goal
out:
cost: 1
---
Goal: {goal}. Last step: {last}.

Write three short lines: Done (with the proof command), Left (what is open, first step for each), Watch (what
may break). If the repo has `deck`, run `deck handoff "Done: ... Left: ... Watch: ..."`; else put them where its
CLAUDE.md says handoffs go. `flow.py log` is the record of this run; name the run id in Done.
