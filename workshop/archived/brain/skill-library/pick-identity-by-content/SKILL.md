---
name: pick-identity-by-content
description: Use this whenever data/forward/screen_picks.jsonl gains lines, to name each pick by its content without recorded_utc and find repeated tries.
---

# pick-identity-by-content

1. Banned: a whole-file checksum, since appends change it and it names nothing. The cage is identity from screen, where and as_of only.
2. Run `python -c "import json,collections;c=collections.Counter((d.get('screen'),d.get('where'),d.get('as_of')) for d in map(json.loads,open('data/forward/screen_picks.jsonl',encoding='utf-8')));print(len(c),sum(c.values()),[k[0::2] for k,v in c.items() if v>1][:5])"`.
3. Equal first numbers mean no repeats. A gap means a try was recorded twice, which bears on E15 in tv-blend/errata.md. Report only.

Born from: cagewright. Lens: Git and Merkle trees. Parents: screen-theme-variations, screens-versus-errata-ratio.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
