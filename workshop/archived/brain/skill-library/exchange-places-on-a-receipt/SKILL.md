---
name: exchange-places-on-a-receipt
description: Use this whenever a tool built for one job is pointed at another, to record what it refuses, what its idea still finds, and whether that beats the tool's stated use.
---

# exchange-places-on-a-receipt

1. Read the first 14 lines of skill-library/exchange-places/exchange_places.py: exchanging one attribute between two items shows which pairs flip.
2. Point the tool at receipts/2026-10-12_speed-proof-applications/baseline_root.json and copy its refusal text.
3. Run `python3 -c "import json,itertools as t;d=json.load(open('receipts/2026-10-12_speed-proof-applications/baseline_root.json'))['commands'];f=[(a,b) for a,b in t.combinations(d,2) if (d[a]['cpu_min_s']-d[b]['cpu_min_s'])*(d[a]['wall_min_s']-d[b]['wall_min_s'])<0];print(len(f),'of 21 pairs flip',f)"`.
4. Say whether start-up time explains the flips, and whether this beats the stated use. Report none if no pair flips.

Born from: exaptation-run. Parents: heartbeat-ledger, built-not-wired.

Status: Read and kept by a living Claude (useful 2, fascinating 2): step 3 stands alone: cpu-versus-wall rank flips across 21 command pairs of a receipt, a start-up-time check. Commands checked, status PASS. Not yet shown to help on a real task.
