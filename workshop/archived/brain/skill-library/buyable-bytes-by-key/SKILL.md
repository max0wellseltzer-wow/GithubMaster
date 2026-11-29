---
name: buyable-bytes-by-key
description: Use this whenever buyable.json feels too large to reason about. It finds which top-level key holds the most bytes, so the reader knows what to set aside to make room for the rest.
---

# buyable-bytes-by-key

1. Run `python -c "import json;d=json.load(open('data/stocks/buyable.json'));print(len(d),sorted(((len(json.dumps(v)),k) for k,v in d.items()),reverse=True)[:5] if isinstance(d,dict) else 'list')"`.
2. Compare the largest key to `wc -c data/stocks/buyable.json` and state its share.
3. Name what can be left unread, the largest key, and what stays in view, the rest.
4. Report only. Do not rewrite or trim the file.

Born from: free-play. Lens: Tzimtzum. Parents: limit-headroom, buyable-claim-vs-lab-dates.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
