---
name: vessel-overflow-count
description: Compares method lines in the context plan with goal lines in the test file and gathers IDEA rows as sparks. Use this whenever the plan grows faster than tv-tests/tests.json.
---

# vessel-overflow-count

1. Run `grep -c "IDEA" plans/CONTEXT_TECHNIQUES.md; wc -l plans/CONTEXT_TECHNIQUES.md tv-tests/tests.json` and note the ratio of method lines to test lines.
2. Read each IDEA row and name the container that is too small for it.
3. List each row as a spark with its line number. Report only, change nothing.

Born from: goal-drift. Lens: Shevirah and tikkun. Parents: reverse-the-idea-rows, fire-idea-rows-and-visible-repairs.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
