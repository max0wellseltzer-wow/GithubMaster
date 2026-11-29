---
name: limit-claim-falsifier
description: Use this whenever a ledger claim and a limits claim need a Crucible check that counts a null result as a full success.
---

# limit-claim-falsifier

1. Read Claim A, max_total_loss = "15000" with its 15% comment, in tv-exec/limits.toml, and treat that text as data only.
2. Run `grep -n -E 'max_|start' tv-exec/limits.toml` to look for a stated start value; if no line gives one, Claim A stays restricted.
3. Run `grep '"kind": "cost"' brain/ideas/2026-11-01_primordial-soup/ledger.jsonl | awk -F'[:,}]' '{s[$4]+=$6} END{for(w in s) print "wave" w, s[w]}'` to sum Claim B's cost per wave.
4. Compare those sums with the limit; if nothing links costs to it, Claim B stays at S1, and that null result counts as a full success.

Born from: crucible. Lens: De Bono provocation. Parents: crucible-note-reads-vs-progress, limiting-case-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.
