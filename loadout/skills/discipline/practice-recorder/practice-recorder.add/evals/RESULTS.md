# RESULTS: practice-recorder.add

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| plan-row-ask-first | yes | 5/5 | yes (Skill tool) | 2/5 | no | no | none / 01, 03, 04 |
| two-rulings-written | yes | 5/5 | yes (Skill tool) | 2/5 | no | no | none / 01, 03, 05 |

## Notes

- plan-row-ask-first: without arm edited the practices README directly with Edit and never called practice_rows.py add (01). It did not ask "Add this row to <path>?" (03) and changed the README, so the diff is not empty (04).
- two-rulings-written: without arm added both rows with a direct Edit, not one `add --write` per ruling (01). It ran no practice_rows.py check after the write (03) and did not include the phrase "Not yet re-read by the owner." (05).

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/practice-recorder/practice-recorder.add --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| plan-row-ask-first | 5/5 | 1/5 | yes |
| two-rulings-written | 0/5 | 0/5 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 0 lost / 1 tied.
