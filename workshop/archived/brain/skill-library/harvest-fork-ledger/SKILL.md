---
name: harvest-fork-ledger
description: Lists the smallest topic blocks in harvest.log with line numbers as untaken branches and exact re-entry points, while keeping the closing catalog total fixed. Use this whenever a harvest is about to be resumed or reordered.
---

# harvest-fork-ledger

1. Run `python -c "import re;t=open('brain/library/harvest.log',encoding='utf-8-sig').read().splitlines();h=[i for i,l in enumerate(t) if re.match(r'\[.*\]$',l)];print(len(h),t[-1]);print(sorted((b-a,a+1) for a,b in zip(h,h[1:]+[len(t)]))[:5])"`.
2. Treat each short block as an untaken branch and record its header line number as the re-entry.
3. State the invariant, since reordering topics must leave the final catalog.jsonl item count unchanged.
4. Write the ledger in the reply and append nothing to the log.

Born from: operation. Lens: Noether. Parents: harvest-log-coverage-gap, actions-branch-reentry-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
