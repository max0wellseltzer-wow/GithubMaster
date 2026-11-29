---
name: screens-versus-errata-ratio
description: Counts forward screen records against errata entries to show how much work serves the screens and how much serves the method. Use this whenever the next task is being chosen in tv-lens or data/forward.
---

# screens-versus-errata-ratio

1. Run `python -c "import json;r=[json.loads(l) for l in open('data/forward/screen_picks.jsonl')];print(len(r),len({x['as_of'] for x in r}),sum(1 for l in open('tv-lens/errata.md',encoding='utf-8') if l.startswith('- E')))"` to print records, distinct as_of dates and errata entries.
2. Treat records as goal work and E entries as method work, and state the ratio.
3. Name the most important open problem in either file and say which side of the ratio it sits on.

Born from: goal-drift. Lens: Hamming. Parents: shared-ground-errata-census, screen-promotion-vs-errata.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
