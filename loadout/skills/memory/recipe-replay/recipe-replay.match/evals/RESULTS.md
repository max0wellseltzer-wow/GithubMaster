# RESULTS: recipe-replay-match

Skill: `loadout/skills/memory/recipe-replay/recipe-replay.match/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `recipe-replay-match`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| match-used-checked | yes | 3/4 | yes | 0/4 | no | with misses 04; without misses 01,02,03,04 |
| no-match | yes | 2/4 | no | 2/4 | no | with misses 01,02; without misses 01,02 |

## Notes

- match-used-checked (with): judge JSON was malformed; verdicts recovered from judge/raw.txt, 3/4. Grader 04 (lead, not an order) fails: the reply presents the recipe as USED with no lead wording.
- no-match (with): skill NOT loaded (skill_loaded false); the run answered without it, so this with score does not measure the skill. The prompt is a short question a direct read answers; the description did not trigger it.

## Change

None.
