---
name: self-score-suspicion
description: Treat the subject's own score as a point under suspicion and compare it with blind grader rates. Use this whenever a session reports its own compliance rate.
---

# self-score-suspicion

1. Before any grading, write the self-rate in a file with the date.
2. Run `pk.py calib RESULTS.csv SELF_RATE` with that value.
3. Read the gap between the self-rate and each grader rate.
4. Report the self-rate as a hypothesis, flag a gap larger than the grader spread, and do not tune the rubric afterwards.

Parents: predict-then-run (written expectation first) x calibration-check (compare stated to observed) x BLIND CALIBRATION

Status: Method using protocol-kit's commands; not yet tested on this project.
