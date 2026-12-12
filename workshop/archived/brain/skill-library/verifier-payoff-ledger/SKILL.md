---
name: verifier-payoff-ledger
description: Sets the cost of verifier subagent runs against what tv-harvest/progress.txt shows they caught. Use this whenever someone asks whether verifier subagents pay, or cites the 31 runs and $66 as if the cost alone settled it.
---

# verifier-payoff-ledger

1. Run `grep -o -i 'verif[a-z]*' tv-harvest/progress.txt | sort | uniq -c` to count verifier mentions.
2. Run `python -c "print(round(66/31,2))"` for dollars per run, from item 26's 31 runs and $66.
3. For each mention, write what it shows (a defect caught) and what it hides (defects a plain test would also have caught).
4. Leave the verdict open unless a defect is tied to a verifier run.

Born from: empty-job. Lens: Zahir and batin. Parents: cost-myth-test, riffle-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
