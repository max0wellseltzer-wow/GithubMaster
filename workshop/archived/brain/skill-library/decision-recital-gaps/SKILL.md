---
name: decision-recital-gaps
description: Use this whenever progress notes are recited into other copies, to find decision numbers that never arrived.
---

# decision-recital-gaps

1. List skipped numbers with `grep -o '^D[0-9]*' tv-core/progress.txt | cut -c2- | sort -n | awk 'NR>1 && $1!=p+1{print p" to "$1} {p=$1}'`.
2. Read C:\Autotrade\brain\ideas\2026-10-27_slop-protocols-for-the-brain.md and say whether it holds protocol copies.
3. For each quoted D line there, mark words that differ from progress.txt. Unchanged words are the fixed part. Report only.

Born from: wish. Lens: Sutta oral transmission. Parents: forge-provocation-gaps, progress-forces-column.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
