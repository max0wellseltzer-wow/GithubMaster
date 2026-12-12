---
name: failed-run-errata-match
description: Use this whenever a tool proof file records failures, to check that each failed run has a visible, dated repair entry in tv-desk/errata.md. It stops after one count comparison.
---

# failed-run-errata-match

1. Run `grep -i fail brain/library/skill-tools-proof/real_runs.txt | grep -vc "runs ok"; grep -c '\[' tv-desk/errata.md` to print failed run lines, then bracket lines in the errata.
2. Subtract one from the second number for the header line that shows the entry format.
3. Compare. A failed run with no errata entry is an unrepaired gap. An entry with no failed run belongs to other work.
4. Stop here. Report the two counts and the difference, and quote the line that would make the repair visible. Do not edit either file.

Born from: bounded-fascination. Lens: Kintsugi. Parents: repair-filed-beside-failure, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
