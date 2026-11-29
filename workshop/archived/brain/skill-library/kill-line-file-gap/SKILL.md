---
name: kill-line-file-gap
description: Use this whenever plans/PLAN.md gains kill lines, to list script names in kill lines that plans/tests.json never mentions. The banned obvious skill is ID-by-ID plan to test matching, so the cage allows only kill lines and .py names.
---

# kill-line-file-gap

1. Cage: read only lines starting with "- kill:" and only .py names, no test IDs.
2. Run `python -c "import re;p=open('plans/PLAN.md',encoding='utf8').read();t=open('plans/tests.json',encoding='utf8').read();k=sorted({m for l in p.splitlines() if l.startswith('- kill:') for m in re.findall(r'\w+\.py',l)});print([f for f in k if f not in t])"` to print names absent from the tests file.
3. An empty list is a clean null result. Edit neither file.

Born from: cagewright. Lens: . Parents: code-cage, additions-only-splice.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
