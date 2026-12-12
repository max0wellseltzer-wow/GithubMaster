---
name: lineage-parent-reliance
description: Counts the most cited parents in the lineage ledger as the smallest candidate set that others derive from. Use this whenever you ask which skills must exist for the library to arise.
---

# lineage-parent-reliance

1. Run `grep -o '"parents": \[[^]]*\]' skill-library/lineage-ledger/LINEAGE.jsonl | cut -d'[' -f2 | grep -o '"[a-z0-9-]*"' | sort | uniq -c | sort -rn | head -5`.
2. Treat these five as the candidate set.
3. Count skills whose parents lie wholly outside it.
4. Report only and edit nothing.

Born from: outside. Lens: Dependent origination. Parents: skill-maestro, ledger-missing-parent-rows.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
