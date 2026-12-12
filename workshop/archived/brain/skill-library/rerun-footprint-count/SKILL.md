---
name: rerun-footprint-count
description: Counts what a second run of the idea decisions table or the failed ticker list would write twice. Use this whenever either file is regenerated or appended to.
---

# rerun-footprint-count

1. The obvious skill, a tally of DROP verdicts and failure reasons, is banned.
2. The cage is repeats only. Run `cut -f1 data/stocks/FAILURES.txt | sort | uniq -d | wc -l` for symbols logged twice.
3. Run `grep -oE '^\| [0-9]+ \| [^|]{0,40}' brain/ideas/2026-11-02_idea-decisions.md | cut -d'|' -f3 | sort | uniq -d | wc -l` for repeated idea openings.
4. A nonzero count means appends are unkeyed. Give the count and one example.

Born from: cagewright. Lens: Idempotence. Parents: payback-rerun-guard, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
