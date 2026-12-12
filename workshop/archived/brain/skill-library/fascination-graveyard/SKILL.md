---
name: fascination-graveyard
description: Lists what shared/fascination.chain.jsonl has excluded (4 DROP grades), what remains untested, and what survived (17 KEEP). Use this whenever you pick an idea to build from the fascination chain.
---

# fascination-graveyard

1. Open shared/fascination.chain.jsonl read-only. It has 139 rows, and 21 are GRADE rows.
2. Print the DROP rows as the graveyard with `grep -n "DROP" shared/fascination.chain.jsonl | cut -c1-600`.
3. List the 17 KEEP targets, one line each, by matching KEEP the same way.
4. Print the counts of CANDIDATE rows (63 of 80) and QUESTION rows (34 of 38) never graded, oldest first, and note they are not excluded yet.

Born from: max-wish. Lens: pilot. Parents: chain-the-queue, cross-family-grader-pick.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
