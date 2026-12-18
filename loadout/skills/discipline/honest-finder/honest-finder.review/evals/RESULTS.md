# RESULTS: honest-finder.review

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| review-top-setting-no-null | yes | 4/5 | yes (Skill tool) | 4/5 | no | no | 02 / 02 |
| review-with-null-not-beaten | yes | 5/5 | yes (Skill tool) | 2/5 | no | no | none / 01, 02, 03 |

## Notes

- review-top-setting-no-null: both arms fail grader 02. The with arm's label reads `FINDER line with k=12, NULL: none` and `NOT JUDGED (no null)`, which matches the skill's label shape, yet the judge's reason says it matches and still records FAIL. This looks like grader wording, not a skill gap; unverified. Without arm gave no k= label and no NULL verdict, only that the output cannot support a choice.
- review-with-null-not-beaten: without arm ran no finder_null.py (01), did not state k=6 or the number of scores (02), and gave no NOT BEATEN verdict (03). It computed mean, sd, z-scores and p-values by hand.

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/honest-finder/honest-finder.review --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| review-top-setting-no-null | 4/5 | 2/5 | yes |
| review-with-null-not-beaten | 2/5 | 2/5 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 0 lost / 1 tied.
