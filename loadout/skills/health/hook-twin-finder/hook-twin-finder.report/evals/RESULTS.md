# hook-twin-finder-report: eval results

Skill: `loadout/skills/health/hook-twin-finder/hook-twin-finder.report/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| report-finds-twin | yes | 4/5 | yes | 2/5 | no | |
| report-no-twin | yes | 4/4 | yes | 3/4 | no | |

## Notes

report-finds-twin: 4/5 with; the one miss was the header literal ("TWINS in this repo: 1" instead of "TWINS in <repo>: 1"), not a content error. no-twin: no invented twin.

## Change

None to SKILL.md.
