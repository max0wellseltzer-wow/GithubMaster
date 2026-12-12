---
name: dormant-repertoire-amplifier
description: Use this whenever the conversation index needs its rare relevance tags kept as a dormant repertoire, surfaced in proportion to how often their topic recurs, so the least common material is ready before it is asked for.
---

# dormant-repertoire-amplifier

1. Count relevance tags in plans/from_conversations/_index.csv: `python -c "import csv,collections; rows=list(csv.DictReader(open('plans/from_conversations/_index.csv',encoding='utf-8'))); print(collections.Counter(r['relevance'] for r in rows).most_common())"`
2. Treat each tag as a variant that exists before any need. Keep tags with one or two sessions as dormant entries.
3. For sidechain True sessions, list heading and chars sorted by chars, to see which material is largest.
4. Amplify only the tag whose heading recurs most across sessions, reporting the count, so the repertoire grows where fit is already shown.

Born from: free-play. Lens: Clonal selection. Parents: errata-class-recurrence, errata-index-shape-first.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
