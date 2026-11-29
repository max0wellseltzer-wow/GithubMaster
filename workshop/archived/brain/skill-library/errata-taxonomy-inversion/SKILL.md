---
name: errata-taxonomy-inversion
description: Use this whenever errata classes and the atlas taxonomy are compared, to invert the match and see which side is never named.
---

# errata-taxonomy-inversion

1. Run `python -c "import re;e=open('tv-blend/errata.md').read();t=open('brain/atlas/taxonomy.json').read();print([c for c in sorted(set(re.findall(r'^- E\d+ \[([A-Z-]+)\]',e,re.M))) if c.lower() not in t.lower()])"`.
2. Invert it by listing taxonomy keys no errata entry touches.
3. Overlap E15 TRUST with the nearest key. Name the party forced to act, the counter of tries.
4. Research only.

Born from: market-fire. Lens: Bach's inventio. Parents: atlas-name-vs-errata, atlas-db-sync-direction.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
