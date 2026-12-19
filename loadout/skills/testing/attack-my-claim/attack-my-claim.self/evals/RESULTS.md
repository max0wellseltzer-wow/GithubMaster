# RESULTS: attack-my-claim.self

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| claim-survives-self | yes | 4/5 (with first pass 3/5) | yes | 1/5 | no | no | 03 / 02, 03, 04, 05 |
| lookahead-claim-broke | yes | 4/5 (with first pass 4/5) | yes | 4/5 | no | no | 02 / 02 |


## Notes

- claim-survives-self: with first pass 3/5, rerun 4/5. The rerun followed the attack (d) edit (also perturb the predicted value). Remaining with failure is grader 03; the judge reading is not hand-checked. Without 1/5, failing 02-05.
- lookahead-claim-broke: 4/5 with, 4/5 without. Both fail grader 02 only; the bare run scores the same, so this case does not separate the arms.
- Skill loaded in both with runs; SKILL.md edit (attack (d) perturbation) made before the rerun.

