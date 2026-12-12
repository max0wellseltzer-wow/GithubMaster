---
name: lineage-roots-only
description: Use this whenever you need the number of skills in skill-library/lineage-ledger/LINEAGE.jsonl that have no parents, counted from that ledger alone.
---

# lineage-roots-only

1. The obvious skill, a plan-to-lineage cross-reference, is banned, so read only the ledger.
2. Run `grep -c '"parents": \[\]' skill-library/lineage-ledger/LINEAGE.jsonl` from the repo root to count root records.
3. Run `wc -l skill-library/lineage-ledger/LINEAGE.jsonl` for the total record count.
4. Run `grep -o '"skill": "[^"]*", "parents": \[\]' skill-library/lineage-ledger/LINEAGE.jsonl` to list root skill names.
5. Put the cage through the crucible protocol before reporting the root share.

Born from: cagewright. Lens: Wabi-sabi. Parents: skill-maestro, ledger-missing-parent-rows.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
