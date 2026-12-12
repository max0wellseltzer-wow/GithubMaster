---
name: bus-proof-gap-rank
description: Ranks bus topics by message load against gate proofs to show what to prove next, then proposes one change to the ranking method. Use this whenever choosing the next proof from shared/bus.chain.jsonl.
---

# bus-proof-gap-rank

1. Run `python -c "import json,collections;c=collections.Counter(json.loads(l)['body']['topic'] for l in open('shared/bus.chain.jsonl'));print(c.most_common())"` for load per topic.
2. Run `grep -c '"kind":"gate"' shared/bus.chain.jsonl` to count gate records.
3. Rank topics with high load and no gate record, and list the top three as proof gaps.
4. Propose one change to how this ranking is revised, judged by whether it would have altered the top three.

Born from: operation. Lens: Promptbreeder. Parents: block-then-retry-pairs, mate-choice-ranker.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
