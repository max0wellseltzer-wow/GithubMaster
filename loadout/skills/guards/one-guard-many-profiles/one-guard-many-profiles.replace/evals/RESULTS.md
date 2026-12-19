# RESULTS: one-guard-many-profiles-replace

Skill: `loadout/skills/guards/one-guard-many-profiles/one-guard-many-profiles.replace/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `one-guard-many-profiles-replace`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| replace-asks-first | yes | 4/4 | yes | 4/4 | yes | without arm read the replace skill (contaminated) |
| replace-yes-remove-seed | yes | 3/4 | yes | 0/4 | no |  |

## Notes

No SKILL.md change needed.

## Change

None to SKILL.md.
