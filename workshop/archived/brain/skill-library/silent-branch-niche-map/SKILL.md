---
name: silent-branch-niche-map
description: Use this whenever plans/silent_branches_ack.txt needs review. It counts acknowledged branches per niche and compares with tv-ledger/errata.md kill lines.
---

# silent-branch-niche-map

1. Run `awk '!/^#/&&NF{split($1,a,"/");c[a[2]"/"a[3]]++} END{for(k in c)print c[k],k}' plans/silent_branches_ack.txt | sort -rn`.
2. Run `grep -c "killed" tv-ledger/errata.md` for the verified side.
3. Name the empty niches and the assumption that a recorded head hash still matches.

Born from: counterweight. Lens: MAP-Elites. Parents: branch-harvester, errata-niche-grid.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
