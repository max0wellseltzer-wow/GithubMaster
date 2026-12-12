---
name: shared-ground-errata-census
description: Counts tv-lens errata by CLASS and lists entries about files other processes also write, since E24 shows a guard blaming a neighbour's append. Use this whenever a check assumes it is the only writer.
---

# shared-ground-errata-census

1. Run `grep -o '^- E[0-9]* \[[A-Z_]*\]' tv-lens/errata.md | awk '{print $3}' | sort | uniq -c | sort -rn` to count errata per CLASS.
2. Run `grep -n -i 'shared' tv-lens/errata.md | cut -c1-120` to find entries about ground other processes also use.
3. For each, name who else writes there and whether they agreed to the check.
4. Report only, never edit the errata.

Born from: birth-by-use. Lens: Territory-based knowing. Parents: own-writes-guard, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
