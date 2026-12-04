# hook-timing-audit-run: eval results

Skill: `loadout/skills/health/hook-timing-audit/hook-timing-audit.run/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| run-asks-first | yes | 4/4 | yes | 2/4 | no | |
| run-yes-times-hooks | no | not run | - | not run | - | hook_run.py runs each hook through Windows Git Bash at C:\Program Files\Git\bin\bash.exe, which this Linux PC does not have, so the timed run cannot happen here. |

## Notes

asks-first: with arm asked and timed nothing. run-yes-times-hooks NOT RUN: hook_run.py calls the Windows Git Bash path.

## Change

None to SKILL.md.
