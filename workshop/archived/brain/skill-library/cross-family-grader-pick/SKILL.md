---
name: cross-family-grader-pick
description: Choose graders for a blind calibration so at least one comes from a different model family than the subject. Use this whenever a calibration panel is being assembled and everyone proposed shares the subject's family.
---

# cross-family-grader-pick

1. List each candidate grader with its family in a small CSV.
2. Mark the subject's family and count graders outside it; refuse the panel if the count is zero.
3. Fill the CSV family column consistently, because `pk.py calib` reads it for the cross-family gap.
4. Record the panel in the results folder before any verdicts arrive, so it cannot be changed after seeing them.

Parents: jury-of-twelve (panel composition) x distributed-systems-researcher (replicas must not share a failure) x BLIND CALIBRATION

Status: Method using protocol-kit's commands; not yet tested on this project.
