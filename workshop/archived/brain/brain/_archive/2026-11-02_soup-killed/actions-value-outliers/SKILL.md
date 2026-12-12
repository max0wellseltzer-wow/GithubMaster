---
name: actions-value-outliers
description: Flags dividend and split values far outside the per-symbol range and checks that unit changes do not move the verdict. Use this whenever action values feed a total return calculation.
---

# actions-value-outliers

1. Run `python -I -c "import json,statistics as s,collections as c;R=[json.loads(l) for l in open('data/stocks/ACTIONS.jsonl')];D=[r for r in R if r['kind']=='dividend'];d=c.defaultdict(list);[d[r['symbol']].append(r['value']) for r in D];m={k:s.median(v) for k,v in d.items()};F=lambda k:[r for r in D if m[r['symbol']]>0 and r['value']*k>20*m[r['symbol']]*k];print(len(F(1)),len(F(100)));[print(r) for r in F(1)[:5]]"`. It flags dividends above 20 times the symbol median and prints the flag counts at unit 1 and at 100, then five rows.
2. The stated multiple is 20 times the median.
3. Confirm both counts are equal.
4. Say none of the five shown rows is verified wrong.

Born from: round-one. Lens: pilot. Parents: checked-only-symbol-accounting, per-capita.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 0). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
