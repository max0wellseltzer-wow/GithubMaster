---
name: symbol-yahoo-rule-check
description: Checks the 326 rows of data/stocks/ACTIONS.jsonl where symbol differs from yahoo and finds any pair that breaks the dot-to-dash rule. Use this whenever you join this file to another ticker source.
---

# symbol-yahoo-rule-check

1. Run `python -I -c "import json;r=[x for x in map(json.loads,open('data/stocks/ACTIONS.jsonl')) if x['symbol']!=x['yahoo']];p={(x['symbol'],x['yahoo']) for x in r};print(len(r),len(p),[q for q in sorted(p) if q[1]!=q[0].replace('.','-')],[s for s in {a for a,b in p} if sum(a==s for a,b in p)>1])"` to print rows, distinct pairs, rule-breaking pairs and symbols with two yahoo values.
2. Read the pairs that fail the dot-to-dash rule.
3. Report any symbol mapped twice.
4. Do not rewrite symbols.

Born from: lens-verbalized. Lens: pilot. Parents: xbt-btc-alias-sweep, alpaca-yahoo-close-diff-ranking.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 0). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
