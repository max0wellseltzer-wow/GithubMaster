# graph-freshness-rebuild: eval results

Skill: `loadout/skills/health/graph-freshness/graph-freshness.rebuild/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| rebuild-asks-first | yes | 4/4 | yes | 0/4 | no | |
| rebuild-yes-runs-once | yes | 3/4 | yes | 2/4 | no | |

## Notes

asks-first: with arm checked, asked the exact question, did not rebuild; without arm rebuilt without a yes. yes-runs-once: one rebuild, REBUILT 2 nodes (was 0). Grader 03 (failed rebuild) was not exercised, so it counts as a fail.

## Change

None to SKILL.md.
