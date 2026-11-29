---
name: sleep-row-key-check
description: Reasons from the when and review columns of the sleep roots table, through filename agreement and repeated roots, treating a mismatch or a repeated root as failure modes. Use this whenever roots.tsv is cited as the sleep history.
---

# sleep-row-key-check

1. Run `awk -F'\t' 'NR>1{print $1, ($6=="REVIEW-" substr($1,1,10) "-" substr($1,12,2) substr($1,15,2) ".md") ? "match":"MISMATCH"}' brain/_sleep/roots.tsv`.
2. Run `cut -f2 brain/_sleep/roots.tsv | sort | uniq -d | wc -l`. Expect 4 matches, 0 repeated roots.
3. The old description would route a reader to the bytes-per-file grading. This one routes to key integrity.
4. Report any MISMATCH row.

Born from: summary-formula. Parents: roots-review-file-exists, sleep-roots-graded-ledger.

Status: Read and kept by a living Claude (useful 2, fascinating 1): checks the review filename derives from the timestamp column and that no root repeats; key integrity, not file existence. Commands checked, status PASS. Not yet shown to help on a real task.
