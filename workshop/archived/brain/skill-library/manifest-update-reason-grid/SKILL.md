---
name: manifest-update-reason-grid
description: Builds a grid of MANIFEST.jsonl update kinds against whether the why field is filled, showing empty cells. Use this whenever you trust an appended bar count or ask why a symbol's data was changed.
---

# manifest-update-reason-grid

1. The file mixes baseline rows (bars, first, last, sha256) with later update rows (update, bars, why, utc). Run `grep '"update"' data/stocks/MANIFEST.jsonl | awk '{u=$0; sub(/.*"update": "/,"",u); sub(/".*/,"",u); w=($0 ~ /"why": ""/)?"empty":"filled"; c[u" "w]++} END{for(k in c) print c[k], k}' | sort -rn`.
2. Read the output as update kind by why state. Name the kinds that never have a filled why.
3. Run `grep -c '"sha256"' data/stocks/MANIFEST.jsonl` and compare baseline rows with the 67002 total.

Born from: birth-by-use. Lens: MAP-Elites. Parents: manifest-unrecorded-fields, manifest-rare-update-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
