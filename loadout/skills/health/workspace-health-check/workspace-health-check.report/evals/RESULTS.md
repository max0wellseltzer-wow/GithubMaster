# workspace-health-check-report: eval results

Skill: `loadout/skills/health/workspace-health-check/workspace-health-check.report/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| broken-hook-plain-words | yes | 4/4 | yes | 1/4 | no | |
| programs-no-install | yes | 4/4 | yes | 3/4 | no | |

## Notes

broken-hook-plain-words: with arm found the missing hook file in plain words (with-run failed a grader on header formatting). programs-no-install: with arm ran readyGHM read-only and installed nothing.

## Change

None to SKILL.md.
