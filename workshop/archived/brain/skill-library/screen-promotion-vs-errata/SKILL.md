---
name: screen-promotion-vs-errata
description: Counts picks per screen in screen_picks.jsonl and sets them beside errata kills. Use this whenever a screen keeps getting promoted and you need to see what the ledger later removed.
---

# screen-promotion-vs-errata

1. Tally rows per screen with `grep -o '"screen": "[a-z_]*"' data/forward/screen_picks.jsonl | sort | uniq -c`.
2. Read the cost with `grep -n -i 'killed' tv-ledger/errata.md`.
3. Report each screen with its row count and the errata lines naming it. Say which rows would vanish if that screen were removed. Change nothing.

Born from: promotion-tax. Lens: SCAMPER. Parents: skill-maestro, mohs-scratch.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
