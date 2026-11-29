---
name: roots-review-file-exists
description: Checks that each review file named in the roots table exists and that its item count matches the items column. Use this whenever a sleep root is cited as reviewed.
---

# roots-review-file-exists

1. Run `awk -F'\t' '!/^#/ {f="brain/_sleep/"$6; if ((getline l < f) < 0) print "FAILED", $6; else print $6, "items column", $5}' brain/_sleep/roots.tsv` to list each review file with its items value, or FAILED if it is missing.
2. Count item lines in each file that exists and compare with that number.
3. Print mismatches with both numbers.
4. Report missing files as FAILED, not rescued.

Born from: round-one. Lens: pilot. Parents: depth-in-the-nooks, citogenesis-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
