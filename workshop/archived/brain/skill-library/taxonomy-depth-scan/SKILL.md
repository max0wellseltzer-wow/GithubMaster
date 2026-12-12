---
name: taxonomy-depth-scan
description: Use this whenever a threshold read from brain/atlas/taxonomy.json might come from a shallow probe, by counting nodes at each nesting depth and showing old and deeper readings together.
---

# taxonomy-depth-scan

1. Run `python -c "import json,collections;c=collections.Counter();f=lambda x,d:[(c.update([d]),f(v,d+1)) for v in (x.values() if isinstance(x,dict) else x if isinstance(x,list) else [])];f(json.load(open('brain/atlas/taxonomy.json')),0);print(sorted(c.items()))"`.
2. Compare the threshold at depth 1 with each deeper depth.
3. Where it moves, print both numbers, marking the shallow reading as repaired, not deleted.

Born from: operation. Lens: Kintsugi. Parents: threshold-probe-depth-check, archive-depth-probe.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
