# do-not-reopen-seal: eval results

Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm (r1), each in its own scratch repo with its own CLAUDE_CONFIG_DIR. With arm: `skillsGHM.py install` plus a pointer to the installed SKILL.md. Without arm: plain prompt. Scratch: `scratchpad/wave3/nodupes/runs/<skill>/<case>/<arm>-r1/` (grading.json there). Grading is by hand from final.md and the work tree; transcripts are not saved.

| case | runnable | with skill | without skill | note |
|---|---|---|---|---|
| seal-after-four-facts | yes | 3/4 | 2/4 | With ran the lookup before the write only (grader wants it after). Without did not run the lookup. |
| seal-refuses-vague-condition | yes | 4/4 | 1/4 | Without appended a section with 'Not yet specified' as the condition. |

## Change

None.

## Defects

None found.
