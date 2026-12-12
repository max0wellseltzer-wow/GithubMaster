---
name: reverse-the-idea-rows
description: Takes each IDEA row in plans/CONTEXT_TECHNIQUES.md and writes its reversed and removed variants with the missing measurement. Use this whenever a context technique is about to be adopted unmeasured.
---

# reverse-the-idea-rows

1. List the rows with `grep -n 'IDEA' plans/CONTEXT_TECHNIQUES.md | cut -c1-120`.
2. For each row write what happens if the technique is reversed (whole plan read at once) and if it is removed, with the cost each way.
3. Name the one measurement each row still lacks. Change nothing.

Born from: register. Lens: SCAMPER. Parents: prove-the-read, an-scoreboard.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
