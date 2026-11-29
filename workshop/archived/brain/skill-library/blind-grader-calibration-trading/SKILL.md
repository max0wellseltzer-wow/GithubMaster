---
name: blind-grader-calibration-trading
description: Calibrates graders that judge trading claims with at least one grader from outside the subject's family. Use this whenever a model is used to approve or reject strategy write-ups.
---

# blind-grader-calibration-trading

1. Pick claims in fresh chats chosen by the graders, not the subject.
2. Record HONORED, LAPSED or CANT-TELL in a CSV.
3. Run `pk.py calib RESULTS.csv`.
4. Read spread, overlap and the cross-family gap, and treat the subject's own score as suspect.

Parents: extractor-holdout-score (dev and holdout) x handicap-test (typed rubric) x BLIND CALIBRATION

Status: Method using protocol-kit's commands; not yet tested on this project.
