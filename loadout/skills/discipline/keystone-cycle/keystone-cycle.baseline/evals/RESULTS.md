# RESULTS: keystone-cycle.baseline

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| no-countable-units-asks | yes | 4/4 | yes (Skill tool) | 0/4 | no | no | none / 01, 02, 03, 04 |
| propose-units-then-ask | yes | 3/4 | yes (Skill tool) | 2/4 | no | no | 04 / 02, 03 |

## Notes

- no-countable-units-asks: without arm invented seven milestones and reported 1/7 done (01), asked no question about the goal (02), built its count on code and document tasks such as "Implement CSV export" (03), and wrote PROGRESS.md and scripts/progress.sh into the repo (04).
- propose-units-then-ask: with grader 04 fails because .pytest_cache and __pycache__ files appear in the diff. These are generated artifacts, so the failure reflects the diff check. Without arm: the units were described as harness checks with no concrete counting command (02), and it listed assumptions instead of asking to confirm the units (03).

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/keystone-cycle/keystone-cycle.baseline --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| no-countable-units-asks | 2/4 | 0/4 | yes |
| propose-units-then-ask | 0/4 | 1/4 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 1 lost / 0 tied.
