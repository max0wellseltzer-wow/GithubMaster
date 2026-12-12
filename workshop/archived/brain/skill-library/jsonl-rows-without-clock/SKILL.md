---
name: jsonl-rows-without-clock
description: Scans every .jsonl under brain/ for files whose rows carry no time field, so line order is their only clock. Use this whenever results from such a file are compared across runs.
---

# jsonl-rows-without-clock

1. Run `python -I -c "import glob,json;K=('time','at','utc','date','ts','when');[print(f,n) for f in sorted(glob.glob('brain/**/*.jsonl',recursive=True)) if (n:=sum(1 for l in open(f,encoding='utf-8',errors='replace') if l.strip())) and not any(any(k in key.lower() for k in K) for key in (lambda r: r if isinstance(r,dict) else {})(json.loads(next(l for l in open(f,encoding='utf-8',errors='replace') if l.strip()))))]"`.
2. An empty list means every file's rows carry some time field, which still does not say the field is filled.
3. For each listed file, say what question about it cannot be answered (a rerun from a model change, a before from an after) and propose the one field. Edit nothing.

Born from: birth-by-use. Lens: Meadows's leverage ladder. Parents: colosseum-missing-fields-audit, undated-evidence-lines.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 3, fascinating 3; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
