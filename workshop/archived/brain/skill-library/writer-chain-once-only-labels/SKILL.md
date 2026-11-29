---
name: writer-chain-once-only-labels
description: Surfaces writer chain labels that occur the fewest times. Use this whenever looking for session behavior in shared/writer.chain.jsonl that no other entry resembles.
---

# writer-chain-once-only-labels

1. Read note 11 literally as keeping the lightest work in the same file, shared/writer.chain.jsonl, with no new index.
2. Run `grep -o '"label":"[^"]*"' shared/writer.chain.jsonl | sort | uniq -c | sort -n | head -15` to show labels seen least.
3. Ignore the goal and pick the label unlike all others. Find its seq with grep -n on that label.
4. Report one unseen behavior and edit nothing.

Born from: wish. Lens: Novelty search. Parents: chain-query, check-under-concurrent-writers.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
