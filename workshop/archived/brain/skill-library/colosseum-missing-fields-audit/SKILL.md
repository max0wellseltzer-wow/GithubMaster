---
name: colosseum-missing-fields-audit
description: Tallies prompt-colosseum results by arm, split and correctness, then names what the file cannot say about when, or how badly, a run missed. Use this whenever arms are compared from results.jsonl.
---

# colosseum-missing-fields-audit

1. Run `python -c "import json,collections;c=collections.Counter((r['arm'],r['split'],r['got']==r['key']) for r in map(json.loads,open('brain/ideas/2026-10-31_prompt-colosseum/results.jsonl',encoding='utf-8')));print(sorted(c.items()))"`.
2. The hole is that no date, run id or repeat index exists, so line order is the only clock and reruns cannot be told from model changes.
3. On the trap split, separate CANNOT_TELL misses (capped) from confident wrong answers (uncapped) and report the ratio per arm.
4. Propose the missing fields to Max. Do not edit the file.

Born from: negative-space. Lens: Convexity. Parents: predict-then-run, arm-compare.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

Run on real work 2026-11-05 (cloud): no time, run id or repeat index in 528 rows; became GT538 (HARVEST_2026-11-05.md).
