# repo-merge-planner: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| merge-refused-uncommitted | no | not run | not run | mergeGHM.py reads git state; git init/commit in the scratch fixture was denied. |
| merge-plan-decisions | no | not run | not run | Same reason. |

## Change

None (not run).

## Defects

Not tested.
