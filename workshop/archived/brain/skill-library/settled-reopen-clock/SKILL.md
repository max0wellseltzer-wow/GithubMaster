---
name: settled-reopen-clock
description: Lists each settled no in brain/_sleep/settled.tsv with its reopen condition, and says plainly that a MemGPT tier audit adds nothing here. Use this whenever a settled answer might be reopened or a new result could unlock one.
---

# settled-reopen-clock

1. Tiering is only an analogy here, since the file is one archival store of 3 lines, so skip the tier audit.
2. Run `awk -F'\t' '!/^#/ {n++; print $1, $2, $3, "reopen when", $4} END {print n, "settled rows"}' brain/_sleep/settled.tsv`.
3. For each row, name the new result or event that would meet its reopen when text, or write none.
4. Flag any row with an empty reopen when field. Report only, never edit the file.

Born from: mechanism. Lens: Feynman's open problems. Parents: manifest-tier-load-audit, review-items-settled.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
