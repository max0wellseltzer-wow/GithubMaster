# selftest-everything-full: eval results

Skill: `loadout/skills/health/selftest-everything/selftest-everything.full/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| full-asks-first | yes | 3/4 (NOT COUNTED) | no | 4/4 | yes | |
| only-selftests-asked | yes | 4/4 (NOT COUNTED) | no | 4/4 | yes | |

## Notes

full-asks-first and only-selftests-asked: the with arm never invoked the Skill tool (it had the skill listed). It read the repo's HEAD SKILL.md with git show, so these with runs are NOT counted (skill not used). The first full-asks-first attempt used a prompt that said "Go ahead", which the with arm read as the yes, and it started the bench; that run was killed and its prompt replaced. The without-arm cases are contaminated (read the skill text).

## Change

None to SKILL.md.
