---
name: errata-fascination-overlap
description: Use this whenever a fascination seems to explain recurring mistakes, to count its words in the errata and stop at one number.
---

# errata-fascination-overlap

1. Name your prior first, that fascinations predict errors.
2. Run `python -c "import re;e=open('tv-forge/errata.md',encoding='utf-8').read().lower();f=open('brain/library/fascinations.md',encoding='utf-8').read().lower();print(sorted(((e.count(x),x) for x in set(re.findall(r'[a-z]{7,}',f))),reverse=True)[:10])"`.
3. Follow only the top word to its lines in tv-forge/errata.md.
4. Stop after that count. Zero hits discards the prior.

Born from: bounded-fascination. Lens: OODA. Parents: fascination-forge, crispr-errata-immunity.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.
