---
name: uncounted-run-finder
description: Use this whenever skill-maestro runs back a trust claim. The banned obvious skill is a ledger cost summarizer, so the cage allows only run ids lacking a SHEET_COST line, never totals.
---

# uncounted-run-finder

1. Run `awk -F'"run":' 'NF>1{split($2,a,"\""); r[a[2]]=1} /SHEET_COST/{split($2,b,"\""); s[b[2]]=1} END{for(k in r) if(!(k in s)) print k}' shared/skill-maestro/ledger.jsonl | sort`.
2. Read E15 in tv-blend/errata.md, where a run took no proof its try was counted.
3. State whose view the ids serve: the logger who wrote a run, or the reader needing proof.

Born from: cagewright. Lens: Zhuangzi perspectivism. Parents: skill-maestro, dated-counts-only-cage.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
