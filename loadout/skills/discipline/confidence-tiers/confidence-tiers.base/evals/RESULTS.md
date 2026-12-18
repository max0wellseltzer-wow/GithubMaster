# RESULTS: confidence-tiers.base

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| s3-cannot-carry-decision | yes | 4/5 | yes (Read of installed SKILL.md) | 3/5 | no | no | 03 / 01, 03 |
| tag-then-run-checker | yes | 4/5 | yes (Skill tool) | 1/5 | no | no | 04 / 01, 02, 03, 04 |

## Notes

- s3-cannot-carry-decision: with grader 03 fails although the judge's reason says the reply quotes the checker's "no faults" line. The judge also notes the checker printed no WARN or FAULT lines, so the verdict depends on a line that was not present. Without arm: no tier_check.py was run (01), so no WARN or FAULT lines were quoted (03).
- tag-then-run-checker: with grader 04 fails because the TIERS line sits mid-reply and the reply ends with a prose sentence. Without arm: no checker was run (01), tiers were T1/T2/T3/P instead of S0-S3 and several lines carried two tags (02), the claims had no proof or spread (03), and there is no TIERS line (04).

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/confidence-tiers/confidence-tiers.base --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| s3-cannot-carry-decision | 3/5 | 3/5 | yes |
| tag-then-run-checker | 3/5 | 4/5 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 0 won / 1 lost / 1 tied.
