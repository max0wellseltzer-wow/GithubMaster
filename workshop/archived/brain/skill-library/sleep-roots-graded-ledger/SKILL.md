---
name: sleep-roots-graded-ledger
description: Grades each sleep row in roots.tsv by bytes per file and items, and counts zero-item or review-less rows beside wins. Use this whenever you ask whether a memory sleep produced anything.
---

# sleep-roots-graded-ledger

1. Run `awk -F'\t' 'NR>1{printf "%s root=%s files=%s bytes_per_file=%.0f items=%s review=%s\n",$1,$2,$3,$4/$3,$5,$6}' brain/_sleep/roots.tsv`.
2. Run `wc -l brain/_sleep/roots.tsv` and confirm every row appears once, header excluded.
3. Count rows with zero items or an empty review as logged failures, and rows with items as wins. Report both counts. Never edit the file.

Born from: outside. Lens: Samkhya. Parents: review-items-settled, roots-review-file-exists.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
