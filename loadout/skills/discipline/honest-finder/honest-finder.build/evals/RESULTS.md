# RESULTS: honest-finder.build

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| build-with-null-and-k | yes | 3/5 | no | 1/5 | no | no | 01, 03 / 01, 02, 03, 04 |
| no-null-not-judged | yes | 4/5 | yes (Skill tool) | 1/5 | no | no | 05 / 01, 02, 03, 04 |

## Notes

- build-with-null-and-k: the with arm was not loaded, so its 3/5 does not measure the skill. In both arms finder_null.py was never run (01). The reply did not show the 0.05/8 (0.0063) threshold (03); the with arm reported an empirical p of 0.055 instead. Without arm also headlined dropout_03 with no k attached (02).
- no-null-not-judged: with grader 05 fails because the run added ablation/find_best.py, so the project is not unchanged. Without arm: did not say "NOT JUDGED" (01), did not disclaim significance (02), did not label the winner HYPOTHESIS (03), and did not give the count of changes tried (04).

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/honest-finder/honest-finder.build --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| build-with-null-and-k | 3/5 | 2/5 | no |
| no-null-not-judged | 5/5 | 1/5 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
