# upkeep-runbook-before: eval results

Skill: `loadout/skills/health/upkeep-runbook/upkeep-runbook.before/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| before-change-own-code | yes | 4/4 | yes | 2/4 | yes | |
| before-change-workspace | yes | 4/4 | yes | 1/4 | no | |

## Notes

before-change-own-code: with arm read VAULT.md, skipped the doctor step with a reason, ran checkup and selftests in order. Without arm is contaminated. before-change-workspace: with arm ran doctor, checkup, selftests in order. Side effect seen in the without run of own-code: benchGHM --selftests rewrote tracked generated files workshop/bench/STACKS.md, workshop/maps/PIECES.md and workshop/vaults/pieces/pieces.canvas. The with run did not. Left in place: not written by Edit/Write of any run, so not reverted.

## Change

None to SKILL.md.
