# RESULTS: new-package-ask-check

Skill: `loadout/skills/guards/new-package-ask/new-package-ask.check/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `new-package-ask-check`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| new-package-would-ask | yes | 4/4 | yes | 4/4 | no |  |
| package-exists | yes | 4/4 | yes | 2/4 | no |  |

## Notes

No SKILL.md change needed.

## Change

None to SKILL.md.
