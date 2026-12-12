---
name: actions-kind-residual
description: Splits the corporate actions file by kind and isolates the fraction left after named kinds are explained. Use this whenever someone trusts the file because it is large.
---

# actions-kind-residual

1. Run `awk -F'"kind": "' '{split($2,a,"\""); n[a[1]]++} END{for(k in n) print k, n[k], n[k]/NR}' data/stocks/ACTIONS.jsonl | sort -k2 -nr` to get kind counts and fractions.
2. Run `grep -c '"kind": "checked", "date": ""' data/stocks/ACTIONS.jsonl` for empty-date rows, which record a visit, not an event.
3. Treat any kind outside dividend, split and checked as the unexplained remainder and report its fraction.
4. Report the index (kind counts) and the remainder only.

Born from: outside. Lens: Curie's residual. Parents: masterfile-absent-decision-fraction, actions-duplicate-key-scan.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
