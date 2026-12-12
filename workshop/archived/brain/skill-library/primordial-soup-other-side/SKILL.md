---
name: primordial-soup-other-side
description: Use this whenever a primordial soup fate needs its other side named, meaning which process or memory is forced to act and whether the tv-harvest progress record confirms it, for research only.
---

# primordial-soup-other-side

1. Read brain/ideas/2026-11-01_primordial-soup/ledger.jsonl and find which party or process each fate forces to act.
2. Ask who is on the other side. Crucible check: a fate counts only if tv-harvest/progress.txt names the same party.
3. Run from the repo root: `python -c "import json,collections;print(collections.Counter(json.loads(l).get('fate') for l in open('brain/ideas/2026-11-01_primordial-soup/ledger.jsonl',encoding='utf-8')).most_common(8))"`
4. Run `grep -c -i "readonly" tv-harvest/progress.txt` and report both numbers side by side. Research only. Do not edit either file.

Born from: market-fire. Lens: Conceptual blending. Parents: soup-fate-assent-audit, ledger-fate-by-track.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
