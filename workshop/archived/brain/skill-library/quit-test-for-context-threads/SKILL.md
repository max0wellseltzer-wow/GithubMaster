---
name: quit-test-for-context-threads
description: Use this whenever brain/CONTEXT.md states what happens next, to check each step has a stated quit condition and name the contradiction it hides.
---

# quit-test-for-context-threads

1. Run `grep -i 'next' brain/CONTEXT.md | grep -ivc -E 'stop|until|if '` to count next-step lines lacking a quit condition.
2. Run `grep -n -i 'next' brain/CONTEXT.md` for the numbered lines.
3. For each, write one quit measure, then the TRIZ pair: what improves, what worsens, and one way to get both.
4. Leave CONTEXT.md unchanged.

Born from: register. Lens: TRIZ. Parents: brain-context-claim-check, test-a-condition.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
