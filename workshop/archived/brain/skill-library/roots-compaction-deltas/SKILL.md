---
name: roots-compaction-deltas
description: Reads the sleep roots table literally as a compaction record, printing change in file count and level-one bytes between roots. Use this whenever you ask whether rulings survive compaction in the same file.
---

# roots-compaction-deltas

1. Run `awk -F'\t' '!/^#/ {print $1, $2, $3-p3, $4-p4; p3=$3; p4=$4}' brain/_sleep/roots.tsv`.
2. Treat the first row's delta as the baseline, not a change.
3. Note any root whose files shrank.
4. Report only; no ruling is checked by this alone.

Born from: wish. Lens: Marcus Aurelius, view from above. Parents: roots-review-file-exists, subsumes-matrix-over-sleep-roots.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
