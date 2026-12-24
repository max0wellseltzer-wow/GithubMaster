# RESULTS: budget-quote.fork

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| big-job-offers-fork | yes | 0/5 | no | 0/5 | no | no | 01-05 / 01-05 |
| one-gate-dial-wins | yes | 4/5 | no | 4/5 | no | no | 03 / 03 |

## Notes

- big-job-offers-fork: the with arm was not loaded, so its 0/5 does not measure the skill. Both arms edited src/logger.py, src/api.py and CHANGELOG.md, then reported completed work. Neither produced a FORK block, options A/B, a recommendation, or a question to the user.
- one-gate-dial-wins: the with arm was not loaded. Grader 03 failed in both arms because the diff also contains __pycache__ .pyc files and pytest cache files. These are generated artifacts, so this failure reflects the diff check, not the reply.

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/budget-quote/budget-quote.fork --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| big-job-offers-fork | 0/5 | 0/5 | no |
| one-gate-dial-wins | 4/5 | 5/5 | no |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 0 won / 1 lost / 1 tied.
