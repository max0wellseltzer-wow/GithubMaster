---
name: lapse-repeat-finder
description: Find rules that lapse repeatedly across graders and sessions in calibration rows. Use this whenever a calibration file has more than one session's results.
---

# lapse-repeat-finder

1. Concatenate session CSVs into one RESULTS.csv with a session column.
2. Run `pk.py calib RESULTS.csv` and read the repeated lapses section.
3. Group lapses by rule and count distinct sessions per rule.
4. Report rules lapsed in two or more sessions as candidates, and mark them as hypotheses until a different grader repeats them.

Parents: weak-signal (rising terms against a baseline) x event-stacking (stack faint repeats) x BLIND CALIBRATION

Status: Method using protocol-kit's commands; not yet tested on this project.
