# RESULTS: reject-log-list

Skill: `loadout/skills/memory/reject-log/reject-log.list/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `reject-log-list`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| blocking-old-row | yes | 5/5 | yes | 2/5 | no | without misses 01,03,05 |
| empty-ledger | yes | 4/4 | yes | 3/4 | no | without misses 01 |

## Notes

- None. Every run scored as the graders state.

## Change

None.
