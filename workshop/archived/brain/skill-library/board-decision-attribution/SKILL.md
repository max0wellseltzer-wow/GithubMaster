---
name: board-decision-attribution
description: Counts token-board decision lines that carry neither a session id nor Max, to test whether a lineage per project does real work here. Use this whenever you ask who decided what on the board.
---

# board-decision-attribution

1. Run `awk '/decid|chose|agreed|ruled/{n++; if($0 !~ /[0-9a-f]{8}|Max/)u++} END{print n+0" decision lines, "u+0" unattributed"}' brain/ideas/2026-11-01_token-board.md`.
2. Exclude what the board is not. Token counts and run results are measurements, so strike them.
3. What remains is the lineage. Attributed lines make the griot idea real work. Unattributed ones show where it is only an analogy.
4. Report only.

Born from: mechanism. Lens: Neti neti (Vedanta). Parents: cost-myth-test, hook-cost-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
