---
name: session-dollars-per-commit-spread
description: Tests the model that session cost scales with commit count using mine2.txt, whose header fixes one dollars-per-commit ratio. Use this whenever commits are used to price a session.
---

# session-dollars-per-commit-spread

1. Read the header (total $1,117, commit commands 308); the one-parameter ratio is about $3.63 per commit.
2. Compute each row's own ratio with `awk '/^\$/ && $7>0 {printf "%s %.1f\n",$5,$2/$7}' brain/library/lean-study/evidence/mine2.txt | sort -k2 -n | sed -n '1p;$p'`; it prints the lowest and highest.
3. Report that the model disagrees if the spread is far wider than the header ratio.

Born from: transport-ratio. Parents: clutter-price, keep-or-cut.

Status: Read and kept by a living Claude (useful 2, fascinating 2): tests the dollars-per-commit pricing model row by row against the header's single ratio; a spread far wider than the ratio refutes it. Commands checked, status PASS. Not yet shown to help on a real task.
