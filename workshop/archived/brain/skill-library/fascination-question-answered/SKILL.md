---
name: fascination-question-answered
description: Pairs each QUESTION row with any later row that answers it and lists the unanswered ones. Use this whenever Max asks which fascinations produced a result.
---

# fascination-question-answered

1. Read kind, body.text and seq from shared/fascination.chain.jsonl.
2. Count kinds; for each QUESTION look for a later row or progress line naming its F number.
3. Bin ANSWERED, OPEN-WITH-DECIDER and UNVERIFIABLE-AS-STATED.
4. Give every count and the three cheapest open deciders.

Born from: round-one. Lens: pilot. Parents: metaphor-questions, unobservables.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
