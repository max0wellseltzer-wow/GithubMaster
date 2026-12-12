---
name: empty-chain-unseen-kinds
description: Use this whenever a chain file under shared is empty, to show which entry kinds the neighbouring chain already uses so the first capability record is not a copy of them.
---

# empty-chain-unseen-kinds

1. Run `wc -c shared/capability.chain.jsonl; grep -o '"kind":"[^"]*"' shared/cadence.chain.jsonl | sort | uniq -c` to see 0 bytes against the kinds already seen.
2. List kinds absent from that tally that a capability record could take.
3. Pick the one nobody has logged and say what it would show. Write nothing.

Born from: free-play. Lens: Novelty search. Parents: chain-query, chain-seq-gap-count.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
