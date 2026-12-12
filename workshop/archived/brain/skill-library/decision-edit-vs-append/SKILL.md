---
name: decision-edit-vs-append
description: Finds commits that changed existing DECISIONS.md lines rather than only appending, the only commits that can be citable as a changed decision under one sha. Use this whenever the log's month is answered.
---

# decision-edit-vs-append

1. Run `git log --since=2026-10-01 --until=2026-11-01 --numstat --format="C %h %s" -- DECISIONS.md | awk '/^C /{last=$0;next} NF==3 && $2>0{print $2, last}' | sort -rn | head -5`.
2. This keeps only commits with a non-zero deleted-lines column; pure additions are new rulings, not changes.
3. Choose, per month, a single sha per answer and present up to five candidates with their subject and deleted counts.
4. Max decides which one, if any, is a decision changed. Only the sha is supplied.

Born from: lens-verbalized. Lens: pilot. Parents: additions-only-splice, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
