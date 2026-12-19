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

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals nodupes/rebuild-detector/rebuild-detector.quick --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| quick-extends-existing | 4/4 | 1/4 | yes |
| quick-new-job | 2/4 | 0/4 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
