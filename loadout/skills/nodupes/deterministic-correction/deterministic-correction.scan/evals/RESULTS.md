# deterministic-correction-scan: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| scan-finds-eval | yes | 4/4 | 1/4 | Without: no CORRECTION SCAN block, no matches line, no next line. |
| scan-judgement-pattern | yes | 4/4 | 2/4 | Without: lists naming problems and tooling options instead of stopping. |

## Change

None.

## Defects

None found.
