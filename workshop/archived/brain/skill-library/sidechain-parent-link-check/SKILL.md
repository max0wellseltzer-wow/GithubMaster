---
name: sidechain-parent-link-check
description: Checks whether each agent sidechain row in plans/from_conversations/_index.csv has its parent session listed. Use this whenever a sidechain's relevance label is relied on as if it came from its parent.
---

# sidechain-parent-link-check

1. Note the surprise: the last row is a sidechain agent session labelled autotrade-content under project C--Users-Max, so its label may not be inherited.
2. Run `awk -F, 'NR>1{s=$1; sub(/-agent-.*/,"",s); if(s!=$1) a[s]++; id[$1]=1} END{for(k in a) print k, a[k], ((k in id)?"parent listed":"parent absent")}' plans/from_conversations/_index.csv`.
3. The assumed link is parent label flowing to child. Evidence is a listed parent whose column 6 matches. Report matches and mismatches.
4. State that an absent parent means no flow can be shown.

Born from: birth-by-use. Lens: Mycorrhizal networks (contested). Parents: screener-label-counterweight, forge-days-in-conversation-index.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
