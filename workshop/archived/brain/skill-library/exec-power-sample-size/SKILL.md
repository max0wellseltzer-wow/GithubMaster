---
name: exec-power-sample-size
description: Reads the exec power module's sample size rule and checks what it demands against the number of paper trades so far. Use this whenever a paper record is cited as proof.
---

# exec-power-sample-size

1. Read the rule with `grep -n -i -E "sample|alpha|power|min|effect" tv-exec/exec/power.py`, which prints each line that sets the required sample.
2. Count chain entries with `wc -l tv-exec/data/audit.chain.jsonl`, then narrow to completed paper trades.
3. Compare that count with the sample the rule requires.
4. Report any shortfall as UNDERPOWERED with both numbers.

Parents: statistical-power (sample size needed) x sprt-sequential (stop when decided) x GRADES-two-points-never-make-a-law

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
