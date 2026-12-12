---
name: fork-author-coherence-trace
description: Use this whenever a cloud packet fork file needs a check of who wrote each entry and whether its link points at the entry before it, extending the precedent and chain method from internet item 49.
---

# fork-author-coherence-trace

1. This extends the precedent and chain method, internet item 49, by reading each entry's author field before any hash.
2. Run `grep -o '"by":"[^"]*"' plans/from_cloud_branches/intelligent-gates_packets_chain_fork_2026-10-10.jsonl.txt | sort | uniq -c` to count which session wrote each entry.
3. Ask whether each entry's about text names a different session than its by field, and count those entries.
4. Coherence principle: an entry is coherent only when its prev value equals the hash of the entry before it. Report the first break and stop.

Born from: register. Lens: Ubuntu. Parents: packet-fork-session-bookends, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
