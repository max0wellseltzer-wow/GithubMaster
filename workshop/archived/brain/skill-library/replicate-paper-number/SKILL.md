---
name: replicate-paper-number
description: Reproduce one headline number from a paper using its own method and data before testing variations. Use this whenever Max wants a paper's result tried in this repo.
---

# replicate-paper-number

1. Record the paper's number, method and data source, and check prior work with `grep -n -i "replicat" DECISIONS.md | head -n 10`.
2. Implement only the paper's method and run it.
3. Print both numbers and the residual.
4. Only if they agree, try the variation, and keep the two results labeled apart.

Parents: reproduce-before-rejudge (rerun original) x sensor-engineer (error budget of a reproduction) x VERIFY

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
