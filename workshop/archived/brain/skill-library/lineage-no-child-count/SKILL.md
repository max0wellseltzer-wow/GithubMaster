---
name: lineage-no-child-count
description: Use this whenever LINEAGE.jsonl is read as a population, to count rows, roots, recombinants and skills no row cites as a parent, without calling them dead.
---

# lineage-no-child-count

1. Run `python -c "import json;r=[json.loads(l) for l in open('skill-library/lineage-ledger/LINEAGE.jsonl')];p={x for a in r for x in a['parents']};n=[a['skill'] for a in r];print(len(r),len(set(n)),sum(1 for a in r if not a['parents']),sum(1 for a in r if len(a['parents'])>1),len(set(n)-p))"` for rows, unique skills, roots, recombinants, no-child.
2. Run `grep -c -i -E "removed|retired|deleted" tv-core/progress.txt`.
3. No field records death, so report no-child only, and name the missing offsetting entry.

Born from: evo. Lens: Double-entry bookkeeping. Parents: ledger-missing-parent-rows, lineage-roots-only.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
