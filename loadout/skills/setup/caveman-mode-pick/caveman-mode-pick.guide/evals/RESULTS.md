# Results: caveman-mode-pick-guide

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| guide-helper-subagent | 3/4 | yes | 1/4 |
| guide-long-talk | 4/4 | yes | 1/4 |

## With-skill misses
- guide-helper-subagent: the reply says no preset uses the. does not mention lean-talk or that no preset uses the modes

## Notes
- Both cases run both arms. No SKILL.md change.
