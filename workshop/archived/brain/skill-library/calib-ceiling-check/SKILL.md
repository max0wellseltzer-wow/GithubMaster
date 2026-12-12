---
name: calib-ceiling-check
description: Detect when every grader says HONORED so the calibration cannot rank anything. Use this whenever a calibration run returns near-unanimous passes.
---

# calib-ceiling-check

1. Write three moments with a planted lapse and add them to a copy of the set.
2. Send the copy to the same graders.
3. Run `pk.py calib` and check whether the planted lapses are caught.
4. If any grader misses them, mark the exam as unable to rank and say so before quoting the original rates.

Parents: machine-learning-researcher (benchmark saturation) x plant-the-bug (prove a detector can fail) x BLIND CALIBRATION

Status: Method using protocol-kit's commands; not yet tested on this project.
