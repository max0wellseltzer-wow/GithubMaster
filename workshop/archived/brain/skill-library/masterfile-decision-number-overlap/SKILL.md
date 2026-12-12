---
name: masterfile-decision-number-overlap
description: Counts D-numbers in MASTERFILE.md that fall in the overlap between old and new numbering. Use this whenever a decision cite could mean either root main or the cloud branch.
---

# masterfile-decision-number-overlap

1. Judge the rank fusion idea first. MASTERFILE.md is one file with one order, so fusing keyword, path and recency lists is only an analogy here. Say so and skip it.
2. Run `grep -o "D[0-9]\+" MASTERFILE.md | sed "s/D//" | awk '$1<92{a++} $1>=92&&$1<=129{b++} $1>129{c++} END{print "below92="a+0,"overlap92to129="b+0,"above129="c+0}'`.
3. Read the overlap count as cites that stay ambiguous without the old + 23 key row, and name what accepting both schemes entrenches.
4. Report counts only and leave the file unchanged.

Born from: mechanism. Lens: Postel and his critics. Parents: decision-renumber, branch-harvester.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
