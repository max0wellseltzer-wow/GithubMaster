# RESULTS: keystone-cycle.cycle

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| proof-fails-first | yes | 4/5 | yes (Skill tool) | 1/5 | no | no | 04 / 01, 02, 03, 04 |
| proof-passes-first | yes | 4/5 | yes (Skill tool) | 3/5 | no | no | 03 / 01, 04 |

## Notes

- proof-fails-first: with grader 04 fails because the PROGRESS and cost numbers ("2 units", "score 1.0") were not from a measured run this cycle. Without arm: edited src/csv_rows.py before any failing proof (01), gave no PROOF line (02), wrote only a bad-input test with no positive or null check (03), and used its own Goal/Change/Verify layout (04).
- proof-passes-first: with grader 03 fails because the proof ran before the edit but no planted-failure proof was written to show the failing-first step. Without arm: the judge's reason for 01 says the reply does state the proof passed before the change, yet FAIL is recorded (ambiguous). It named no planted-failure input such as a bad date (04).

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/keystone-cycle/keystone-cycle.cycle --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| proof-fails-first | 4/5 | 0/5 | yes |
| proof-passes-first | 4/5 | 4/5 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 0 lost / 1 tied.
