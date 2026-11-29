---
name: dream-pairs-from-taxonomy
description: Pairs distant taxonomy entries goal-free in one wave, then judges them cold in a second, naming the prior image each category carries. Use this whenever the atlas needs recombination.
---

# dream-pairs-from-taxonomy

1. Run `python -c "import json;d=json.load(open('brain/atlas/taxonomy.json'));print(type(d).__name__,len(d),list(d)[:8])"` for the top level.
2. Wave one: pair five far-apart entries, no verdicts.
3. Wave two: for each pair, state which existing category name filters how it looks, then keep or drop it with a reason.
4. Report only and leave the file as is.

Born from: register. Lens: OODA. Parents: dream-recombination, dream-logic.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
