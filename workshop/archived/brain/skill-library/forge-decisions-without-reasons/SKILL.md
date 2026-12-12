---
name: forge-decisions-without-reasons
description: Use this whenever someone proposes removing a tv-forge rule; it counts D decisions cited with no reason word on the same line, so the reason is sought first.
---

# forge-decisions-without-reasons

1. Treat each D number in tv-forge/progress.txt as a fence and list them before judging any.
2. Run `grep 'D[0-9]' tv-forge/progress.txt | wc -l; grep 'D[0-9]' tv-forge/progress.txt | grep -ci -E 'because|so that|since'`.
3. The difference counts fences with no stated reason. Report those lines, not a verdict.
4. Ask Max for the reason and edit nothing.

Born from: negative-space. Lens: Chesterton's fence. Parents: rule-edit-gate, rule-conflict.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
