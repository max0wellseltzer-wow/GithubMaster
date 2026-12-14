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

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals nodupes/deterministic-correction/deterministic-correction.gate --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| gate-asks-first | 2/4 | 2/4 | no |
| gate-writes-after-yes | 2/4 | 0/4 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 0 lost / 1 tied.
