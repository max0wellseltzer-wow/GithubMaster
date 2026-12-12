---
name: session-blocked-then-rephrased
description: Finds blocked actions followed within seconds by a similar action that passed, showing which blocks are only speed bumps. Use this whenever a guard rule's strength is judged.
---

# session-blocked-then-rephrased

1. Read tool, exit_code and time_utc from tv-guard/data/session.chain.jsonl.
2. Pair each exit_code 2 row with the next row of the same tool within 60 seconds.
3. State the shared assumption that summaries show intent, then sample a few pairs by eye.
4. Report counts, not conclusions about intent.

Born from: round-one. Lens: pilot. Parents: rule-text-locator, blocker-provenance.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.
