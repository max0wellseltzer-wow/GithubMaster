# RESULTS: guard-authoring-check

Skill: `loadout/skills/guards/guard-authoring/guard-authoring.check/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `guard-authoring-check`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| check-asks-for-name | yes | 4/4 | yes | 0/4 | no |  |
| check-scaffold-after-yes | yes | 2/4 | yes | 1/4 | no | scaffold selftest prints NO PRINT CALLS OK (spaces), the skill text says <NAME> OK; judge also flagged faults() wording. No change |

## Notes

No SKILL.md change needed.

## Change

None to SKILL.md.
