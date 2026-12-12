---
name: alert-bar-identity-ledger
description: Checks whether demo alert records have unique bar identities and what the forced consumer actually received. Use this whenever progress notes claim an alert path works.
---

# alert-bar-identity-ledger

1. Run `awk -F'"bar_end": ' '{split($2,a,","); n[a[1]]++} END{for(k in n) if(n[k]>1) d++; print NR, length(n), d+0}' tv-screener/data/intraday/demo/alerts.jsonl` for lines, distinct bar_end values and repeats.
2. Run `grep -c '"delivered": {}' tv-screener/data/intraday/demo/alerts.jsonl` to count alerts with no recorded receipt.
3. Run `grep -c "not landed" tv-forward/progress.txt` and list those sessions as claims without lineage.
4. Report counts only.

Born from: market-fire. Lens: Git and Merkle trees. Parents: skill-compose, receipt-report.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
