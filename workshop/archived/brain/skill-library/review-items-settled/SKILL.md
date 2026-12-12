---
name: review-items-settled
description: Counts items listed in each brain/_sleep/REVIEW file against rows in brain/_sleep/settled.tsv to show how many reviewed items were closed. Use this whenever a sleep produced a review and you ask what was given back.
---

# review-items-settled

1. Read the settled columns with `grep -v '^#' brain/_sleep/settled.tsv | cut -f1,2,3,4`, which prints id, date, answer and reopen condition for each settled row.
2. List the four review files with `find brain/_sleep -name "REVIEW-2026-10-27*" | sort`, then count items in each. roots.tsv says 5, 30, 7 and 5 for 47 in all.
3. Match each settled id or note against the items in each file, and count matched and unmatched per file.
4. Print unmatched items as still open. Edit no file.

Born from: birth-by-use. Lens: pilot. Parents: brain-ask, honest-ledger-closeout.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
