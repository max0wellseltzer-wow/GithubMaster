# twin-check-new: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| new-pair-reported | no | not run | not run | Needs git for the new-only pass; git init/commit was denied. |
| new-not-installed | yes | 3/4 | 2/4 | With read both files and called the pair a copy after saying the check is missing; the skill says stop. |

## Change

None.

## Defects

None found in the one run.
