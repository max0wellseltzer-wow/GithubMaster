---
name: lineage-goal-share
description: Counts lineage rows that name a project from the architecture against rows about the skills themselves, then rehearses losing the ledger. Use this whenever skill work grows and the stated project goal needs a share check.
---

# lineage-goal-share

1. Read the first line of ARCHITECTURE.md as the stated goal and list its project folders with `grep -o -E "tv-[a-z]+" ARCHITECTURE.md | sort -u`.
2. Run `wc -l skill-library/lineage-ledger/LINEAGE.jsonl` and `grep -c -E "tv-[a-z]+" skill-library/lineage-ledger/LINEAGE.jsonl`.
3. Count rows naming a project as goal work and the rest as method work. Report the share.
4. If LINEAGE.jsonl were lost, list which projects ARCHITECTURE.md still describes and which skill origins would vanish. Report only.

Born from: goal-drift. Lens: Premeditatio malorum. Parents: ledger-missing-parent-rows, skill-retire.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
