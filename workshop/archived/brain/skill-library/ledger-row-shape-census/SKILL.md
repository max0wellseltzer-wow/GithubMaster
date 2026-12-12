---
name: ledger-row-shape-census
description: Counts the distinct key sets in the soup ledger without reading any fate value, then asks which shapes a parser would quietly accept. Use this whenever ledger rows are parsed or a new wave is appended.
---

# ledger-row-shape-census

1. Banned skill: tallying fates per track. Never read the fate or name values.
2. Run `python -c "import json,collections;c=collections.Counter(tuple(sorted(json.loads(l))) for l in open('brain/ideas/2026-11-01_primordial-soup/ledger.jsonl'));[print(n,k) for k,n in c.most_common()]"` to list each key set with its row count.
3. Read E5 in tv-guard/errata.md, the decide() crash, and ask which listed shapes a reader would silently tolerate.
4. Report shape, count and first wave seen. Change nothing.

Born from: cagewright. Lens: Postel and his critics. Parents: soup-fate-assent-audit, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
