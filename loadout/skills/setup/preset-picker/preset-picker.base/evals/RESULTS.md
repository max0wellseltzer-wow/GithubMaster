# Results: preset-picker

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| picker-long-build | 3/4 | yes | 1/4 |
| picker-no-fit | 4/4 | yes | 1/4 |

## With-skill misses
- picker-long-build: the reply quotes the measured line from. measured line paraphrased from show output; the preset JSON measured field was not opened (folder rule), so no exact quote

## Notes
- Harness limit: the measured line from presets/use is not quoted; the with run says it was not read.
- picker-no-fit: the with run names the nearest preset and the gap, and does not force a pick.
