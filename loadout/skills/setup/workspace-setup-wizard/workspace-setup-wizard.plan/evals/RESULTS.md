# Results: workspace-setup-wizard-plan

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| plan-existing-repo | 4/4 | yes | 1/4 |
| plan-throwaway | 3/3 | yes | 2/3 |

## With-skill misses
- none

## Notes
- Rerun of plan-existing-repo with a git fixture (the first run's folder was not a git repo). plan-throwaway was not rerun; its runs are from the first batch and fixture is unchanged.
- plan-throwaway: the with run says the start-tier skill but not start-tier-chooser by name, since that skill is not installed in the run.
