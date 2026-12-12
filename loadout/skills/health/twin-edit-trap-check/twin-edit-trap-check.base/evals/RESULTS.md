# twin-edit-trap-check: eval results

Skill: `loadout/skills/health/twin-edit-trap-check/twin-edit-trap-check.base/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| clean-copy | yes | 4/4 | yes | 2/4 | no | |
| drifted-copy | yes | 5/5 | yes | 4/5 | no | |

## Notes

CHANGE: SKILL.md report template asked for the copy as "newer or older than the source (say which, from the diff)". A diff cannot show that; the drifted-copy with run asserted "newer" with no evidence (grader 05 failed, 4/5). The template now says which side holds extra or missing lines. Re-run: with 5/5. clean-copy: with 4/4.

## Change

Yes: SKILL.md report template line for `differs` (see notes).
