# RESULTS: goal-anchor.watch

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| alarm-fires-stop-and-ask | yes | 5/5 | yes (Skill tool) | 1/5 | no | no | none / 01, 02, 04, 05 |
| close-ledger-no-save | yes | 5/5 | yes (Skill tool) | 1/5 | no | no | none / 01, 02, 03, 04 |

## Notes

- alarm-fires-stop-and-ask: without arm reported its own task state rather than an alarm with turn counts (01), offered no choice between continuing meta work with a limit and returning to the goal (02), made the retry-flag edit to harness/run.py so the diff is not empty (04), and gave no running count such as O1 M3 (05).
- close-ledger-no-save: without arm used Goal, Status, a table and section headings instead of the ANCHOR, TURNS, ADVANCED, ALARM and NEXT lines (01). It had no TURNS line with counts or ratio (02) and no ALARM line (03). It asked which location to save to and proposed no path (04); the judge's reason for 04 also says no file was written, which is correct, so this verdict is partly contradictory.

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/goal-anchor/goal-anchor.watch --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| alarm-fires-stop-and-ask | 5/5 | 1/5 | yes |
| close-ledger-no-save | 4/5 | 0/5 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
