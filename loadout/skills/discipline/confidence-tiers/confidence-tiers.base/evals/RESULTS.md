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
