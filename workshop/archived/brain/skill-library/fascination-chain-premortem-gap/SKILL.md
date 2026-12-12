---
name: fascination-chain-premortem-gap
description: Use this whenever you need the outcome fields shared/fascination.chain.jsonl never records, found by assuming its questions and candidates already failed.
---

# fascination-chain-premortem-gap

1. Run `grep -o '"kind":"[a-z_]*"' shared/fascination.chain.jsonl | sort | uniq -c | sort -rn` to see which entry kinds exist.
2. If no kind records a result or retirement, every question and candidate lacks an outcome.
3. For the three newest candidates by time_utc, write one sentence on why each already failed.
4. Report the proposed outcome kind and edit nothing.

Born from: negative-space. Lens: Klein's premortem. Parents: repeated-candidate-groups, cadence-names-in-tests.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
