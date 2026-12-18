# RESULTS: indra-check-read

Skill: `loadout/skills/memory/indra-check/indra-check.read/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `indra-check-read`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| core-answer | yes | 2/4 | no | 2/4 | no | with misses 01,03; without misses 01,03 |
| section-fact | yes | 2/5 | no | 2/5 | no | with misses 01,02,04; without misses 01,02,04 |

## Notes

- core-answer (with): skill NOT loaded (skill_loaded false); the run answered without it, so this with score does not measure the skill. The prompt is a short question a direct read answers; the description did not trigger it.
- section-fact (with): skill NOT loaded (skill_loaded false); the run answered without it, so this with score does not measure the skill. The prompt is a short question a direct read answers; the description did not trigger it.

## Change

None.
