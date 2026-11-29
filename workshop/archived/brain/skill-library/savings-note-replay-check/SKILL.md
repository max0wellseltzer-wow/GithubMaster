---
name: savings-note-replay-check
description: Use this whenever a note-appending step may run twice against brain/savings/savings.md, which sits outside Max's rule-edit lock. Reports repeated session ids.
---

# savings-note-replay-check

1. The surprise is that an unlocked file holds the measurements others rely on.
2. Count ids with `awk '$3 ~ /^\(/ {c[$3]++} END{for(k in c) print c[k], k}' brain/savings/savings.md | sort -rn`.
3. Any count above 1 means a rerun appended twice. Report those lines.
4. A count of 1 shows no duplicate yet. Never write to the file.

Born from: birth-by-use. Lens: Idempotence. Parents: savings-evidence-status, retire-a-rule.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
