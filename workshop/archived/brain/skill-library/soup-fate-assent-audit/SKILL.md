---
name: soup-fate-assent-audit
description: Separates the bare record of each primordial soup idea from the fate attached to it, and finds fates given without strict, fas and use fields. Use this whenever a fate in the ledger is quoted as settled.
---

# soup-fate-assent-audit

1. Count fated rows missing a strict field with `grep '"fate"' brain/ideas/2026-11-01_primordial-soup/ledger.jsonl | grep -vc '"strict"'`.
2. For those rows, write the bare impression first, using only name, reactor, track and object.
3. State what the fate adds beyond that impression, and mark any addition with no evidence field as assent beyond the data.
4. Keep cost rows apart from idea rows and leave the ledger unchanged.

Born from: free-play. Lens: Stoic assent. Parents: promoted-fate-vs-limits-tax, pilot-halt-record.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
