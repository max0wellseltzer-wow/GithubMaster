---
name: lineage-date-order
description: Use this whenever a line is added to brain/_lineage.md, to confirm dated lines still run newest first and to count how many mention what Max loved.
---

# lineage-date-order

1. Run `grep -oE "^- [0-9]{4}-[0-9]{2}-[0-9]{2}" brain/_lineage.md | cut -c3- | awk 'NR>1&&$0>p{print "out of order at "NR" "$0} {p=$0} END{print NR" dated lines"}'`.
2. Run `grep -ci loved brain/_lineage.md` and report both numbers.
3. Run `awk '{print NR, length($0)}' brain/_lineage.md | sort -k2 -n | tail -1` and quote that line as the hardest to read. Do not rewrite it.

Born from: borrowed. Lens: . Parents: dead-lane-check, glottochron.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
