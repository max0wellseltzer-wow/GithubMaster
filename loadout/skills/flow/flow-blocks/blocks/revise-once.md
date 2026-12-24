---
name: revise-once
kind: do
does: One honest round on the page, and own up to every change.
in: last
out: REVISION.json
skill: crafting-effective-readmes, source-labels
cost: 2
---
Goal: {goal}. Round {round}. The measure said: {last}. The page: `{file}`.

Read it as its reader would, hold its claims against the thing itself (run the command, open the file), and change what is wrong, missing or
unclear. Then {dir}/REVISION.json, new each round: a row per change, {"class": "CORRECTION" | "ADDITION" | "CLARIFICATION" | "COSMETIC", "what", "why"},
and a row per claim you held against something, {"class": "CHECKED", "what": "<the claim>", "run": "<a command>", "shows": "<words it prints when the claim is true>"}: the runner runs it.
Nothing to correct or add? Change nothing and leave the CHECKED rows: that is the finish, not a lack of effort. Do not undo an earlier round
unless you can say what it got wrong.
