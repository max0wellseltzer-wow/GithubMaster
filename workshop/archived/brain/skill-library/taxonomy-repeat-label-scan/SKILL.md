---
name: taxonomy-repeat-label-scan
description: Use this whenever brain/atlas/taxonomy.json is edited or relied on, to list string values that appear in more than one place, so each reuse is checked against its target category. Reports only.
---

# taxonomy-repeat-label-scan

1. Run `python -c "import json,collections;d=json.load(open('brain/atlas/taxonomy.json',encoding='utf8'));c=collections.Counter();f=lambda x:[f(i) for i in (x.values() if isinstance(x,dict) else x)] if isinstance(x,(dict,list)) else c.update([x] if isinstance(x,str) else []);f(d);print([k for k,v in c.items() if v>1])"` to print repeated values.
2. Locate each with grep -n in the file and note both parent keys.
3. Mark each as intended overlap or clash. Never edit the file.

Born from: borrowed. Lens: . Parents: taxonomy-depth-scan, dream-pairs-from-taxonomy.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
