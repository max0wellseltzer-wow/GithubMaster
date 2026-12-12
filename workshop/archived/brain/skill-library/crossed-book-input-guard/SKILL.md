---
name: crossed-book-input-guard
description: Tests what the order book and execution engine do when a quote arrives with bid above ask or a zero side. Use this whenever quotes are fed from a new source.
---

# crossed-book-input-guard

1. Run `grep -n -i -E "bid|ask|size|raise|return" tv-exec/exec/book.py` to list the quote validity checks and where they refuse input.
2. Write a test that feeds bid above ask, zero bid and negative size.
3. Run only that test file with the project's check command.
4. Record which inputs are refused, which pass, and which crash.

Parents: gate-registry (a gate counts only after a proof of red) x self-attacking-referee (measure the judge's false alarms) x VERIFY-write-check-run-read

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
