---
name: ledger-missing-parent-rows
description: Ranks the parent names in skill-library/lineage-ledger/LINEAGE.jsonl that have no row of their own, so the roots the ledger relies on can be added. Use this whenever you extend the lineage ledger.
---

# ledger-missing-parent-rows

1. Parse all 846 rows and collect `skill` names and every name in `parents`.
2. Count the parents that are no row's `skill` and rank them by times cited, with `python -c "import json,collections as C; r=[json.loads(l) for l in open('skill-library/lineage-ledger/LINEAGE.jsonl',encoding='utf-8')]; s={x['skill'] for x in r}; c=C.Counter(p for x in r for p in x['parents'] if p not in s); print(len(c)); [print(n,k) for k,n in c.most_common(20)]"`. The last count was 261.
3. Note 368 rows have no parents, 448 have exactly two, and 623 skills have no child.
4. Propose the top 20 as append-only roots. Do not write them.

Born from: birth-by-use. Lens: pilot. Parents: skill-maestro, lineage-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
