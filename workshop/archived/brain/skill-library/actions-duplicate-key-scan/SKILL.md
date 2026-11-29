---
name: actions-duplicate-key-scan
description: Finds duplicate symbol, kind and date keys in the actions file and tells exact repeats from conflicting values. Use this whenever dividends or splits are summed.
---

# actions-duplicate-key-scan

1. Stream data/stocks/ACTIONS.jsonl line by line, keying on symbol, kind, date.
2. Count keys with more than one row, split into equal or different value.
3. Compare the utc batch stamps of the duplicates.
4. Print the three counts and five sample keys: `python -I -c "import json,collections as c;d=c.defaultdict(list);[d[(r['symbol'],r['kind'],r['date'])].append((r['value'],r['utc'])) for r in map(json.loads,open('data/stocks/ACTIONS.jsonl',encoding='utf-8'))];D={k:v for k,v in d.items() if len(v)>1};e=[k for k,v in D.items() if len({x[0] for x in v})==1];print(len(D),len(e),len(D)-len(e),list(D)[:5])"`.

Born from: round-one. Lens: pilot. Parents: dividend-outlier-sweep, checked-only-symbol-accounting.

Status: Method judged by a living Claude (Max, 2026-11-05; useful 2, fascinating 1; Max spot-checks a sample). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
