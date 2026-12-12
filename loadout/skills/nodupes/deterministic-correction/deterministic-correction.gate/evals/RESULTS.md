# deterministic-correction-gate: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| gate-writes-after-yes | yes | 4/4 (r2, after fix; r1 3/4) | 0/4 | r1 named the file wrong in prose; r2 correct. |
| gate-asks-first | yes | 4/4 | 1/4 | Without: wrote a pytest check and edited src/api.py. |

## Change

SKILL.md: the check file is `<name>` with `-` turned into `_` plus `_check.py` (no-eval-on-input -> no_eval_on_input_check.py). Steps 2-3 and the report used `<name>_check.py`, which is not the file the writer makes.

## Defects

Writer (outside scope, not changed): it adds a second copy of the header comment to config/checks.txt, and the failure output prints a literal `\n` before each match.
