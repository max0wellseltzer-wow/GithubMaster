# hook-timing-audit-session: eval results

Skill: `loadout/skills/health/hook-timing-audit/hook-timing-audit.session/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| session-slow-hook | no | not run | - | not run | - | hook_time.py reads transcripts from the real home folder (~/.claude/projects). A run here would read the owner's real session history, so the case was written but not run. |
| session-timeouts-week | no | not run | - | not run | - | hook_time.py reads transcripts from the real home folder (~/.claude/projects). A run here would read the owner's real session history, so the case was written but not run. |

## Notes

Both cases NOT RUN: hook_time.py reads the real ~/.claude/projects transcripts. Written, not run.

## Change

None to SKILL.md.
