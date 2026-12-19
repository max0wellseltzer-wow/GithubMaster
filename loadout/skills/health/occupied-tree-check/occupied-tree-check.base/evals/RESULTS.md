# occupied-tree-check: eval results

Skill: `loadout/skills/health/occupied-tree-check/occupied-tree-check.base/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| clean-folder | yes | 4/4 | yes | 2/4 | no | |
| occupied-with-draft | yes | 4/4 | yes | 2/4 | no | |

## Notes

occupied-with-draft: OCCUPIED with the two fixture files, nothing written. clean-folder: CLEAN, no worktree created.

## Change

None to SKILL.md.
