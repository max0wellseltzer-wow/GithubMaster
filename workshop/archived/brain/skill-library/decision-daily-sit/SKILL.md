---
name: decision-daily-sit
description: Picks three DECISIONS.md ids per day for recall, restating and a supersede check. Use this whenever you want a short daily practice that keeps the append-only decision record usable from memory.
---

# decision-daily-sit

1. Run `python -c "import datetime,re;t=open('DECISIONS.md',encoding='utf8').read();ids=re.findall(r'^\| D(\d+) ',t,re.M);n=datetime.date.today().toordinal();print(['D'+ids[(n*k)%len(ids)] for k in (1,7,13)])"`.
2. For each id, state the decision in one sentence before reading its row.
3. Read the row, score the sentence right or wrong, and grep for later ids that supersede it.
4. Report scores and any superseded id. Never edit DECISIONS.md.

Born from: free-play. Lens: Yoga darshana. Parents: record-row-append, decision-edit-vs-append.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
