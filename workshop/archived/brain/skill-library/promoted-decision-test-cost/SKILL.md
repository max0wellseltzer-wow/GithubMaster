---
name: promoted-decision-test-cost
description: Finds decisions that promoted something and checks what tv-screener tests record about it. Use this whenever a promotion in DECISIONS.md is cited as having paid off.
---

# promoted-decision-test-cost

1. Run `grep -i 'promot' DECISIONS.md | cut -c1-120 | head -5; grep -c -i 'promot' tv-screener/tests.json`.
2. List the oldest promoted ids that no later entry supersedes. Age alone is not proof.
3. Search tests.json for those ids and note any with no test.
4. Report the unpaid count and edit nothing.

Born from: birth-by-use. Lens: Zhuangzi perspectivism. Parents: promotion-versus-owed-test, screen-promotion-vs-errata.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
