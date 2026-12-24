# RESULTS: memory-links-about

Skill: `loadout/skills/memory/memory-links/memory-links.about/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `memory-links-about`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| installed-lists-notes | yes | 4/5 | yes | 2/5 | no | with misses 02; without misses 02,03,04 |
| not-installed-stops | yes | 5/5 | yes | 3/5 | no | without misses 01,02 |

## Notes

- installed-lists-notes grader 02 (with, fails): the decision and the failure note share the timestamp 2026-12-04_0440, so the 'newest first' ordering cannot be shown from the data. Scored 0 as the grader states; the grader wording is the weak point.

## Change

None.
