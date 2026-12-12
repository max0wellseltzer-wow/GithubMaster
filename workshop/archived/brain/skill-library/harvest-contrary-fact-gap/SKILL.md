---
name: harvest-contrary-fact-gap
description: Use this whenever tv-harvest progress is read as evidence, to find sessions that record a result but no opposing fact, and draft the missing lines for Max.
---

# harvest-contrary-fact-gap

1. Run `awk '/[Ff]ail|[Ww]rong|[Cc]ontradict|[Nn]ull|[Rr]efut|did not/{n++} END{print n+0,NR}' tv-harvest/progress.txt` to see opposing-fact lines against total lines.
2. List entries by date and session number with `grep -o -E '^(Session [0-9]+|20[0-9-]{8})' tv-harvest/progress.txt`.
3. For each entry without an opposing line, state the one fact that could cut against its claim.
4. Return the drafts in the reply for Max to append himself.

Born from: negative-space. Lens: Darwin's golden rule. Parents: replay-recorder, opposing-fact-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
