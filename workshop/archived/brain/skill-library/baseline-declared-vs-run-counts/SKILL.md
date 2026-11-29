---
name: baseline-declared-vs-run-counts
description: Use this whenever a timing receipt is quoted as a baseline, to compare the run count it declares with the runs it holds and to sort every other internal disagreement into named species.
---

# baseline-declared-vs-run-counts

1. Run `python3 -c "import json;d=json.load(open('receipts/2026-10-12_speed-proof-applications/baseline_root.json'));print('meta target',d['meta']['target'],'repeat',d['meta']['repeat']);[print(k,'target',v['target'],'runs',len(v['cpu_runs']),'exit',v['exit']) for k,v in d['commands'].items()]"`.
2. Sort each disagreement into DECLARED-VS-HELD (target 3, two runs), FAILURE-TIMED-AS-RUN (exit [1] with empty stdout), CPU-VS-WALL ORDER, or FIELD-VS-FIELD.
3. Quote both sides of every case, and write none for a species with no case.

Born from: contradiction-hunt. Parents: an-scoreboard, interval-merge.

Status: Read and kept by a living Claude (useful 2, fascinating 1): declared repeat count against runs held in a timing receipt, with a failure timed as a run named as its own species. Commands checked, status PASS. Not yet shown to help on a real task.
