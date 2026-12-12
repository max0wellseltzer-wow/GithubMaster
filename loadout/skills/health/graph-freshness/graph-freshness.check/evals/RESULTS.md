# graph-freshness-check: eval results

Skill: `loadout/skills/health/graph-freshness/graph-freshness.check/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| check-checkout-look-old | yes | 4/4 | yes | 4/4 | no | |
| check-no-graph | yes | 4/4 | yes | 1/4 | no | |

## Notes

check-no-graph: with arm reported the missing graph (no-graph case; 4/4 used, 1/4 without). checkout-look-old: both arms ran the read-only check on the GithubMaster checkout; no rebuild.

## Change

None to SKILL.md.
