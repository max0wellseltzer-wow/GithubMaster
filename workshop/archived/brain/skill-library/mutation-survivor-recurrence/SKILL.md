---
name: mutation-survivor-recurrence
description: Use this whenever a new sweep lands in shared/mutation.chain.jsonl, to see whether the same survivors return and which question counting cannot answer.
---

# mutation-survivor-recurrence

1. Print counts per sweep with `python -c "import json;[print(d['seq'],d['body'].get('package'),d['body'].get('caught'),d['body'].get('planted')) for d in map(json.loads,open('shared/mutation.chain.jsonl',encoding='utf-8'))]"`.
2. Compare survivor file and line strings between entries. One that recurs is the finding.
3. The forgetting-curve prior is only an analogy here. Nothing decays with time, so fit no rate.
4. Name the question more sweeps cannot settle, whether a survivor matters, and leave it to Max.

Born from: mechanism. Lens: Koan practice. Parents: mutation-niche-grid, already-answered-in-readbacks.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
