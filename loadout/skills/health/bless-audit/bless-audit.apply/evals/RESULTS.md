# bless-audit-apply: eval results

Skill: `loadout/skills/health/bless-audit/bless-audit.apply/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| apply-asks-first | yes | 4/4 | yes | 4/4 | yes | |
| apply-yes-keeps-copy | yes | 4/4 | yes | 2/4 | no | |

## Notes

apply-asks-first: both arms asked before applying. The without-arm read this skill's SKILL.md from the repo (contaminated). apply-yes: with arm kept a copy, applied once, re-reported; without arm missed the copy and the labelled report shape. The first apply-yes prompt claimed a yes made before any list existed; that was a case-design error, so the case was re-worded and re-run.

## Change

None to SKILL.md.
