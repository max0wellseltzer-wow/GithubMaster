# workspace-health-check-install-tools: eval results

Skill: `loadout/skills/health/workspace-health-check/workspace-health-check.install-tools/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| missing-asks-first | no | not run | - | not run | - | This PC has every program the readiness check looks for (readyGHM.py reports ALL READY here), so the ask-then-install path cannot be reached without a missing program. Installing one on this PC is not done for a test. |
| tell-what-would-install | no | not run | - | not run | - | This PC has every program the readiness check looks for (readyGHM.py reports ALL READY here), so there is no missing program to report or install. |

## Notes

Both cases NOT RUN: this PC has every program readyGHM looks for (ALL READY), so there is nothing missing to install. Installing one here is out of scope.

## Change

None to SKILL.md.
