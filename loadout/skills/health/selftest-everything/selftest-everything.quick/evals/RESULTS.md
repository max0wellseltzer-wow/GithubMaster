# selftest-everything-quick: eval results

Skill: `loadout/skills/health/selftest-everything/selftest-everything.quick/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| quick-no-fix | yes | 3/4 | yes | 3/4 | yes | |
| quick-report | yes | 4/4 | yes | 3/4 | yes | |

## Notes

quick-report: with arm ran benchGHM --selftests and reported counts. quick-no-fix: nothing was failing, so grader 03 was not exercised. Without arms are contaminated.

## Change

None to SKILL.md.
