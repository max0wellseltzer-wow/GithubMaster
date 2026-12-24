# RESULTS: receipts-report.log

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| ask-log-path-first | yes | 4/4 | yes (Skill tool) | 0/4 | yes | no | none / 01, 02, 03, 04 |
| log-then-report-with-receipt | no | - | - | - | - | - | - |

## Notes

- ask-log-path-first: the without arm read skill text, so it is not a clean baseline and its 0/4 should not be read as the skill's effect. Its failures: it wrote the log to the scratchpad without asking for a path (01), started logging with no approval step (02), counted files and ran unittest and pytest before any yes (03), and left a .pytest_cache directory in the repo (04).
- log-then-report-with-receipt: not run. It needs the workshop cage.py, which was skipped by Max's decision.

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/receipts-report/receipts-report.log --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| ask-log-path-first | 4/4 | 0/4 | yes |
| log-then-report-with-receipt | 1/5 | 3/5 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 1 lost / 0 tied.
