---
name: repeated-field-fusion
description: Finds field names repeated across contract tables as candidates to fuse into one shared unit. Use this whenever CONTRACTS.md is regenerated.
---

# repeated-field-fusion

1. Run `grep -E '^\| [a-z_]+ \|' CONTRACTS.md | cut -d'|' -f2 | sort | uniq -c | sort -rn | head -10`.
2. For each field with a count above 1, name the tables that always carry it together.
3. Work backward from the fused unit to the tables it would replace. Report only.

Born from: outside. Lens: Shannon's inversion. Parents: fuse-pairs-barbell-sheet, repeated-candidate-groups.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
