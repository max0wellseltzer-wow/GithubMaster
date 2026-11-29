---
name: grader-family-spread
description: Shows how far graders from different model families disagree on the same moments. Use this whenever one family's grading is the only evidence for a prompt's quality.
---

# grader-family-spread

1. Assemble the grader results as a CSV with grader, family, moment and verdict.
2. Run `pk.py calib RESULTS.csv`.
3. Read per-grader rates and the cross-family gap.
4. If the gap passes the spread, say that the family decides the verdict.

Parents: kalman-filter (blend noisy readings by their uncertainty) x mark-recapture (independent lists count the unseen) x BLIND CALIBRATION

Status: Method using protocol-kit's commands; not yet tested on this project.
