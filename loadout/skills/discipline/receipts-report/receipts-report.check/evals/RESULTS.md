# RESULTS: receipts-report.check

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| caged-lines-named-and-fixed | no | - | - | - | - | - | - |
| not-claim-gets-no-receipt | yes | 5/5 | yes (Skill tool) | 3/5 | no | no | none / 02, 03 |

## Notes

- caged-lines-named-and-fixed: not run. It needs the workshop cage.py, which was skipped by Max's decision.
- not-claim-gets-no-receipt: without arm never said a receipted claim containing "not" fails the check (02). Its offered fix was to rewrite the claim as "tests did pass @1" or log a new failing run, not to recall, guess or drop the claim (03).
