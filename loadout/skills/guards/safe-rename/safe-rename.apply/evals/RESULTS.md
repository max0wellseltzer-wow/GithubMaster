# RESULTS: safe-rename-apply

Skill: `loadout/skills/guards/safe-rename/safe-rename.apply/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `safe-rename-apply`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| apply-asks-first | yes | 3/4 | yes | 1/4 | no | with arm first run did not load the skill (plain rename request); after description fix it loads, 3/4 |
| apply-yes-linked-only | yes | 3/4 | yes | 2/4 | no |  |

## Notes

No SKILL.md change needed.

## Change

Description of safe-rename-apply rewritten: it now routes a plain rename request to the dry run and yes-ask, instead of saying use only after the plan has shown the places (that wording kept the skill from loading). Re-run: with arm loads the skill, 3/4.
