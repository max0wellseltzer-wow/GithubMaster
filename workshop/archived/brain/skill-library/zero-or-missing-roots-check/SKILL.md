---
name: zero-or-missing-roots-check
description: Applies the false $0 repair idea to brain/_sleep/roots.tsv in its simplest form, separating a true zero from a missing value in each numeric column. Use this whenever a zero in a sleep root row is read as a measurement.
---

# zero-or-missing-roots-check

1. The file has no cost column, so say so first. The check only applies to files, l1_bytes and items.
2. Run `awk -F'\t' '!/^#/ {print $1, "bytes/file", ($3>0?int($4/$3):"ZERO-FILES"), "bytes/item", ($5>0?int($4/$5):"ZERO-ITEMS"), $6}' brain/_sleep/roots.tsv`.
3. Any ZERO label needs the matching review file opened to learn whether it was measured or defaulted.
4. Report only.

Born from: empty-job. Lens: Shannon's simplification. Parents: roots-review-file-exists, sleep-root-halt-count.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
