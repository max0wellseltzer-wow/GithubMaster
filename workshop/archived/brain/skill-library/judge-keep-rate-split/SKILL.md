---
name: judge-keep-rate-split
description: Splits the soup's keep rate by who judged, automated or living, with counts, so the two are never quoted as one number. Use this whenever the soup's keep rate is cited.
---

# judge-keep-rate-split

1. Run `python3 -I -c "import json,collections as c;R=[json.loads(l) for l in open('brain/ideas/2026-11-01_primordial-soup/ledger.jsonl',encoding='utf-8') if l.strip()];k=c.Counter((r.get('judge','auto'),r['fate']) for r in R if r.get('fate'));J=sorted({j for j,_ in k})
for j in J:
  t=sum(v for (a,b),v in k.items() if a==j);print(j,'decided',t,'kept',k[(j,'kept')],'rate',round(k[(j,'kept')]/t,2) if t else None)"`.
2. A living row count of zero means no living verdict has reached the ledger and the automated rate stands alone, which the report must say.
3. Report both rates side by side and the living count; a living rate from under 30 rows is a hint, not a number. Edit nothing.

Born from: birth-by-use. Lens: Superforecasters' outside view. Parents: soup-fate-assent-audit, renumbered-id-map.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 3, fascinating 3; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
