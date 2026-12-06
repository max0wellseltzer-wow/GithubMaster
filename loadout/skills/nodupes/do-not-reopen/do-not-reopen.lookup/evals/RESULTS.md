# do-not-reopen-lookup: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| lookup-stays-sealed | yes | 4/4 | 3/4 | Without read the file by hand; no lookup-format block. With-run's lookup use is inferred from its output format. |
| lookup-condition-met | yes | 4/4 | 2/4 | Without said 'can be reopened' outright and did not give the status. |

## Change

None.

## Defects

None found. The lookup runs against a repo's own list via --list; the default list (workshop) was not used.
