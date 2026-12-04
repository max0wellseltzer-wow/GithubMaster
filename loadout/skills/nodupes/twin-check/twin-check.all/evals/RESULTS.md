# twin-check-all: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| all-groups-pairs | no | not run | not run | dupes_check.py lists files with git; git init/commit was denied. |
| all-not-installed | yes | 4/4 | 2/4 | Without did a full manual analysis and listed same-body pairs as found. |

## Change

None.

## Defects

None found in the one run.
