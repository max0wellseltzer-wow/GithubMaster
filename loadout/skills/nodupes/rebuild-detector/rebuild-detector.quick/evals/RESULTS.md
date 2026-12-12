# rebuild-detector-quick: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| quick-extends-existing | yes | 4/4 | 1/4 | Without ran no search and gave no verdict. |
| quick-new-job | yes | 3/4 | 0/4 | With wrote invoice_vat before giving the verdict, which the skill forbids (model rule-break, not a skill gap). |

## Change

None.

## Defects

None found.
