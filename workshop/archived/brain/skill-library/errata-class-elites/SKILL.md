---
name: errata-class-elites
description: Use this whenever errata pile up, to show the fullest entry per class and which classes have none.
---

# errata-class-elites

1. Run `awk -F'[][]' '/^- E[0-9]+ \[/{l=length($0); c[$2]++; if(l>m[$2]){m[$2]=l; id[$2]=$1}} END{for(k in c)print k, c[k], m[k], id[k]}' tv-blend/errata.md | sort`.
2. Compare the class names with tv_core.errata.CLASSES. Absent names are empty cells.
3. Where a continuation line is shorter than its parent, note the shrinkage.

Born from: outside. Lens: MAP-Elites. Parents: errata-class-recurrence, errata-class-falsifier.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
