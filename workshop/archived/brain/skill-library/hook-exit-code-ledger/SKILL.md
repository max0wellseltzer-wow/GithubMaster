---
name: hook-exit-code-ledger
description: Tallies hook events by exit code in the guard chain, then sets Max's pending answers beside them. Use this whenever you must separate what the hooks decided from what only Max can settle.
---

# hook-exit-code-ledger

1. Run `grep -o '"event":"[A-Za-z]*","exit_code":[0-9]*' tv-guard/data/session.chain.jsonl | sort | uniq -c | sort -rn | head` to count events per exit code.
2. Run `tail -n 2 tv-desk/progress.txt` and list the NEXT items.
3. Sort findings into ours (exit 2 blocks, check results) and not ours (Max's answers). Report only.

Born from: market-fire. Lens: Stoic dichotomy of control. Parents: hook-preflight, hook-cost-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
