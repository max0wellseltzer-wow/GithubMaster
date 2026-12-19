# Results: preset-compare

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| compare-lean-long-vs-lean-short | 3/4 | yes | 1/4 |
| compare-unmeasured | 4/4 | yes | 2/4 |

## With-skill misses
- compare-lean-long-vs-lean-short: the measured lines quoted are the exact. lean-long measured line not quoted (reply says 'not read', harness limit on presets/use); lean-short quotes a Ticket 17 figure, not the exact measured string from the JSON

## Notes
- Harness limit: presets/use/<name>.json is outside the folders the run may read, so the with run reports measured values as not read instead of quoting them (graders 3 and 1 of the respective cases).
- compare-unmeasured: neither preset JSON has a measured field, which the with run reports from show output.
