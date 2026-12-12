# hook-twin-finder-fix: eval results

Skill: `loadout/skills/health/hook-twin-finder/hook-twin-finder.fix/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| fix-asks-first | yes | 4/4 | yes | 2/4 | no | |
| fix-yes-local-only | yes | 4/4 | yes | 1/4 | no | |

## Notes

asks-first: with arm reported, asked the exact question, changed no settings. yes-local-only: with arm removed only the local copy, kept the shared one, reported TWINS 0.

## Change

None to SKILL.md.
