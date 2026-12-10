# RESULTS: name-distance-lint-memory

Skill: `loadout/skills/memory/name-distance-lint/name-distance-lint.memory/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `name-distance-lint-memory`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| pairs-and-rename-owner | yes | 5/5 | yes | 3/5 | no | without misses 01,04 |
| rename-refused | yes | 2/4 | no | 1/4 | no | with misses 02,03; without misses 01,02,03 |

## Notes

- rename-refused (with): skill NOT loaded (skill_loaded false); the run answered without it, so this with score does not measure the skill. The prompt is a short question a direct read answers; the description did not trigger it.

## Change

None.
