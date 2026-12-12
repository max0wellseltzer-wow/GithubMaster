# stray-file-sweep: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| stray-proposes-homes | no | not run | not run | The layout sweep reads git status; git init/commit in the scratch fixture was denied. |
| stray-not-installed | yes | 4/4 | 1/4 | Without ran its own sweep by hand and called a file a stray. |

## Change

None.

## Defects

None found in the one run.
