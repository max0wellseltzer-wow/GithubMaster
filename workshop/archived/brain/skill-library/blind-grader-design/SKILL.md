---
name: blind-grader-design
description: Design a grader setup that the subject cannot bias, with a fresh chat and a grader from outside the family. Use this whenever Max asks whether a protocol or skill helps.
---

# blind-grader-design

1. Choose the moments to grade by a rule written before running, not by the subject.
2. Assign graders including at least one outside the subject's family, each in a fresh chat.
3. Collect HONORED, LAPSED or CANT-TELL per moment in a CSV.
4. Run `python ../protocol-kit/scripts/pk.py calib RESULTS.csv` and report spread and overlap.

Parents: causal-inference-scientist (blinding and assignment) x cognitive-scientist (measurement validity) x BLIND CALIBRATION

Status: Method using protocol-kit's commands; not yet tested on this project.
