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
