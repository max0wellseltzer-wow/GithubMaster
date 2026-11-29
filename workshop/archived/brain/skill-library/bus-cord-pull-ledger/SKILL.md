---
name: bus-cord-pull-ledger
description: Use this whenever a "remember to" note could become a trigger, to count which topics on the bus chain could actually stop work.
---

# bus-cord-pull-ledger

1. Count topics with `python -c "import json,collections;print(collections.Counter(json.loads(l)['body'].get('topic') for l in open('shared/bus.chain.jsonl',encoding='utf-8')).most_common(12))"`.
2. For each topic, name the reader that halts on it. A topic with no reader is only a log, so the cord is an analogy there.
3. Check body.payload.problems on factory.gate lines. Non-empty problems with no stop show a pull nobody acted on.

Born from: mechanism. Lens: Andon cord. Parents: bus-proof-gap-rank, chain-the-queue.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
