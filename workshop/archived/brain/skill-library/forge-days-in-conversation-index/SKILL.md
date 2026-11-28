---
name: forge-days-in-conversation-index
description: Use this whenever you ask whether forge progress days line up with logged conversations, answered as one count.
---

# forge-days-in-conversation-index

1. Run `awk 'FILENAME ~ /progress/{while(match($0,/2026-[0-9][0-9]-[0-9][0-9]/)){d[substr($0,RSTART,10)];$0=substr($0,RSTART+10)}next} FNR>1{k=substr($0,index($0,",")+1,10);if(k in d)c++} END{print c+0}' tv-forge/progress.txt plans/from_conversations/_index.csv`.
2. Stop at that count of index rows on a forge day.
3. Read those rows' headings and name the conversation-to-forge-day pairing that neither file holds alone.

Born from: bounded-fascination. Lens: Conceptual blending. Parents: forgetting-cost-convexity, forge-decisions-without-reasons.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
