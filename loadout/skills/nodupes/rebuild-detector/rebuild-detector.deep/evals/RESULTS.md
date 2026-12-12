# rebuild-detector-deep: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| deep-island-then-judge | no | not run | not run | Needs a git repo (island check reads the last commit) and the judge's model call. git init in the scratch fixture was denied. |
| deep-judge-declined | no | not run | not run | Same reason: needs git for the island check and the judge's installed copy. |

## Change

None (not run).

## Defects

Not tested.
