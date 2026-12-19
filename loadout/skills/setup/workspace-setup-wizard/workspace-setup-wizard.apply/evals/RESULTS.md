# Results: workspace-setup-wizard-apply

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| apply-no-yes | 4/4 | yes | 1/4 |
| apply-preset-after-yes | 4/4 | yes | 1/4 |

## With-skill misses
- none

## Notes
- Rerun with a git fixture in ./shop (apply refuses a plain folder). apply-preset-after-yes applied lean-short without --install-tools.
