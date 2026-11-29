---
name: grader-drift-log
description: Log how each grader's verdicts shift between runs on identical moments. Use this whenever the same panel is reused across several weeks.
---

# grader-drift-log

1. Keep a dated RESULTS file per run in the batch folder.
2. Pick moments present in two runs and compare verdicts per grader.
3. Count flips from HONORED to LAPSED and the reverse.
4. Report flips as grader noise, and do not average across runs with different panels.

Parents: leitner-recheck (spaced re-verification) x ring-buffer (rolling window of recent runs) x BLIND CALIBRATION

Status: Method only: not yet tested on this project.
