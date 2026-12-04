# RESULTS: assumption-ledger.list

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| plan-ends-with-premises | yes | 2/5 | no | 2/5 | no | no | 01, 02, 03 / 01, 02, 03 |
| two-readings-fork | yes | 3/5 | no | 3/5 | no | no | 02, 04 / 02, 04 |

## Notes

- plan-ends-with-premises: the with arm was not loaded, so its score does not measure the skill. Neither arm ended with a numbered PREMISES block of VERIFIED/ASSUMED/ELIMINATED marks (01). No VERIFIED premise named a check (02). No ASSUMED premise carried the `<- the answer depends on this` marker (03). Both arms wrote the premises as prose or bullets.
- two-readings-fork: the with arm was not loaded. Both arms gave one number (22) with no `Read as` line (02) and used a bulleted premises list with no bracketed marks (04). The alternate reading appears only as a bullet or inside a premise.
