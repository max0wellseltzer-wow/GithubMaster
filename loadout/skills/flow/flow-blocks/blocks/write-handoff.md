---
name: write-handoff
kind: carry
does: Write the handoff so that each done line can be checked by someone who was not here.
in: GATHERED.json, last
out: HANDOFF.md
skill: handoff, leave-ready, retro, decision-menu
cost: 2
---
Goal: {goal}. Round {round}. The walk said: {last}. Gathered: {dir}/GATHERED.json.

Write {dir}/HANDOFF.md with `handoff` and `leave-ready`, in this shape:
## Done: `- <what> | check: <command> | says: <text it prints>`, only what holds in a clean copy of the commits
## Left: `- <what> | first: <the first command or file>`; what waits for the owner says which answer it waits for (`decision-menu`)
## Watch: traps, and every uncommitted file or unpushed commit by name; `- nothing` when there is none
One look back with `retro`: the one thing you would tell yourself at the start goes first under Watch. 6,000 characters at most, no secrets.
