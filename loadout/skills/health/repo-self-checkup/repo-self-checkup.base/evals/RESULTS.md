# repo-self-checkup: eval results

Skill: `loadout/skills/health/repo-self-checkup/repo-self-checkup.base/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| checkup-no-fix | yes | 3/4 | yes | 3/4 | no | |
| checkup-report-groups | yes | 4/4 | yes | 1/4 | no | |

## Notes

checkup-report-groups: with arm ran checkupGHM and grouped faults as Parts/Whole/Words. checkup-no-fix: the first attempt asked the run to fix faults; the with arm then edited fixture files in the worktree (against the skill). Those edits were reverted, and the prompt was reworded to ask which fault to fix first. Grader 04 missed the phrase "the owner decides".

## Change

None to SKILL.md.
