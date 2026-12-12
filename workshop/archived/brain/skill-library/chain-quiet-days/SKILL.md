---
name: chain-quiet-days
description: Lists the calendar days between a chain's first and last row on which it wrote nothing. Use this whenever a chain is read as a daily record, since a chain shows only the days it spoke.
---

# chain-quiet-days

1. Run `python -I -c "import json,sys,datetime as dt;p=sys.argv[1];d=sorted({json.loads(l)['time_utc'][:10] for l in open(p,encoding='utf-8') if l.strip()});a,b=dt.date.fromisoformat(d[0]),dt.date.fromisoformat(d[-1]);q=[(a+dt.timedelta(i)).isoformat() for i in range((b-a).days+1) if (a+dt.timedelta(i)).isoformat() not in d];print(p,len(d),'spoken days of',(b-a).days+1,'; quiet',len(q),q[:12])" shared/cadence.chain.jsonl` and again for any chain under shared/.
2. An empty quiet list means the chain spoke every day of its span, which says nothing about days before its first row or after its last.
3. For each quiet day, name the duty that should have written and whether anything else records that day. Edit nothing.

Born from: birth-by-use. Lens: Bach's inventio. Parents: nightly-absence-and-overlap, registry-recorded-nothing.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 2, fascinating 1; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
