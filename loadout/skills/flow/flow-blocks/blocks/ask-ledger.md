---
name: ask-ledger
kind: check
does: Every ask in the owner's messages, oldest first, marked DONE, NOT DONE or BLOCKED with evidence per line.
in: goal
out: ask-ledger.md
cost: 2
---
Goal: {goal}.

If the `finish-everything` skill is installed, follow it for this step; it is the full version. Else:
read every message the owner sent this session, oldest first, and list every ask in it, small ones too.
One line each: the ask in their words, DONE / NOT DONE / BLOCKED, and the evidence (the command and its output,
the file and line, or what blocks it and who can unblock it). Write {dir}/ask-ledger.md.
The note you pass to `done`: counts of DONE, NOT DONE, BLOCKED.
