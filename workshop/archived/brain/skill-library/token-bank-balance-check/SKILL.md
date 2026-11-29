---
name: token-bank-balance-check
description: Use this whenever tv-harvest sessions are planned, to count progress lines that record a token budget against lines that only record work, as a banker would.
---

# token-bank-balance-check

1. Run `awk '/^(Session|2026)/{s++} /[Tt]oken|budget/{t++} END{print s" session lines, "t" mention tokens or budget"}' tv-harvest/progress.txt`.
2. If t is near zero, report that no balance is kept per session.
3. The figure can only be trusted from a session's first and last lines, so propose those two fields to Max instead of a lower-layer meter.

Born from: wish. Lens: End-to-end argument. Parents: harvest-contrary-fact-gap, replay-recorder.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
