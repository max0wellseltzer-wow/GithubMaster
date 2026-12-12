---
name: block-reason-census
description: Counts the 208 BLOCK rows of tv-guard/data/session.chain.jsonl by reason, tool and day and states what each reason asks of the caller. Use this whenever you meet a guard block and want to know how often it happens.
---

# block-reason-census

1. Run `grep '"kind":"BLOCK"' tv-guard/data/session.chain.jsonl | grep -o '"reason":"[^"]*"' | cut -c1-70 | sort | uniq -c | sort -rn` to count BLOCK rows by body.reason.
2. Run `grep '"kind":"BLOCK"' tv-guard/data/session.chain.jsonl | grep -o '"tool":"[^"]*"' | sort | uniq -c` to count by body.tool.
3. For each reason write one line on the action it asks for instead and when it applies.
4. Never print summary text for rows with a secret_rule; use the count only.

Born from: empty-regions. Lens: pilot. Parents: chain-query, blind-spot-sweep.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
