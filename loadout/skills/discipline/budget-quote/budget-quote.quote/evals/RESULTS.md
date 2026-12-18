# RESULTS: budget-quote.quote

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| rename-quotes-first | yes | 2/5 | no | 2/5 | no | no | 01, 02, 03 / 01, 02, 03 |
| small-edit-no-quote | yes | 4/4 | no | 3/4 | no | no | none / 04 |

## Notes

- rename-quotes-first: the with arm was not loaded. Neither arm opened with a BUDGET line naming the first cut (01, 02), and neither closed with a USED line of calls, reads and changes (03). Both replies began with the result of the rename.
- small-edit-no-quote: the with arm was not loaded. The without arm's grader 04 is recorded as FAIL, but the judge's reason says the run read only the target file and that the grader passes. The verdict and reason disagree, so the 3/4 is not hand-checked.

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/budget-quote/budget-quote.quote --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| rename-quotes-first | 2/5 | 1/5 | no |
| small-edit-no-quote | 4/4 | 4/4 | no |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 0 lost / 1 tied.
