---
name: session-canary-recency
description: Finds the latest canary block in the guard session chain and how old it is. Use this whenever Max asks whether the hooks are still live.
---

# session-canary-recency

1. Print the latest canary times with `grep 'canary: the deliberately forbidden' tv-guard/data/session.chain.jsonl | tail -n 3 | grep -o '"time_utc":"[^"]*"'`.
2. Compare the newest time with today, 2026-11-01.
3. Mark LIVE if recent, STALE if not; never read the whole 58k-row file.
4. State that the canary proves hooks fired then, not now.

Born from: round-one. Lens: pilot. Parents: backup-witness, blockchain-decisions.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
