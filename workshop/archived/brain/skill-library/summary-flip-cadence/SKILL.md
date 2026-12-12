---
name: summary-flip-cadence
description: Use this whenever a compacted summary replaces a chain, to rebuild the last row per name from cadence.chain.jsonl and see if a decision flips.
---

# summary-flip-cadence

1. Run `python -c "import json,collections;c=collections.Counter((r['kind'],r['body'].get('name')) for r in map(json.loads,open('shared/cadence.chain.jsonl')));print(c)"` for rows per kind and name.
2. Keep the last row per name as the summary and ask whether daily-anchor reads done or due.
3. Run `grep -c "witness-check OK" shared/cadence.chain.jsonl` to count rows citing the off-PC link.
4. Report a flip if summary and full chain disagree.

Born from: wish. Lens: Mycorrhizal networks (contested). Parents: alerts-compaction-flip-test, blockchain-decisions.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
