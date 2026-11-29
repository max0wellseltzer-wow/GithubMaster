---
name: ledger-fate-by-track
description: Use this whenever you need to know which kinds of knowing the primordial soup ledger leans on, by tallying each track against the fate its rows ended with.
---

# ledger-fate-by-track

1. Run `python -c "import json,collections as c;r=[json.loads(l) for l in open('brain/ideas/2026-11-01_primordial-soup/ledger.jsonl') if l.strip()];print(c.Counter((str(x['track']),str(x['fate'])) for x in r if 'fate' in x))"` to tally the 50 rows.
2. Label each track as perception, inference, comparison or testimony, based on what its rows cite.
3. Flag any fate that rests only on testimony.
4. Report only. Leave the ledger untouched.

Born from: free-play. Lens: Nyaya pramanas. Parents: soup-fate-assent-audit, ledger-row-shape-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
